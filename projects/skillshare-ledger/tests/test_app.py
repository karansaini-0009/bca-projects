import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import app

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Path(self.tmp.name)/'test.sqlite3'
        self.patch=patch.object(app,'DB',self.db); self.patch.start(); app.connect().close()
    def tearDown(self): self.patch.stop(); self.tmp.cleanup()
    def sample(self, **kw):
        d=dict(title='Intro to Python',host='Asha',category='Coding',starts='2027-01-10 10:00',seats=2,details='Loops and lists'); d.update(kw); return d
    def test_add_and_list(self):
        item=app.add_session(self.sample()); self.assertEqual(item['booked'],0); self.assertEqual(len(app.list_sessions()),1)
    def test_required_fields(self):
        with self.assertRaisesRegex(ValueError,'required'): app.add_session(self.sample(title=''))
    def test_seat_range(self):
        with self.assertRaisesRegex(ValueError,'between'): app.add_session(self.sample(seats=0))
    def test_invalid_seat_type(self):
        with self.assertRaisesRegex(ValueError,'whole number'): app.add_session(self.sample(seats='many'))
    def test_booking_increments(self):
        item=app.add_session(self.sample()); self.assertEqual(app.book(item['id'])['booked'],1)
    def test_full_session_rejects_booking(self):
        item=app.add_session(self.sample(seats=1)); app.book(item['id'])
        with self.assertRaisesRegex(ValueError,'full'): app.book(item['id'])
    def test_missing_session(self):
        with self.assertRaisesRegex(KeyError,'not found'): app.book(999)
    def test_capacity_never_exceeded(self):
        item=app.add_session(self.sample(seats=1)); app.book(item['id'])
        self.assertEqual(app.list_sessions()[0]['booked'],1)

if __name__=='__main__': unittest.main()