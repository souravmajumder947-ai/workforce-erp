import unittest
from demo_v6 import Pay, calculate
from fastapi import HTTPException

class PayrollTests(unittest.TestCase):
    def test_calendar_days_and_fixed_allowance(self):
        p=Pay(salary=30000,month="2026-11",paid_days=26,ot_days=1,fixed=2000,pf=1800,esic=0,other=200)
        self.assertEqual(calculate(p),{"earned":26000.0,"ot":1000.0,"fixed":2000,"gross":29000.0,"deductions":2000,"net":27000.0})
    def test_fixed_not_prorated(self):
        p=Pay(salary=30000,month="2026-11",paid_days=0,ot_days=0,fixed=2000,pf=0,esic=0,other=0)
        self.assertEqual(calculate(p)["net"],2000)
    def test_invalid_days(self):
        p=Pay(salary=30000,month="2026-11",paid_days=31,ot_days=0,fixed=0,pf=0,esic=0,other=0)
        with self.assertRaises(HTTPException):calculate(p)
if __name__=="__main__":unittest.main()
