import os, unittest
from helpers import *
from app import db, search
def hits(params="",token=ADMIN):
    s,b,_=api("GET","/api/search"+("?" + params if params else ""),token=token)
    assert s==200,(s,b);return b
class Search(unittest.TestCase):
    def setUp(self):reset()
    def ids(self,b):return [i["id"] for i in b["items"]]
    def test_ES01_all_orders(self):self.assertEqual(hits()["total"],5)
    def test_ES02_status_filter(self):self.assertEqual(set(self.ids(hits("status=PENDING"))),{"OF-1001","OF-1005"})
    def test_ES03_sku_filter(self):self.assertEqual(set(self.ids(hits("sku=SKU-100"))),{"OF-1001","OF-1005"})
    def test_ES04_text_search(self):self.assertEqual(set(self.ids(hits("q=headphones"))),{"OF-1001","OF-1005"})
    def test_ES05_no_matches(self):self.assertEqual(hits("q=nonexistent")["total"],0)
    def test_ES06_multi_filters(self):self.assertEqual(self.ids(hits("status=SHIPPED&sku=SKU-200")),["OF-1002"])
    def test_ES07_newest_first(self):self.assertEqual(self.ids(hits()),["OF-1005","OF-1004","OF-1003","OF-1002","OF-1001"])
    def test_ES08_pagination(self):
        first=self.ids(hits("limit=2&offset=0"));second=self.ids(hits("limit=2&offset=2"))
        self.assertEqual(first+second,["OF-1005","OF-1004","OF-1003","OF-1002"]);self.assertFalse(set(first)&set(second))
    def test_ES09_customer_scope(self):self.assertEqual(set(self.ids(hits(token=C1))),{"OF-1001","OF-1003"})
    def test_ES10_cancel_sync_D01(self):
        self.assertEqual(change("OF-1001","CANCELLED",C1)[0],200)
        self.assertEqual(get("OF-1001")[1]["status"],"CANCELLED")
        self.assertIn("OF-1001",self.ids(hits("status=CANCELLED")));self.assertNotIn("OF-1001",self.ids(hits("status=PENDING")))
    def test_ES11_new_order_indexed(self):
        s,b,_=create(sku="SKU-300");self.assertEqual(s,201);self.assertIn(b["id"],self.ids(hits("sku=SKU-300")))
    def test_ES12_reindex_matches_sql(self):
        self.assertEqual(api("POST","/api/admin/reindex")[0],200)
        with db.transaction() as c:expected=db.rows(c,"SELECT id,status,total_cents FROM orders")
        actual=[{k:d[k] for k in ["id","status","total_cents"]} for d in hits()["items"]]
        self.assertEqual(sorted(actual,key=lambda x:x["id"]),sorted(expected,key=lambda x:x["id"]))
    @unittest.skipUnless(search.ELASTIC_URL,"Requires real Elasticsearch")
    def test_ES13_direct_document(self):
        d=search.es("GET","/orderflow-orders/_doc/OF-1001");self.assertEqual((d["_source"]["status"],d["_source"]["total_cents"]),("PENDING",15998))
    @unittest.skipUnless(search.ELASTIC_URL,"Requires real Elasticsearch")
    def test_ES14_direct_status_aggregation(self):
        d=search.es("POST","/orderflow-orders/_search",{"size":0,"aggs":{"states":{"terms":{"field":"status"}}}})
        counts={b["key"]:b["doc_count"] for b in d["aggregations"]["states"]["buckets"]}
        self.assertEqual(counts,{"PENDING":2,"SHIPPED":1,"DELIVERED":1,"CANCELLED":1})
    @unittest.skipUnless(search.ELASTIC_URL,"Requires real Elasticsearch")
    def test_ES15_request_log_correlation(self):
        s,b,h=get("OF-9999");self.assertEqual(s,404)
        r=search.es("POST","/orderflow-logs/_search",{"query":{"term":{"request_id":h["X-Request-ID"]}}})
        self.assertEqual(r["hits"]["total"]["value"],1)
        self.assertEqual((r["hits"]["hits"][0]["_source"]["status"],r["hits"]["hits"][0]["_source"]["level"]),(404,"WARN"))
