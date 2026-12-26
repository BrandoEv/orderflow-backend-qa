"""Import actual JUnit outcomes into existing mapped Xray Cloud Test issues.
Defaults to dry run. Never send credentials or mark skipped tests as passed.
"""
import argparse,csv,json,os,re,urllib.request,urllib.error,xml.etree.ElementTree as ET
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("junit");p.add_argument("--map",default="xray/test-key-map.csv");p.add_argument("--project",required=True);p.add_argument("--submit",action="store_true");p.add_argument("--execution-key");a=p.parse_args()
mapping={r["test_id"]:r["jira_test_key"].strip() for r in csv.DictReader(open(a.map))}
tests=[];unmapped=[]
for case in ET.parse(a.junit).getroot().iter("testcase"):
    if case.find("skipped") is not None:continue
    match=re.search(r"(API\d{2}|SQL\d{2}|ES\d{2})",case.attrib["name"])
    if not match:continue
    tid=match.group(1);key=mapping.get(tid,"")
    if not key:
        unmapped.append(tid);continue
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*-\d+",key):raise SystemExit("Invalid Jira test key for "+tid)
    failure=case.find("failure");error=case.find("error")
    failed=failure is not None or error is not None
    tests.append({"testKey":key,"status":"FAILED" if failed else "PASSED","comment":tid+" — generated from actual OrderFlow JUnit execution"})
if unmapped:print("Unmapped tests:",", ".join(unmapped))
payload={"info":{"project":a.project,"summary":"OrderFlow automated QA execution"},"tests":tests}
if a.execution_key:payload["testExecutionKey"]=a.execution_key
if not a.submit:
    print(json.dumps(payload,indent=2));raise SystemExit(0)
if unmapped or not tests:raise SystemExit("Populate every executed test mapping before submission.")
base=os.getenv("XRAY_BASE_URL","https://xray.cloud.getxray.app").rstrip("/")
if not base.startswith("https://"):raise SystemExit("HTTPS required")
cid=os.environ["XRAY_CLIENT_ID"];secret=os.environ["XRAY_CLIENT_SECRET"]
def post(path,body,token=None):
    headers={"Content-Type":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    with urllib.request.urlopen(urllib.request.Request(base+path,data=json.dumps(body).encode(),headers=headers,method="POST"),timeout=60) as r:return json.load(r)
token=post("/api/v2/authenticate",{"client_id":cid,"client_secret":secret})
result=post("/api/v2/import/execution",payload,token)
print(json.dumps(result,indent=2))
