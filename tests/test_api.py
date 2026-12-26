import concurrent.futures, unittest, json
from helpers import *
class API(unittest.TestCase):
    def setUp(self):reset()
    def error(self,result,status,code):
        self.assertEqual((result[0],result[1].get("error")),(status,code),result[1])
    def test_API01_health(self):
        s,b,_=api("GET","/health");self.assertEqual((s,b["status"]),(200,"ok"))
    def test_API02_list_products(self):
        s,b,_=api("GET","/api/products");self.assertEqual((s,len(b["items"])),(200,4))
    def test_API03_known_order(self):
        s,b,_=get("OF-1001");self.assertEqual((s,b["status"],b["total_cents"]),(200,"PENDING",15998))
    def test_API04_unknown_order(self):
        self.error(get("OF-9999"),404,"NOT_FOUND")
    def test_API05_missing_auth(self):
        self.error(api("GET","/api/products",token=None),401,"UNAUTHORIZED")
    def test_API06_invalid_auth(self):
        self.error(get("OF-1001","bad"),401,"UNAUTHORIZED")
    def test_API07_customer_own(self):
        self.assertEqual(get("OF-1001",C1)[0],200)
    def test_API08_customer_isolation_D04(self):
        self.error(get("OF-1002",C1),403,"FORBIDDEN")
    def test_API09_create_and_total(self):
        s,b,h=create(qty=2);self.assertEqual((s,b["status"],b["total_cents"]),(201,"PENDING",15998));self.assertTrue(h["X-Request-ID"])
    def test_API10_quantity_boundaries(self):
        for q in (0,-1,101,1.2,True,"2"):
            with self.subTest(q=q):self.error(create(qty=q),400,"INVALID_ITEMS")
    def test_API11_unknown_sku(self):
        self.error(create(sku="SKU-404"),404,"UNKNOWN_SKU")
    def test_API12_stock_rejection(self):
        self.error(create(sku="SKU-400",qty=6),409,"INSUFFICIENT_STOCK");self.assertEqual(stock("SKU-400"),5)
    def test_API13_missing_idempotency(self):
        self.error(api("POST","/api/orders",{"items":[{"sku":"SKU-200","quantity":1}]},C1),400,"INVALID_KEY")
    def test_API14_idempotent_replay_D03(self):
        a=create(key="repeat");b=create(key="repeat");self.assertEqual((a[0],b[0],a[1]["id"]),(201,200,b[1]["id"]));self.assertEqual(stock("SKU-100"),16)
    def test_API15_idempotency_conflict(self):
        create(key="same-key");self.error(create(qty=2,key="same-key"),409,"KEY_CONFLICT")
    def test_API16_duplicate_sku(self):
        self.error(api("POST","/api/orders",{"items":[{"sku":"SKU-200","quantity":1},{"sku":"SKU-200","quantity":2}]},C1,"dupe"),400,"INVALID_ITEMS")
    def test_API17_cancel_restocks_D02(self):
        x=stock("SKU-100");s,b,_=change("OF-1001","CANCELLED",C1);self.assertEqual((s,b["status"],stock("SKU-100")),(200,"CANCELLED",x+2))
    def test_API18_cancel_replay(self):
        change("OF-1001","CANCELLED",C1);x=stock("SKU-100");self.assertEqual(change("OF-1001","CANCELLED",C1)[0],200);self.assertEqual(stock("SKU-100"),x)
    def test_API19_ship_deliver(self):
        self.assertEqual(change("OF-1001","SHIPPED")[1]["status"],"SHIPPED");self.assertEqual(change("OF-1001","DELIVERED")[1]["status"],"DELIVERED")
    def test_API20_cancel_shipped_D05(self):
        self.error(change("OF-1002","CANCELLED"),409,"INVALID_TRANSITION")
    def test_API21_customer_cannot_ship(self):
        self.error(change("OF-1001","SHIPPED",C1),403,"FORBIDDEN")
    def test_API22_invalid_status(self):
        self.error(change("OF-1001","PAID"),400,"INVALID_STATUS")
    def test_API23_json_validation(self):
        self.error(api("POST","/api/orders",token=C1,key="bad",raw=b"{"),400,"INVALID_JSON")
    def test_API24_atomic_multiitem_failure(self):
        before=stock("SKU-100")
        self.error(api("POST","/api/orders",{"items":[{"sku":"SKU-100","quantity":1},{"sku":"SKU-400","quantity":6}]},C1,"atomic"),409,"INSUFFICIENT_STOCK")
        self.assertEqual(stock("SKU-100"),before)
    def test_API25_concurrent_stock_guard(self):
        def attempt(_):return create(sku="SKU-400",qty=4)[0]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(attempt,[1,2]))
        self.assertEqual(sorted(out),[201,409]);self.assertEqual(stock("SKU-400"),1)
