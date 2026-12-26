import json, os, urllib.request, urllib.error, uuid
BASE=os.getenv("BASE_URL","http://127.0.0.1:8080")
ADMIN="demo-admin"; C1="demo-customer-101"; C2="demo-customer-102"
def api(method,path,payload=None,token=ADMIN,key=None,raw=None):
    h={"Content-Type":"application/json"}
    if token:h["Authorization"]="Bearer "+token
    if key:h["Idempotency-Key"]=key
    req=urllib.request.Request(BASE+path,data=raw if raw is not None else json.dumps(payload).encode() if payload is not None else None,headers=h,method=method)
    try:r=urllib.request.urlopen(req,timeout=20)
    except urllib.error.HTTPError as e:r=e
    with r:return r.status,json.load(r),r.headers
def reset():
    s,b,_=api("POST","/api/test/reset")
    assert s==200,(s,b)
def create(sku="SKU-100",qty=1,key=None,token=C1,customer=None):
    payload={"items":[{"sku":sku,"quantity":qty}]}
    if customer:payload["customer_id"]=customer
    return api("POST","/api/orders",payload,token,key or uuid.uuid4().hex)
def change(oid,status,token=ADMIN):
    return api("POST","/api/orders/"+oid+"/status",{"status":status},token)
def get(oid,token=ADMIN):return api("GET","/api/orders/"+oid,token=token)
def stock(sku):
    return next(p["stock"] for p in api("GET","/api/products")[1]["items"] if p["sku"]==sku)
