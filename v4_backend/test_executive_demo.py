import unittest
from datetime import date
from executive_demo import sample_snapshot, ALL

class ExecutiveSampleTests(unittest.TestCase):
    def setUp(self):
        self.start,self.end=date(2026,11,1),date(2026,11,30)
        self.d=sample_snapshot(self.start,self.end,ALL)

    def test_full_month(self):
        d=self.d
        self.assertEqual(d["scheduled_days"],25) # November 2026 has five Sundays
        self.assertEqual(len(d["machines"]),50)
        self.assertEqual(d["headcount"],76)
        self.assertEqual(d["scheduled_person_days"],1900)
        self.assertEqual(d["present_person_days"]+d["absent_person_days"],1900)
        self.assertAlmostEqual(d["attendance_rate"]+d["absenteeism"],100,places=2)
        self.assertEqual(d["gross"],d["earned"]+d["fixed"]+d["ot"])
        self.assertAlmostEqual(d["net"],d["gross"]-d["deductions"],places=2)
        self.assertEqual(d["previous_start"],"2026-10-01")
        self.assertEqual(d["previous_end"],"2026-10-31")
        self.assertTrue(all(r["target"]>0 for r in d["machines"]))

    def test_plants_reconcile(self):
        a,b=(sample_snapshot(self.start,self.end,p) for p in ("Demo Plant A","Demo Plant B"))
        for k in ("tons","headcount","gross","present_person_days","absent_person_days","manpower_entries"):
            self.assertAlmostEqual(a[k]+b[k],self.d[k],places=2)

    def test_partial_and_outside(self):
        self.assertIsNone(sample_snapshot(self.start,date(2026,11,10),ALL)["gross"])
        for d in (sample_snapshot(date(2027,1,1),date(2027,1,31),ALL),sample_snapshot(self.start,self.end,"Demo Office")):
            self.assertEqual(d["machines"],[])
            self.assertIsNone(d["gross"])
            self.assertIsNone(d["attendance_rate"])
        with self.assertRaises(ValueError): sample_snapshot(self.end,self.start,ALL)

    def test_repeatability(self):
        self.assertEqual(self.d,sample_snapshot(self.start,self.end,ALL))

if __name__=="__main__": unittest.main()
