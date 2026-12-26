"""Synthetic order lifecycle API for independent QA exercises."""
import os, uuid, json, logging
from datetime import datetime, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import JSONResponse, HTMLResponse
from . import db, search

DEFECTS=set(filter(None,os.getenv("ORDERFLOW_DEFECTS","").split(",")))
TOKENS={"demo-admin":("admin",None),"demo-customer-101":("customer","C-101"),"demo-customer-102":("customer","C-102"),"demo-customer-103":("customer","C-103")}
VALID={"PENDING","SHIPPED","DELIVERED","CANCELLED"}
def now(): return datetime.now(timezone.utc).isoformat()
def fail(code,error,msg): raise HTTPException(code,detail={"error":error,"message":msg})
def actor(r):
    token=r.headers.get("Authorization","")
    if not token.startswith("Bearer ") or token[7:] not in TOKENS:fail(401,"UNAUTHORIZED","Training credentials required.")
    return TOKENS[token[7:]]
def admin(r):
    if actor(r)[0]!="admin":fail(403,"FORBIDDEN","Admin required.")
def own(r,order):
    role,cid=actor(r)
    if role!="admin" and cid!=order["customer_id"] and "D04" not in DEFECTS:fail(403,"FORBIDDEN","Order belongs to a different customer.")
def get_order(c,oid):
    order=db.one(c,"SELECT * FROM orders WHERE id=?",(oid,))
    if not order:fail(404,"NOT_FOUND","Order not found.")
    order["items"]=db.rows(c,"SELECT i.sku,p.name,i.quantity,i.unit_price_cents FROM order_items i JOIN products p ON p.sku=i.sku WHERE i.order_id=? ORDER BY i.sku",(oid,))
    order.pop("idem_key",None)
    return order
def indexed(order):
    return {**{k:order[k] for k in ["id","customer_id","status","total_cents","created_at","updated_at"]},"sku":[i["sku"] for i in order["items"]],"product_name":" ".join(i["name"] for i in order["items"])}
def rebuild():
    search.reset()
    with db.transaction() as c:
        for r in db.rows(c,"SELECT id FROM orders ORDER BY id"):search.index(indexed(get_order(c,r["id"])))
def reset_all():
    db.seed();rebuild()

@asynccontextmanager
async def lifespan(app):
    db.initialize();search.initialize();reset_all()
    yield
app=FastAPI(title="OrderFlow QA lab",version="1.0",lifespan=lifespan)

@app.middleware("http")
async def correlate(r:Request,call_next):
    rid=uuid.uuid4().hex;r.state.rid=rid
    try: response=await call_next(r)
    except Exception:
        logging.exception("request failed")
        response=JSONResponse(status_code=500,content={"error":"INTERNAL_ERROR","message":"Training service could not complete the request."})
    response.headers["X-Request-ID"]=rid
    response.headers["Cache-Control"]="no-store"
    try:search.log(rid,r.url.path,r.method,response.status_code)
    except Exception:logging.exception("log indexing unavailable")
    return response

@app.exception_handler(HTTPException)
async def http_error(r,e):
    return JSONResponse(status_code=e.status_code,content=e.detail if isinstance(e.detail,dict) else {"error":"ERROR","message":str(e.detail)})

@app.get("/",response_class=HTMLResponse)
def home():return Path(__file__).with_name("index.html").read_text()
@app.get("/health")
def health():
    with db.transaction() as c: db.one(c,"SELECT 1 AS ok")
    if search.ELASTIC_URL:search.es("GET","/_cluster/health")
    return {"status":"ok","database":db.BACKEND,"search":search.MODE,"defects":sorted(DEFECTS)}
@app.get("/api/products")
def products(r:Request):
    actor(r)
    with db.transaction() as c:return {"items":db.rows(c,"SELECT sku,name,price_cents,stock FROM products ORDER BY sku")}
@app.get("/api/orders/{oid}")
def order_detail(oid:str,r:Request):
    actor(r)
    with db.transaction() as c:
        order=get_order(c,oid);own(r,order);return order
@app.get("/api/search")
def order_search(r:Request,status:str|None=None,sku:str|None=None,q:str|None=None,offset:int=Query(0,ge=0,le=10000),limit:int=Query(20,ge=1,le=100)):
    role,cid=actor(r)
    if status and status not in VALID:fail(400,"INVALID_STATUS","Unknown status.")
    if q and len(q)>100:fail(400,"INVALID_QUERY","Query too long.")
    return search.find(cid if role!="admin" else None,status,sku,q,offset,limit)

