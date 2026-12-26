"""Real Elasticsearch HTTP client and explicitly labeled in-memory development substitute."""
import json, os, threading, urllib.request, urllib.error
from datetime import datetime, timezone
from urllib.parse import quote
ELASTIC_URL = os.getenv("ELASTIC_URL","")
ORDERS = "orderflow-orders"
LOGS = "orderflow-logs"
MODE = "elasticsearch" if ELASTIC_URL else "memory"
ORDERS_MAPPING={"mappings":{"dynamic":"strict","properties":{
    "id":{"type":"keyword"}, "customer_id":{"type":"keyword"}, "status":{"type":"keyword"},
    "total_cents":{"type":"integer"}, "created_at":{"type":"date"}, "updated_at":{"type":"date"},
    "sku":{"type":"keyword"}, "product_name":{"type":"text"}
}}}
LOGS_MAPPING={"mappings":{"properties":{"request_id":{"type":"keyword"},"path":{"type":"keyword"},"method":{"type":"keyword"},"status":{"type":"integer"},"level":{"type":"keyword"},"message":{"type":"text"},"@timestamp":{"type":"date"}}}}
data={}; logs={}; guard=threading.RLock()

def es(method,path,body=None,ignore404=False):
    req=urllib.request.Request(ELASTIC_URL+path,data=json.dumps(body).encode() if body is not None else None,method=method,headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)
    except urllib.error.HTTPError as e:
        if ignore404 and e.code==404:return {}
        raise RuntimeError(f"Elastic HTTP {e.code}: {e.read().decode()[:400]}") from e

def initialize():
    if ELASTIC_URL:
        for name,mapping in [(ORDERS,ORDERS_MAPPING),(LOGS,LOGS_MAPPING)]:
            if not es("GET","/"+name,ignore404=True):es("PUT","/"+name,mapping)

def reset():
    if ELASTIC_URL:
        es("POST",f"/{ORDERS}/_delete_by_query?refresh=true",{"query":{"match_all":{}}})
        # Preserve diagnostic logs: request IDs are unique across fixture resets.
    else:
        with guard:data.clear()

def index(doc):
    if ELASTIC_URL:es("PUT",f"/{ORDERS}/_doc/{quote(doc['id'])}?refresh=true",doc)
    else:
        with guard:data[doc["id"]]=doc.copy()

def find(customer_id=None,status=None,sku=None,q=None,offset=0,limit=20):
    if ELASTIC_URL:
        filters=[{"term":{k:v}} for k,v in [("customer_id",customer_id),("status",status),("sku",sku)] if v]
        query={"bool":{"filter":filters,"must":[{"match":{"product_name":{"query":q,"operator":"and"}}}] if q else []}}
        result=es("POST",f"/{ORDERS}/_search",{"query":query,"sort":[{"created_at":"desc"},{"id":"asc"}],"from":offset,"size":limit,"track_total_hits":True})
        return {"total":result["hits"]["total"]["value"],"items":[h["_source"] for h in result["hits"]["hits"]]}
    with guard:
        hits=[d.copy() for d in data.values() if (not customer_id or d["customer_id"]==customer_id) and (not status or d["status"]==status) and (not sku or sku in d["sku"]) and (not q or all(t in d["product_name"].lower().split() for t in q.lower().split()))]
    hits.sort(key=lambda x:x["id"]);hits.sort(key=lambda x:x["created_at"],reverse=True)
    return {"total":len(hits),"items":hits[offset:offset+limit]}

def log(request_id,path,method,status,message="request complete"):
    doc={"request_id":request_id,"path":path,"method":method,"status":status,"message":message,"level":"ERROR" if status>=500 else "WARN" if status>=400 else "INFO","@timestamp":datetime.now(timezone.utc).isoformat()}
    if ELASTIC_URL:es("PUT",f"/{LOGS}/_doc/{quote(request_id)}?refresh=true",doc)
    else:
        with guard:logs[request_id]=doc
