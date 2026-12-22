import json, os, re, sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = os.environ.get("DB", "/data/spaarpot.db")
HTML = os.path.join(os.path.dirname(__file__), "index.html")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")

def db():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY, json TEXT, rev INTEGER)")
    return c

def load(c):
    row = c.execute("SELECT json,rev FROM state").fetchone()
    if row:
        return {**json.loads(row[0]), "rev": row[1]}
    # oude invoer: de browser zet die om, de oude tabellen blijven bewaard
    try:
        pot = c.execute("SELECT b,d FROM pot").fetchone()
        cur = c.execute("SELECT * FROM items ORDER BY rowid")
        items = [dict(zip([x[0] for x in cur.description], r)) for r in cur]
    except sqlite3.OperationalError:
        return {"pot": None, "posts": [], "rev": 0}
    return {"pot": {"b": pot[0], "d": pot[1]} if pot else None, "items": items, "rev": 0}

def check(s):
    assert isinstance(s["posts"], list)
    for p in s["posts"]:
        assert isinstance(p["n"], str) and isinstance(p["plan"], list)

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
            c.execute("REPLACE INTO state VALUES(1,?,?)",
                      (json.dumps({"pot": s["pot"], "posts": s["posts"]}), rev + 1))
        self.send(200, json.dumps({"rev": rev + 1}).encode())

ThreadingHTTPServer(("", 8080), H).serve_forever()
