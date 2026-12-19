from datetime import date
from pathlib import Path
import tempfile
import unittest
import demo_v6
from executive_demo import sample_snapshot,ALL
from employee_intelligence import sample_data,saved_data,summarize

class EmployeeIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.a,self.b=date(2026,11,1),date(2026,11,30)

    def test_sample_reconciles_with_executive(self):
        for site in (ALL,"Demo Plant A","Demo Plant B"):
            s=sample_snapshot(self.a,self.b,site)
            d=summarize(self.a,self.b,site,"complete",sample_data(self.a,self.b,site))
            people=d["employees"]
            self.assertEqual(len(people),s["headcount"])
            self.assertEqual(sum(p["present"] for p in people),s["present_person_days"])
            self.assertEqual(sum(p["absent"] for p in people),s["absent_person_days"])
            self.assertAlmostEqual(sum(p["payroll"][0]["gross"] for p in people),s["gross"],places=2)
            self.assertAlmostEqual(sum(p["payroll"][0]["net"] for p in people),s["net"],places=2)
            self.assertEqual(sum(x["present"] for x in d["trend"]),s["present_person_days"])

    def test_partial_month_and_outside(self):
        d=summarize(self.a,date(2026,11,15),ALL,"complete",sample_data(self.a,date(2026,11,15),ALL))
        self.assertTrue(all(not p["payroll"] for p in d["employees"]))
        for a,b,site in [(self.a,self.b,"Demo Office"),(date(2027,1,1),date(2027,1,31),ALL)]:
            d=summarize(a,b,site,"complete",sample_data(a,b,site))
            self.assertFalse(d["coverage"]);self.assertEqual(d["employees"],[])

    def test_saved_records_read_only(self):
        old=demo_v6.DB
        with tempfile.TemporaryDirectory() as tmp:
            try:
                demo_v6.DB=Path(tmp)/"v6.sqlite3"
                demo_v6.init()
                with demo_v6.db() as c:
                    c.executescript("""
                    CREATE TABLE daily_attendance_v13(id TEXT,day TEXT,status TEXT);
                    CREATE TABLE lifecycle_v1152(seq INTEGER,id TEXT,kind TEXT,effective TEXT,department TEXT,designation TEXT,site TEXT,old_salary INTEGER,new_salary INTEGER,note TEXT);
                    CREATE TABLE warnings_v1153(id TEXT,issued TEXT,subject TEXT);
                    CREATE TABLE documents_v12(id TEXT,kind TEXT,category TEXT,expiry TEXT);
                    CREATE TABLE payroll_v7(id TEXT,month TEXT,gross REAL,net REAL);
                    CREATE TABLE payroll_control(month TEXT,status TEXT);
                    INSERT INTO daily_attendance_v13 VALUES('DEMO-001','2026-11-02','Present'),('DEMO-001','2026-11-03','Absent'),('DEMO-001','2026-11-04','Leave');
                    INSERT INTO lifecycle_v1152 VALUES(1,'DEMO-001','Joining','2024-01-01','Production','Operator','Demo Plant A',NULL,NULL,'');
                    INSERT INTO lifecycle_v1152 VALUES(2,'DEMO-001','Transfer','2027-01-01','Future','Future','Demo Plant A',NULL,NULL,'');
                    INSERT INTO warnings_v1153 VALUES('DEMO-001','2026-11-01','Test warning');
                    INSERT INTO documents_v12 VALUES('DEMO-001','Document','General','2026-11-05');
                    INSERT INTO payroll_v7 VALUES('DEMO-001','2026-11',100,90),('DEMO-001','2026-10',200,180);
                    INSERT INTO payroll_control VALUES('2026-11','Draft'),('2026-10','Locked');
                    """)
                before=demo_v6.DB.read_bytes()
                d=summarize(self.a,self.b,"Demo Plant A","recorded",saved_data(self.a,self.b,"Demo Plant A"))
                p=d["employees"][0]
                self.assertEqual(len(d["employees"]),1)
                self.assertEqual((p["present"],p["absent"],p["other"]),(1,1,1))
                self.assertEqual(p["department"],"Production");self.assertEqual(p["expired_count"],1)
                self.assertEqual(p["payroll"],[]);self.assertEqual(len(p["warnings"]),1)
                start=date(2026,10,1)
                q=summarize(start,self.b,ALL,"recorded",saved_data(start,self.b,ALL))["employees"][0]
                self.assertEqual(q["payroll"][0]["month"],"2026-10")
                self.assertEqual(demo_v6.DB.read_bytes(),before)
            finally: demo_v6.DB=old

if __name__=="__main__":unittest.main()
