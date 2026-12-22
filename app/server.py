import json, os, re, sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = os.environ.get("DB", "/data/spaarpot.db")
HTML = os.path.join(os.path.dirname(__file__), "index.html")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")

def db():
    c = sqlite3.connect(DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS items(k TEXT, p TEXT, b INTEGER, d TEXT, dag INTEGER);
    CREATE TABLE IF NOT EXISTS pot(id INTEGER PRIMARY KEY, b INTEGER, d TEXT, rev INTEGER);
    """)
    if "kw" not in [r[1] for r in c.execute("PRAGMA table_info(items)")]:
        c.execute("ALTER TABLE items ADD COLUMN kw INTEGER")
    return c

def load(c):
    pot = c.execute("SELECT b,d,rev FROM pot").fetchone()
    items = [dict(zip(("k", "p", "b", "d", "dag", "kw"), r)) for r in c.execute("SELECT * FROM items ORDER BY rowid")]
    return {"pot": {"b": pot[0], "d": pot[1]} if pot else None, "rev": pot[2] if pot else 0, "items": items}

def check(s):
    assert type(s["pot"]["b"]) is int and DATE.fullmatch(s["pot"]["d"])
    for i in s["items"]:
        assert i["k"] in ("inleg", "schat", "betaal") and isinstance(i["p"], str)
        assert type(i["b"]) is int and DATE.fullmatch(i["d"])
        assert i["k"] != "inleg" or type(i["dag"]) is int and 1 <= i["dag"] <= 31

class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            with open(HTML, "rb") as f:
                self.send(200, f.read(), "text/html")
        elif self.path == "/api/state":
            with closing(db()) as c:
                self.send(200, json.dumps(load(c)).encode())
        else:
            self.send(404, b"{}")

    def do_PUT(self):
        if self.path != "/api/state" or self.headers.get("Content-Type") != "application/json":
            return self.send(404, b"{}")
        try:
            n = int(self.headers["Content-Length"])
            assert 0 < n < 1_000_000
            s = json.loads(self.rfile.read(n))
            check(s)
        except Exception:
            return self.send(400, b"{}")
        with closing(db()) as c, c:
            c.execute("BEGIN IMMEDIATE")
            rev = load(c)["rev"]
            if s.get("rev") != rev:
                return self.send(409, b"{}")
            c.execute("DELETE FROM items")
            c.executemany("INSERT INTO items VALUES(?,?,?,?,?,?)",
                          [(i["k"], i["p"], i["b"], i["d"], i.get("dag"), i.get("kw")) for i in s["items"]])
            c.execute("REPLACE INTO pot VALUES(1,?,?,?)", (s["pot"]["b"], s["pot"]["d"], rev + 1))
        self.send(200, json.dumps({"rev": rev + 1}).encode())

ThreadingHTTPServer(("", 8080), H).serve_forever()
