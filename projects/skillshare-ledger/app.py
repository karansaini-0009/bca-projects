"""SkillShare Ledger: a tiny offline workshop and skill-swap booking app."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import json, sqlite3, threading

ROOT = Path(__file__).parent
DB = ROOT / 'skillshare.sqlite3'
LOCK = threading.Lock()

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('''CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
        host TEXT NOT NULL, category TEXT NOT NULL, seats INTEGER NOT NULL CHECK(seats >= 0),
        booked INTEGER NOT NULL DEFAULT 0 CHECK(booked >= 0 AND booked <= seats),
        starts TEXT NOT NULL, details TEXT NOT NULL DEFAULT '')''')
    return db

def list_sessions():
    with LOCK, connect() as db:
        return [dict(r) for r in db.execute('SELECT * FROM sessions ORDER BY starts, id')]

def add_session(data):
    fields = [str(data.get(k, '')).strip() for k in ('title','host','category','starts')]
    title, host, category, starts = fields
    details = str(data.get('details','')).strip()
    try: seats = int(data.get('seats', 0))
    except (TypeError, ValueError): raise ValueError('Seats must be a whole number')
    if not all((title, host, category, starts)): raise ValueError('Title, host, category and date are required')
    if not 1 <= seats <= 100: raise ValueError('Seats must be between 1 and 100')
    with LOCK, connect() as db:
        cur = db.execute('INSERT INTO sessions(title,host,category,seats,starts,details) VALUES(?,?,?,?,?,?)',
                         (title,host,category,seats,starts,details))
        return dict(db.execute('SELECT * FROM sessions WHERE id=?',(cur.lastrowid,)).fetchone())

def book(session_id):
    with LOCK, connect() as db:
        row = db.execute('SELECT * FROM sessions WHERE id=?',(session_id,)).fetchone()
        if row is None: raise KeyError('Session not found')
        if row['booked'] >= row['seats']: raise ValueError('This session is full')
        db.execute('UPDATE sessions SET booked=booked+1 WHERE id=?',(session_id,))
        return dict(db.execute('SELECT * FROM sessions WHERE id=?',(session_id,)).fetchone())

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT/'static'),**kwargs)
    def send_json(self, status, payload):
        raw=json.dumps(payload).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def read_json(self): return json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
    def do_GET(self):
        if self.path == '/api/sessions': self.send_json(200,{'sessions':list_sessions()})
        else: super().do_GET()
    def do_POST(self):
        try:
            data=self.read_json()
            if self.path == '/api/sessions': result=add_session(data)
            elif self.path.startswith('/api/sessions/') and self.path.endswith('/book'):
                result=book(int(self.path.split('/')[-2]))
            else: return self.send_json(404,{'error':'Route not found'})
            self.send_json(201,result)
        except (ValueError,KeyError,json.JSONDecodeError) as exc:
            self.send_json(400 if isinstance(exc,ValueError) else 404,{'error':str(exc)})
        except Exception:
            self.send_json(500,{'error':'Unexpected server error'})

def seed_demo():
    if list_sessions(): return
    for item in [
      dict(title='Build a Personal Portfolio',host='Aarav Mehta',category='Web design',seats=8,starts='2027-01-04 16:00',details='Create a clean one-page portfolio with HTML and CSS.'),
      dict(title='Excel for Everyday Work',host='Meera Joshi',category='Productivity',seats=10,starts='2027-01-05 11:00',details='Formulas, sorting and useful charts for beginners.'),
      dict(title='Python Problem-Solving Circle',host='Rohan Shah',category='Programming',seats=6,starts='2027-01-06 15:30',details='Practice loops, lists and small coding challenges.')]: add_session(item)

if __name__ == '__main__':
    connect().close(); seed_demo()
    print('SkillShare Ledger running at http://127.0.0.1:8000')
    ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
