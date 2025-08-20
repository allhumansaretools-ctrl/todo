from http.server import HTTPServer, BaseHTTPRequestHandler
import json, os, urllib.parse, posixpath, mimetypes

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(ROOT, "todos.json")

def load_todos():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_todos(todos):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(todos, f, indent=2)

def next_id(items):
    return (max([t.get("id", 0) for t in items]) + 1) if items else 1

class Handler(BaseHTTPRequestHandler):
    def _send(self, code=200, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.end_headers()

    def _serve_static(self, path):
        path = posixpath.normpath(urllib.parse.unquote(path)).lstrip("/")
        if path == "":
            path = "index.html"
        fs_path = os.path.join(ROOT, path.replace("/", os.sep))
        if not os.path.isfile(fs_path):
            return False
        ctype = mimetypes.guess_type(fs_path)[0] or "application/octet-stream"
        with open(fs_path, "rb") as f:
            data = f.read()
        self._send(200, ctype)
        self.wfile.write(data)
        return True

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/todos":
            todos = load_todos()
            self._send(200, "application/json")
            self.wfile.write(json.dumps(todos).encode("utf-8"))
            return
        if self._serve_static(parsed.path):
            return
        self._send(404, "text/plain")
        self.wfile.write(b"Not found")

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        body = self.rfile.read(length) if length > 0 else b""
        if not body:
            return {}
        try:
            return json.loads(body.decode("utf-8"))
        except Exception:
            return {}

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/todos":
            data = self.read_json()
            title = (data.get("title") or "").strip()
            if not title:
                self._send(400, "application/json")
                self.wfile.write(json.dumps({"error": "Title is required"}).encode("utf-8"))
                return
            todos = load_todos()
            todo = {
                "id": next_id(todos),
                "title": title,
                "completed": bool(data.get("completed", False)),
                "priority": (data.get("priority") or "medium").lower(),
                "due_time": (data.get("due_time") or "").strip()
            }
            todos.append(todo)
            save_todos(todos)
            self._send(201, "application/json")
            self.wfile.write(json.dumps(todo).encode("utf-8"))
            return
        self._send(404, "text/plain")
        self.wfile.write(b"Not found")

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/api/todos/"):
            try:
                tid = int(parsed.path.rsplit("/", 1)[-1])
            except ValueError:
                self._send(400, "application/json")
                self.wfile.write(json.dumps({"error": "Bad id"}).encode("utf-8"))
                return
            todos = load_todos()
            new = [t for t in todos if t.get("id") != tid]
            if len(new) == len(todos):
                self._send(404, "application/json")
                self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))
                return
            save_todos(new)
            self._send(200, "application/json")
            self.wfile.write(json.dumps({"status": "deleted", "id": tid}).encode("utf-8"))
            return
        self._send(404, "text/plain")
        self.wfile.write(b"Not found")

def run():
    host, port = "127.0.0.1", 8000
    print("Serving on http://%s:%d" % (host, port))
    HTTPServer((host, port), Handler).serve_forever()

if __name__ == "__main__":
    run()