@app.post("/api/orders",status_code=201)
async def create_order(r:Request):
    role,cid=actor(r)
    try:payload=await r.json()
    except Exception:fail(400,"INVALID_JSON","Malformed JSON.")
    if not isinstance(payload,dict):fail(400,"INVALID_ORDER","Object expected.")
    cid=payload.get("customer_id") if role=="admin" else cid
    if role!="admin" and payload.get("customer_id",cid)!=cid:fail(403,"FORBIDDEN","Cannot order for another customer.")
    key=r.headers.get("Idempotency-Key","")
    if not key or len(key)>80:fail(400,"INVALID_KEY","Idempotency-Key required; maximum 80 characters.")
    items=payload.get("items")
    if not isinstance(items,list) or not 1<=len(items)<=10:fail(400,"INVALID_ITEMS","Provide one to ten items.")
    seen=set()
    for item in items:
        if not isinstance(item,dict) or not isinstance(item.get("sku"),str) or type(item.get("quantity")) is not int or not 1<=item["quantity"]<=100 or item["sku"] in seen:fail(400,"INVALID_ITEMS","Distinct SKUs and integer quantities 1–100 required.")
        seen.add(item["sku"])
    with db.transaction(write=True) as c:
        if not isinstance(cid,str) or not db.one(c,"SELECT id FROM customers WHERE id=?",(cid,)):fail(400,"INVALID_CUSTOMER","Unknown customer.")
        prior=db.one(c,"SELECT id FROM orders WHERE customer_id=? AND idem_key=?",(cid,key))
        if prior and "D03" not in DEFECTS:
            old=get_order(c,prior["id"])
            if sorted((i["sku"],i["quantity"]) for i in old["items"])!=sorted((i["sku"],i["quantity"]) for i in items):fail(409,"KEY_CONFLICT","Key used for different items.")
            return JSONResponse(status_code=200,content=old)
        if prior:key=key+"-"+uuid.uuid4().hex[:8] # seeded replay bug only
        selected=[];total=0
        for i in items:
            p=db.one(c,"SELECT * FROM products WHERE sku=?",(i["sku"],))
            if not p:fail(404,"UNKNOWN_SKU","Product not found.")
            if i["quantity"]>p["stock"]:fail(409,"INSUFFICIENT_STOCK","Not enough inventory.")
            selected.append((p,i["quantity"]));total+=p["price_cents"]*i["quantity"]
        oid="OF-"+uuid.uuid4().hex[:12].upper();stamp=now()
        db.execute(c,"INSERT INTO orders VALUES (?,?,?,?,?,?,?)",(oid,cid,"PENDING",total,key,stamp,stamp))
        for p,qty in selected:
            db.execute(c,"UPDATE products SET stock=stock-? WHERE sku=?",(qty,p["sku"]))
            db.execute(c,"INSERT INTO order_items VALUES (?,?,?,?)",(oid,p["sku"],qty,p["price_cents"]))
        db.execute(c,"INSERT INTO order_events VALUES (?,?,?,?,?)",(uuid.uuid4().hex,oid,"PENDING",stamp,r.state.rid))
        result=get_order(c,oid)
    search.index(indexed(result))
    return result

@app.post("/api/orders/{oid}/status")
async def update_status(oid:str,r:Request):
    role,cid=actor(r)
    try:payload=await r.json()
    except Exception:fail(400,"INVALID_JSON","Malformed JSON.")
    target=payload.get("status") if isinstance(payload,dict) else None
    if not isinstance(target,str) or target not in VALID:fail(400,"INVALID_STATUS","Unknown status.")
    if target!="CANCELLED" and role!="admin":fail(403,"FORBIDDEN","Only admins can ship or deliver.")
    with db.transaction(write=True) as c:
        order=get_order(c,oid);own(r,order)
        if target==order["status"]:return order
        permitted={"PENDING":{"SHIPPED","CANCELLED"},"SHIPPED":{"DELIVERED"},"DELIVERED":set(),"CANCELLED":set()}
        if "D05" in DEFECTS:permitted["SHIPPED"].add("CANCELLED")
        if target not in permitted[order["status"]]:fail(409,"INVALID_TRANSITION","Order status transition is not allowed.")
        stamp=now()
        if target=="CANCELLED" and "D02" not in DEFECTS:
            for i in order["items"]:db.execute(c,"UPDATE products SET stock=stock+? WHERE sku=?",(i["quantity"],i["sku"]))
        db.execute(c,"UPDATE orders SET status=?, updated_at=? WHERE id=?",(target,stamp,oid))
        db.execute(c,"INSERT INTO order_events VALUES (?,?,?,?,?)",(uuid.uuid4().hex,oid,target,stamp,r.state.rid))
        result=get_order(c,oid)
    if not ("D01" in DEFECTS and target=="CANCELLED"):search.index(indexed(result))
    return result

@app.post("/api/test/reset")
def reset(r:Request):
    admin(r)
    if os.getenv("ORDERFLOW_ALLOW_RESET","0")!="1":fail(403,"DISABLED","Reset disabled.")
    reset_all();return {"status":"reset"}
@app.post("/api/admin/reindex")
def reindex(r:Request):
    admin(r)
    # Upsert from source of truth without deleting diagnostic logs.
    with db.transaction() as c:
        orders=db.rows(c,"SELECT id FROM orders")
        for row in orders:search.index(indexed(get_order(c,row["id"])))
    return {"indexed":len(orders)}
