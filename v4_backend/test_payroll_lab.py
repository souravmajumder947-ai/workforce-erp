import io,tempfile,unittest
from pathlib import Path
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader
import payroll_lab as v17
import attendance_lab as v16
import demo_v6
class PayrollTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();root=Path(self.tmp.name)
        self.old=(v17.DB,v16.LAB_DB,demo_v6.DB)
        v17.DB=root/"v17.sqlite3";v16.LAB_DB=root/"v16.sqlite3";demo_v6.DB=root/"original.sqlite3"
        v16.LAB_DB.write_bytes(b"LOCKED V16 SENTINEL");demo_v6.DB.write_bytes(b"ORIGINAL LOCKED PAYROLL SENTINEL")
        app=FastAPI()
        def identity(x_role:str=Header("")):
            if not x_role:raise HTTPException(401,"Sign in")
            return "test",x_role
        v17.install_payroll_lab(app,identity);self.c=TestClient(app)
        self.hr={"x-role":"hr"};self.admin={"x-role":"admin"};self.md={"x-role":"md"}
        self.root="/v17/runs"
        r=self.c.post(self.root,json={"month":"2026-11"},headers=self.hr);self.assertEqual(r.status_code,200)
        self.d=r.json();self.path=self.root+"/"+self.d["id"];self.e=self.d["inputs"][0]
    def tearDown(self):
        self.assertEqual(v16.LAB_DB.read_bytes(),b"LOCKED V16 SENTINEL");self.assertEqual(demo_v6.DB.read_bytes(),b"ORIGINAL LOCKED PAYROLL SENTINEL")
        v17.DB,v16.LAB_DB,demo_v6.DB=self.old;self.tmp.cleanup()
    def step(self,action,role,state):
        r=self.c.post(self.path+"/transition",json={"action":action},headers=role)
        self.assertEqual(r.status_code,200,r.text[:250]);self.assertEqual(r.json()["state"],state);return r.json()
    def edit(self,**kw):
        payload=dict(paid_days=self.e["paid_days"],approved_ot=self.e["approved_ot"],structure=self.e["structure"],reason="Fictional combined correction");payload.update(kw)
        return self.c.put(self.path+"/employee/"+self.e["employee_id"],json=payload,headers=self.hr)
    def test_baseline_and_exports(self):
        self.assertEqual(self.d["summary"]["employees"],76);self.assertEqual(self.d["summary"]["records"],1900)
        self.assertEqual(self.c.get(self.path+"/slips",headers=self.hr).status_code,409)
        self.assertEqual(self.c.get(self.path+"/export",headers=self.hr).status_code,409)
        self.step("submit",self.hr,"HR Review");self.step("approve_inputs",self.admin,"Inputs Approved")
        d=self.step("calculate",self.hr,"Payroll Draft")
        self.assertEqual(d["summary"]["gross"],1570830);self.assertEqual(d["summary"]["net"],1453017.75);self.assertEqual(d["summary"]["variance"],0)
        for e in d["results"]:
            self.assertAlmostEqual(sum(e["earned_components"].values()),e["earned"],places=2)
            self.assertAlmostEqual(e["earned"]+e["fixed"]+e["ot_pay"],e["gross"],places=2)
            self.assertAlmostEqual(e["gross"]-e["deductions"],e["net"],places=2)
        self.step("approve_payroll",self.admin,"Payroll Approved");self.step("lock",self.admin,"Lab Locked")
        single=self.c.get(self.path+"/slips?employee_id="+self.e["employee_id"],headers=self.hr)
        self.assertEqual(single.status_code,200);pdf=PdfReader(io.BytesIO(single.content));self.assertEqual(len(pdf.pages),1);self.assertIn("DEMO ONLY",pdf.pages[0].extract_text())
        bulk=self.c.get(self.path+"/slips",headers=self.hr);self.assertEqual(len(PdfReader(io.BytesIO(bulk.content)).pages),76)
        xls=self.c.get(self.path+"/export",headers=self.hr);w=load_workbook(io.BytesIO(xls.content));self.assertEqual(w.active.max_row,77)
        self.assertEqual(self.c.get(self.path+"/slips?employee_id=DEMO-001",headers=self.hr).status_code,404)
        summary=self.c.get("/v17/summary?month=2026-11",headers=self.md).json();self.assertNotIn("inputs",summary);self.assertEqual(summary["summary"]["gross"],1570830)
        s1=self.c.get("/v17/summary?month=2026-11&site=Demo+Plant+A",headers=self.md).json()["summary"];s2=self.c.get("/v17/summary?month=2026-11&site=Demo+Plant+B",headers=self.md).json()["summary"]
        self.assertEqual(s1["employees"]+s2["employees"],76);self.assertAlmostEqual(s1["gross"]+s2["gross"],1570830)
    def test_hr_adjustment_and_lock(self):
        self.assertEqual(self.edit(paid_days=31).status_code,422)
        self.assertEqual(self.edit(paid_days=1,approved_ot=2).status_code,422)
        self.assertEqual(self.edit(paid_days=23.1).status_code,422)
        self.assertEqual(self.edit(reason="").status_code,422)
        s=dict(self.e["structure"]);s["fixed_variable"]+=100;s["basic"]+=25
        r=self.edit(paid_days=self.e["paid_days"]+0.5,approved_ot=self.e["approved_ot"]+0.5,structure=s)
        self.assertEqual(r.status_code,200,r.text[:300]);self.assertEqual(r.json()["summary"]["adjusted_employees"],1)
        self.assertEqual(r.json()["log"][-1]["before"]["structure"],self.e["structure"])
        self.step("submit",self.hr,"HR Review");self.assertEqual(self.edit().status_code,409)
        self.assertEqual(self.c.post(self.path+"/transition",json={"action":"approve_inputs"},headers=self.hr).status_code,403)
        self.step("approve_inputs",self.admin,"Inputs Approved");d=self.step("calculate",self.hr,"Payroll Draft")
        e=d["results"][0];self.assertEqual(e["paid_days"],self.e["present"]+0.5);self.assertEqual(e["fixed"],1900);self.assertGreater(e["variance"],0)
        self.assertEqual(d["summary"]["variance"],e["variance"])
        self.assertEqual(self.c.post(self.path+"/transition",json={"action":"approve_payroll"},headers=self.hr).status_code,403)
        self.step("approve_payroll",self.admin,"Payroll Approved");self.assertEqual(self.c.post(self.path+"/transition",json={"action":"lock"},headers=self.hr).status_code,403)
        frozen=self.step("lock",self.admin,"Lab Locked")
        self.assertEqual(self.edit().status_code,409);self.assertEqual(self.c.post(self.path+"/transition",json={"action":"calculate"},headers=self.admin).status_code,409)
        self.assertEqual(self.c.get(self.path,headers=self.admin).json(),frozen)
    def test_access_and_other_months(self):
        self.assertEqual(self.c.get(self.path,headers=self.md).status_code,403);self.assertEqual(self.c.get(self.path).status_code,401)
        self.assertEqual(self.c.post(self.path+"/transition",json={"action":"calculate"},headers=self.hr).status_code,409)
        self.assertEqual(self.c.post(self.root,json={"month":"2025-11"},headers=self.hr).status_code,422)
        for month,days in (("2026-10",27),("2026-12",27)):
            r=self.c.post(self.root,json={"month":month},headers=self.hr);self.assertEqual(r.status_code,200)
            self.assertEqual(r.json()["summary"]["records"],76*days)
        self.assertFalse(self.c.get("/v17/summary?month=2026-11",headers=self.md).json()["available"])
if __name__=="__main__":unittest.main()
