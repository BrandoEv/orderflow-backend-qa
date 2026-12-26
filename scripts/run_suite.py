"""Run real test methods, emit JUnit XML for GitHub Actions and Xray."""
import argparse, sys, time, unittest, xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser();p.add_argument("--out",default="run-output/orderflow.xml");a=p.parse_args()
class Result(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.records=[];self.started={}
    def startTest(self,test):
        self.started[test]=time.perf_counter();super().startTest(test)
    def record(self,test,status,detail=""):
        self.records.append((test.id(),status,detail,time.perf_counter()-self.started[test]))
    def addSuccess(self,test):super().addSuccess(test);self.record(test,"passed")
    def addFailure(self,test,err):super().addFailure(test,err);self.record(test,"failure",self._exc_info_to_string(err,test))
    def addError(self,test,err):super().addError(test,err);self.record(test,"error",self._exc_info_to_string(err,test))
    def addSkip(self,test,reason):super().addSkip(test,reason);self.record(test,"skipped",reason)
suite=unittest.defaultTestLoader.discover(str(ROOT/"tests"))
r=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
# The suite records actual execution; these tests use no unittest subTests in failing normal runs.
# A failing subtest is recorded as its parent method to avoid false passes.
for sub,detail in r.failures+r.errors:
    parent=getattr(sub,"test_case",None)
    if parent and not any(n==parent.id() for n,*_ in r.records):
        r.record(parent,"failure",detail)
xml=ET.Element("testsuite",{"name":"OrderFlow","tests":str(r.testsRun),"failures":str(sum(s=="failure" for _,s,_,_ in r.records)),"errors":str(sum(s=="error" for _,s,_,_ in r.records)),"skipped":str(len(r.skipped))})
for name,status,detail,duration in r.records:
    classname,method=name.rsplit(".",1)
    t=ET.SubElement(xml,"testcase",{"classname":classname,"name":method,"time":f"{duration:.4f}"})
    if status!="passed":ET.SubElement(t,status,{"message":detail.splitlines()[-1] if detail else status}).text=detail
path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
ET.ElementTree(xml).write(path,encoding="utf-8",xml_declaration=True)
raise SystemExit(not r.wasSuccessful())
