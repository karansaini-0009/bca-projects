"""PantryPilot: a small local inventory tracker built with Python and SQLite."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import json, sqlite3, threading
ROOT=Path(__file__).parent
DB=ROOT/'pantry.sqlite3'
LOCK=threading.Lock()
def connect():
    db=sqlite3.connect(DB,timeout=10); db.row_factory=sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL COLLATE NOCASE UNIQUE,category TEXT NOT NULL,quantity INTEGER NOT NULL CHECK(quantity>=0),minimum INTEGER NOT NULL CHECK(minimum>=0),unit TEXT NOT NULL DEFAULT 'pcs')""")
    return db
def list_items(search=''):
    with connect() as db: return [dict(r) for r in db.execute('SELECT * FROM items WHERE name LIKE ? OR category LIKE ? ORDER BY name',(f'%{search}%',f'%{search}%'))]
def add_item(name,category,quantity,minimum,unit='pcs'):
    name,category,unit=name.strip(),category.strip(),unit.strip()
    if not name or not category or not unit: raise ValueError('Name, category and unit are required.')
    if not isinstance(quantity,int) or isinstance(quantity,bool) or quantity<0: raise ValueError('Quantity must be a non-negative whole number.')
    if not isinstance(minimum,int) or isinstance(minimum,bool) or minimum<0: raise ValueError('Minimum stock must be a non-negative whole number.')
    with LOCK,connect() as db:
        cur=db.execute('INSERT INTO items(name,category,quantity,minimum,unit) VALUES(?,?,?,?,?)',(name,category,quantity,minimum,unit))
        return dict(db.execute('SELECT * FROM items WHERE id=?',(cur.lastrowid,)).fetchone())
def adjust_stock(item_id,delta):
    if not isinstance(delta,int) or isinstance(delta,bool) or delta==0: raise ValueError('Adjustment must be a non-zero whole number.')
    with LOCK,connect() as db:
        row=db.execute('SELECT * FROM items WHERE id=?',(item_id,)).fetchone()
        if row is None: raise LookupError('Item not found.')
        new_qty=row['quantity']+delta
        if new_qty<0: raise ValueError('Stock cannot become negative.')
        db.execute('UPDATE items SET quantity=? WHERE id=?',(new_qty,item_id))
        return dict(db.execute('SELECT * FROM items WHERE id=?',(item_id,)).fetchone())
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT/'static'),**kwargs)
    def send_json(self,status,payload):
        raw=json.dumps(payload).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def body(self):
        size=int(self.headers.get('Content-Length','0'))
        if size>10000: raise ValueError('Request is too large.')
        return json.loads(self.rfile.read(size) or b'{}')
    def do_GET(self):
        if self.path.startswith('/api/items'):
            from urllib.parse import urlparse,parse_qs
            q=parse_qs(urlparse(self.path).query).get('q',[''])[0]; items=list_items(q)
            self.send_json(200,{'items':items,'total':len(items),'low_stock':sum(x['quantity']<=x['minimum'] for x in items)})
        else: super().do_GET()
    def do_POST(self):
        try:
            data=self.body()
            if self.path=='/api/items': result=add_item(data.get('name',''),data.get('category',''),data.get('quantity'),data.get('minimum'),data.get('unit','pcs'))
            elif self.path.startswith('/api/items/') and self.path.endswith('/adjust'): result=adjust_stock(int(self.path.split('/')[-2]),data.get('delta'))
            else: return self.send_json(404,{'error':'Route not found.'})
            self.send_json(201,result)
        except (ValueError,LookupError,json.JSONDecodeError) as exc: self.send_json(400,{'error':str(exc)})
        except sqlite3.IntegrityError: self.send_json(409,{'error':'An item with that name already exists.'})
def main():
    connect().close(); print('PantryPilot running at http://127.0.0.1:8000')
    ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
if __name__=='__main__': main()
