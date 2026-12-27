import unittest,importlib.util,pathlib
from datetime import datetime
path=pathlib.Path(__file__).resolve().parents[1]/'custom_components/pakistan_gas_schedule/schedule.py'
spec=importlib.util.spec_from_file_location('schedule',path)
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)

class ScheduleTests(unittest.TestCase):
    def dt(self,h,m=0,day=28):return datetime(2026,12,day,h,m,tzinfo=s.PK)
    def test_default_hours(self):
        self.assertEqual(sum(b-a for a,b in s.parse_windows(s.DEFAULT)),480)
    def test_boundaries(self):
        w=s.parse_windows(s.DEFAULT)
        self.assertEqual(s.boundaries(w,self.dt(6,29)),(False,self.dt(6,30),self.dt(9)))
        self.assertTrue(s.boundaries(w,self.dt(6,30))[0])
        self.assertFalse(s.boundaries(w,self.dt(9))[0])
        self.assertEqual(s.boundaries(w,self.dt(21))[1],self.dt(6,30,29))
    def test_overnight(self):
        w=s.parse_windows('22:00-05:00')
        self.assertEqual(s.boundaries(w,self.dt(23))[2],self.dt(5,0,29))
        self.assertTrue(s.boundaries(w,self.dt(0))[0])
    def test_invalid(self):
        for x in ['06:00-06:00','06:00-09:00,08:00-10:00','25:00-26:00','06:00','24:00-03:00']:
            with self.assertRaises(ValueError):s.parse_windows(x)
    def test_all_none(self):
        self.assertEqual(s.boundaries(s.parse_windows('all'),self.dt(12)),(True,None,None))
        self.assertEqual(s.boundaries(s.parse_windows('none'),self.dt(12)),(False,None,None))
    def test_calendar(self):
        self.assertEqual(len(list(s.events(s.parse_windows(s.DEFAULT),self.dt(0),self.dt(0,0,29)))),3)
    def test_record(self):
        r=s.bundled('sngpl');self.assertEqual(s.validate_record(r,'sngpl'),r)
        with self.assertRaises(ValueError):s.validate_record({**r,'revision':True},'sngpl')
        with self.assertRaises(ValueError):s.validate_record({**r,'source':'http://example.com'},'sngpl')
        with self.assertRaises(ValueError):s.validate_record(r,'ssgc')

if __name__=='__main__':unittest.main()
