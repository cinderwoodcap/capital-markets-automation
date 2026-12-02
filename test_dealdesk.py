import unittest
import json
from pathlib import Path
from datetime import date
from copy import deepcopy
from dealdesk import build, assess, covenant_status

class DealDeskTests(unittest.TestCase):
    def setUp(self):
        self.rows=json.loads((Path(__file__).parent/'examples/deals.json').read_text())
        self.as_of=date(2026,12,1)
    def test_active_face_value(self):
        self.assertEqual(build(self.rows,self.as_of)['active_face_value_usd'],79000000)
    def test_overdue_and_closing_conditions(self):
        r=assess(self.rows[0],self.as_of)
        self.assertEqual(r['priority'],'critical')
        self.assertIn('overdue next action',r['flags'])
        self.assertIn('unresolved closing conditions',r['flags'])
    def test_closed_covenant_breach(self):
        r=assess(self.rows[3],self.as_of)
        self.assertIn('reported covenant breach',r['flags'])
        self.assertEqual(r['priority'],'critical')
    def test_maximum_covenant(self):
        self.assertEqual(covenant_status(dict(direction='max',actual=3.5,limit=4))['status'],'pass')
        self.assertEqual(covenant_status(dict(direction='max',actual=4.1,limit=4))['status'],'breach')
    def test_watch_boundary(self):
        self.assertEqual(covenant_status(dict(direction='min',actual=1.25,limit=1.25))['status'],'watch')
    def test_duplicate_deals(self):
        with self.assertRaises(ValueError):
            build(self.rows+[self.rows[0]],self.as_of)
    def test_missing_evidence(self):
        d=deepcopy(self.rows[0]);d['diligence'][0]['evidence']=None
        self.assertIn('completion or waiver lacks evidence',assess(d,self.as_of)['flags'])
    def test_hold_does_not_trigger_missing_action(self):
        self.assertEqual(assess(self.rows[4],self.as_of)['priority'],'normal')
    def test_stale_measurement(self):
        d=deepcopy(self.rows[3]);d['covenants'][0]['measured_on']='2026-06-01'
        self.assertIn('covenant data stale or invalid',assess(d,self.as_of)['flags'])

if __name__=='__main__':
    unittest.main()
