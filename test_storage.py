import os, tempfile, unittest
from storage import Store
class StoreTests(unittest.TestCase):
 def setUp(self):
  f=tempfile.NamedTemporaryFile(delete=False); f.close(); self.path=f.name; self.s=Store(self.path); self.s.initialize()
 def tearDown(self): os.unlink(self.path)
 def test_registration_and_isolated_history(self):
  self.s.upsert_user(111,"alice","Alice"); self.s.upsert_user(222,"bob","Bob")
  self.s.add_operation(111,"balance","blocked","not configured")
  self.assertEqual(len(self.s.history(111)),1); self.assertEqual(len(self.s.history(222)),0)
 def test_auto_and_stats(self):
  self.s.upsert_user(111,None,"Alice"); self.s.set_auto(111,True)
  self.assertEqual(self.s.get_auto_users()[0]["telegram_id"],111)
  self.assertEqual(self.s.stats()["users"],1)
if __name__ == "__main__": unittest.main()
