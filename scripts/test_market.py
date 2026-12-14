import unittest
from datetime import datetime, date, timedelta, timezone
from update_market import snapshot, empty

NOW = datetime(2026, 12, 14, 5, 17, tzinfo=timezone.utc)

def rows(n=260):
    day = date(2026,12,11)
    out = []
    while len(out)<n:
        if day.weekday()<5:
            out.append({'date':day.isoformat(),'close':100 if out else 80})
        day -= timedelta(days=1)
    return out

class MarketTests(unittest.TestCase):
    def test_exact_threshold(self):
        s=snapshot('us',rows(),'Test',NOW)
        self.assertEqual(s['close'],80)
        self.assertEqual(s['peak252'],100)
        self.assertEqual(s['sessions'],252)
        self.assertEqual(s['date'],'2026-12-11')
    def test_sweden(self):
        self.assertEqual(snapshot('se',rows(),'Test',NOW)['index'],'OMXS30')
    def test_ignore_unfinished(self):
        s=snapshot('us',rows()+[{'date':'2026-12-14','close':1000}],'Test',NOW)
        self.assertEqual(s['peak252'],100)
    def test_rolling_window(self):
        r=rows();r[252]['close']=10000
        self.assertEqual(snapshot('us',r,'Test',NOW)['peak252'],100)
    def test_short(self):
        with self.assertRaises(ValueError):snapshot('us',rows(251),'Test',NOW)
    def test_invalid(self):
        for value in (0,-1,'nan','inf'):
            r=rows();r[0]['close']=value
            with self.assertRaises(ValueError):snapshot('us',r,'Test',NOW)
    def test_duplicates(self):
        with self.assertRaises(ValueError):snapshot('us',rows()+[{'date':'2026-12-11','close':99}],'Test',NOW)
    def test_stale(self):
        with self.assertRaises(ValueError):snapshot('us',rows(),'Test',NOW+timedelta(days=5))
    def test_empty(self):
        self.assertIsNone(empty('se')['close'])
    def test_attribution(self):
        with self.assertRaises(ValueError):snapshot('us',rows(),' ',NOW)
if __name__=='__main__':unittest.main()
