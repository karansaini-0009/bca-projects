import tempfile,unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
class PantryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.old=app.DB; app.DB=Path(self.tmp.name)/'test.sqlite3'
 def tearDown(self): app.DB=self.old; self.tmp.cleanup()
 def test_add_and_search(self):
  app.add_item('Rice','Grains',4,2,'kg'); self.assertEqual(app.list_items('grain')[0]['quantity'],4)
 def test_duplicate_names_are_rejected(self):
  app.add_item('Rice','Grains',4,2)
  with self.assertRaises(Exception): app.add_item('rice','Staples',2,1)
 def test_stock_adjustment_and_no_negative_stock(self):
  item=app.add_item('Soap','Cleaning',3,1); self.assertEqual(app.adjust_stock(item['id'],-2)['quantity'],1)
  with self.assertRaises(ValueError): app.adjust_stock(item['id'],-2)
 def test_validation(self):
  with self.assertRaises(ValueError): app.add_item('','Food',1,0)
  with self.assertRaises(ValueError): app.add_item('Oil','Food',-1,0)
 def test_missing_item(self):
  with self.assertRaises(LookupError): app.adjust_stock(99,1)
if __name__=='__main__': unittest.main()
