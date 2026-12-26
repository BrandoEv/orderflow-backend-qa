import json, re, unittest
from pathlib import Path
from helpers import *
from app import db
ROOT=Path(__file__).resolve().parents[1]
spec=(ROOT/"sql/checks.sql").read_text()
queries={key:sql.strip() for key,title,sql in re.findall(r"-- (SQL\d{2}) \| ([^\n]+)\n(.*?)(?=-- SQL|\Z)",spec,re.S)}
expected=json.loads((ROOT/"sql/expected.json").read_text())

class SQL(unittest.TestCase):
    def setUp(self):reset()
def make_test(key):
    def run(self):
        if key=="SQL17":self.assertEqual(change("OF-1001","CANCELLED",C1)[0],200)
        if key=="SQL18":create(key="sql-repeat");create(key="sql-repeat")
        if key=="SQL19":
            s,b,_=api("POST","/api/orders",{"items":[{"sku":"SKU-100","quantity":1},{"sku":"SKU-200","quantity":3}]},C1,"multi")
            self.assertEqual(s,201)
        if key=="SQL20":self.assertEqual(change("OF-1001","CANCELLED",C1)[0],200)
        with db.transaction() as c:actual=db.one(c,queries[key])["value"]
        self.assertEqual(actual,expected[key],queries[key])
    run.__name__="test_"+key
    return run
for key in queries:setattr(SQL,"test_"+key,make_test(key))
