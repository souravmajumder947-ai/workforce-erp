import base64,io,tempfile,unittest
from pathlib import Path
from fastapi import FastAPI,HTTPException,Header
from fastapi.testclient import TestClient
from openpyxl import load_workbook
import attendance_lab as lab
import demo_v6
class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=lab.LAB_DB;self.old_db=demo_v6.DB
        lab.LAB_DB=Path(self.tmp.name)/"lab.sqlite3"
        demo_v6.DB=Path(self.tmp.name)/"untouched_original.sqlite3"
        demo_v6.DB.write_bytes(b"LOCKED PAYROLL SENTINEL")
        app=FastAPI()
        def identity(x_role:str=Header("")):
            if not x_role:raise HTTPException(401,"Sign in")
            return "test",x_role
        lab.install_lab(app,identity);self.c=TestClient(app)
        self.hr={"x-role":"hr"};self.admin={"x-role":"admin"};self.md={"x-role":"md"}
        self.root="/v16/runs";r=self.c.post(self.root,json={"month":"2026-11"},headers=self.hr)
        self.assertEqual(r.status_code,200);self.id=r.json()["id"];self.path=self.root+"/"+self.id
    def tearDown(self):
        self.assertEqual(demo_v6.DB.read_bytes(),b"LOCKED PAYROLL SENTINEL")
        lab.LAB_DB=self.old;demo_v6.DB=self.old_db;self.tmp.cleanup()
    def test_complete_workflow(self):
        self.assertEqual(self.c.get(self.path,headers=self.md).status_code,403)
        self.assertEqual(self.c.post(self.path+"/transition",json={"action":"calculate"},headers=self.hr).status_code,409)
        r=self.c.post(self.path+"/import",json={"generated":True},headers=self.hr)
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()["summary"]["records"],1900)
        self.assertEqual(self.c.get(self.path,headers=self.hr).json()["state"],"Draft")
        r=self.c.post(self.path+"/import",json={"generated":True,"confirm":True},headers=self.hr)
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()["attendance"]["present"],1800)
        for action,role,state in [("submit",self.hr,"HR Review"),("approve_attendance",self.admin,"Attendance Approved"),("calculate",self.hr,"Payroll Draft"),("approve_payroll",self.admin,"Payroll Approved"),("lock",self.admin,"Lab Locked")]:
            if action in ("approve_attendance","approve_payroll","lock"):self.assertEqual(self.c.post(self.path+"/transition",json={"action":action},headers=self.hr).status_code,403)
            r=self.c.post(self.path+"/transition",json={"action":action},headers=role)
            self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()["state"],state)
            if action=="submit":self.assertEqual(self.c.post(self.path+"/import",json={"generated":True,"confirm":True},headers=self.hr).status_code,409)
        d=r.json();self.assertEqual(d["payroll"]["gross"],1570830);self.assertEqual(d["payroll"]["net"],1453017.75)
        self.assertEqual(d["attendance"]["ot_days"],77);self.assertEqual(d["payroll"]["gross"],d["reference"]["gross"])
        self.assertEqual(self.c.post(self.path+"/transition",json={"action":"calculate"},headers=self.admin).status_code,409)
        self.assertEqual(self.c.post(self.path+"/import",json={"generated":True,"confirm":True},headers=self.admin).status_code,409)
        s=self.c.get("/v16/summary?month=2026-11&site=Demo+Plant+A",headers=self.md).json()
        self.assertTrue(s["available"]);self.assertNotIn("employee_rows",s);self.assertEqual(s["payroll"]["gross"],s["reference"]["gross"])
        r=self.c.get(self.path+"/export",headers=self.hr);self.assertEqual(r.status_code,200)
        self.assertEqual(load_workbook(io.BytesIO(r.content)).active.max_row,77)
    def test_workbook_duplicates_and_incomplete(self):
        r=self.c.get("/v16/template/2026-11",headers=self.hr);self.assertEqual(r.status_code,200)
        encoded=lambda b:base64.b64encode(b).decode()
        preview=self.c.post(self.path+"/import",json={"data":encoded(r.content)},headers=self.hr)
        self.assertEqual(preview.status_code,200,preview.text)
        w=load_workbook(io.BytesIO(r.content));s=w.active;s.append([x.value for x in s[2]])
        b=io.BytesIO();w.save(b)
        result=self.c.post(self.path+"/import",json={"data":encoded(b.getvalue()),"confirm":True},headers=self.hr)
        self.assertEqual(result.status_code,422);self.assertIn("Duplicate",result.json()["detail"])
        w=load_workbook(io.BytesIO(r.content));w.active.delete_rows(2);b=io.BytesIO();w.save(b)
        result=self.c.post(self.path+"/import",json={"data":encoded(b.getvalue()),"confirm":True},headers=self.hr)
        self.assertEqual(result.status_code,422);self.assertIn("Incomplete",result.json()["detail"])
        self.assertEqual(self.c.get(self.path,headers=self.hr).json()["state"],"Draft")
    def test_access_and_isolation(self):
        self.assertEqual(self.c.get(self.root,headers=self.md).status_code,403)
        self.assertEqual(self.c.get(self.root).status_code,401)
        self.assertFalse(self.c.get("/v16/summary?month=2026-11",headers=self.md).json()["available"])
if __name__=="__main__":unittest.main()
