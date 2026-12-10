"""Knowledge centre. Run: python3 hub.py

A tool is a folder in tools/ (the folder name is the tool's name) holding either
  index.html  a plain page, or
  run.sh      the commands that start its servers, ending with the page on 127.0.0.1:$PORT.
              "run <label> <command>" runs a command and labels its lines in the logs.
              A first line "# ..." describes the tool on its block.
"""
import base64, collections, hashlib, html, json, os, re, select, shlex, signal, socket, subprocess, sys, threading, time, webbrowser, zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / "tools"
LOGS = ROOT / "logs"
FILES = ROOT / "files"  # documents: files/<project>/<name>.html
PORT = 7777
GRACE = 3  # seconds a server outlives its last tab, so a page reload doesn't restart it
START_TIMEOUT = 600  # a start may include installing packages
STOP_TIMEOUT = 15  # a database container needs several seconds to shut down cleanly

# sed ignores SIGTERM so that a server still shutting down can keep writing its log.
RUN_SH = r"""
run() { local label=$1; shift; "$@" 2>&1 | (trap '' TERM; exec sed -u "s/^/[$label] /"); }
set -e
source ./run.sh
"""

running = {}
locks = collections.defaultdict(threading.Lock)  # one per tool name


class Tool:
    def __init__(self, name):
        first = port_for(name)
        self.port = next(p for p in range(first, first + 100) if port_free(p))
        self.name, self.tabs, self.ready = name, 0, False
        folder = TOOLS / name
        if (folder / "run.sh").exists():
            cmd = ["bash", "-c", RUN_SH]
        else:
            cmd = [sys.executable, "-I", "-m", "http.server", str(self.port), "--bind", "127.0.0.1"]
        LOGS.mkdir(exist_ok=True)
        # shortcut: a log grows until the tool's next start; rotate if one ever gets huge.
        with open(LOGS / f"{name}.log", "wb") as log:
            self.proc = subprocess.Popen(cmd, cwd=folder, env={**os.environ, "PORT": str(self.port)},
                                         stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                         start_new_session=True)

    def wait_ready(self, tab):
        deadline = time.monotonic() + START_TIMEOUT
        while time.monotonic() < deadline and self.proc.poll() is None:
            try:
                socket.create_connection(("127.0.0.1", self.port), 1).close()
                self.ready = True
                return True
            except OSError:
                if select.select([tab], [], [], 0.05)[0]:
                    break  # the tab was closed while starting
        return False

    def stop(self):
        if running.get(self.name) is self:
            del running[self.name]
        # The whole process group, so every server run.sh started stops too.
        try:
            for sig in (signal.SIGTERM, signal.SIGKILL):
                os.killpg(self.proc.pid, sig)
                deadline = time.monotonic() + STOP_TIMEOUT
                while time.monotonic() < deadline:
                    self.proc.poll()
                    os.killpg(self.proc.pid, 0)
                    time.sleep(0.05)
        except ProcessLookupError:
            pass  # all gone


def port_for(name):
    # Same port every time: browsers key a tool's saved data (localStorage) by port.
    return 20000 + zlib.crc32(name.encode()) % 10000


def port_free(port):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def tool_names():
    return sorted((d.name for d in TOOLS.iterdir()
                   if (d / "index.html").exists() or (d / "run.sh").exists()), key=str.lower)


def describe(name):
    """The block's one-line description and the commands that start the tool by hand."""
    folder = TOOLS / name
    script = folder / "run.sh"
    if not script.exists():
        return "Page", f"cd {shlex.quote(str(folder))}\npython3 -m http.server {port_for(name)} --bind 127.0.0.1"
    text = script.read_text()
    about = re.match(r"# (.*)\n+", text)
    body = text[about.end():] if about else text
    commands = re.sub(r"(^|\|\| )run \S+ ", r"\1", body, flags=re.M)
    return about[1] if about else "", f"PORT={port_for(name)}\n{commands.strip()}"


def block(i, name):
    about, commands = describe(name)
    n, url = html.escape(name), quote(name, safe="")
    return f"""<li data-name="{n}"><div><div class="top"><h2>{n}</h2><span class="state" role="status"></span></div>
<p>{html.escape(about)}</p></div>
<div class="foot"><button type="button" popovertarget="c{i}" aria-label="Commands for {n}">Commands</button>
<a class="btn" href="/logs/{url}" target="_blank" aria-label="Logs for {n}">Logs</a>
<a class="btn start" href="/t/{url}" target="_blank" aria-label="Start {n}"><svg aria-hidden="true" width="10" height="12" viewBox="0 0 10 12"><path d="M0 0l10 6-10 6z" fill="currentColor"/></svg><span>Start</span></a></div>
<div id="c{i}" popover class="commands"><h2>Start {n} by hand</h2><pre tabindex="0">{html.escape(commands)}</pre>
<div class="foot"><button type="button" popovertarget="c{i}">Close</button><button type="button" class="copy">Copy</button></div></div></li>"""


def docs():
    """{folder: [[document, time changed], ...]}, newest first, with "other" as the last folder."""
    folders = sorted((d for d in FILES.iterdir() if d.is_dir()), key=lambda d: (d.name == "other", d.name.lower()))
    return {d.name: sorted(([f.stem, f.stat().st_mtime] for f in d.glob("*.html")), key=lambda doc: -doc[1])
            for d in folders}


def read_log(name):
    try:
        with open(LOGS / f"{name}.log", "rb") as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - 200_000))
            return f.read().decode(errors="replace")
    except FileNotFoundError:
        return ""


def acquire(name):
    with locks[name]:
        tool = running.get(name)
        if tool and tool.proc.poll() is not None:
            tool.stop()  # it crashed: clear up whatever else it started
            tool = None
        if not tool:
            tool = running[name] = Tool(name)
        tool.tabs += 1
        return tool


def release(tool):
    with locks[tool.name]:
        tool.tabs -= 1
    time.sleep(GRACE)
    with locks[tool.name]:
        if tool.tabs == 0:
            tool.stop()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        host = f"127.0.0.1:{PORT}"
        path = unquote(self.path.partition("?")[0])
        _, _, name = path[1:].partition("/")
        if self.headers["Host"] != host:  # localhost, or another site's DNS pointed at us
            self.reply(302, headers={"Location": f"http://{host}/"})
        elif path == "/":
            items = "".join(block(i, n) for i, n in enumerate(tool_names()))
            self.reply(200, (ROOT / "home.html").read_text().replace("<!--TOOLS-->", items)
                       .replace("/*DOCS*/", json.dumps(docs()).replace("<", "\\u003c")))
        elif path.startswith("/docs/") and name in {f"{d}/{doc[0]}.html" for d, found in docs().items() for doc in found}:
            # Sandboxed, so a script in a document cannot read logs or start tools.
            self.reply(200, (FILES / name).read_text(errors="replace"), headers={"Content-Security-Policy":
                       "sandbox allow-scripts allow-forms allow-modals allow-downloads allow-popups allow-popups-to-escape-sandbox"})
        elif path == "/status":
            self.reply(200, json.dumps({t.name: "running" if t.ready else "starting"
                                        for t in list(running.values()) if t.proc.poll() is None}), "application/json")
        elif path.startswith("/logs/") and name in tool_names():
            self.reply(200, (ROOT / "logs.html").read_text())
        elif path.startswith("/log/") and name in tool_names():
            self.reply(200, read_log(name), "text/plain")
        elif path.startswith("/t/") and name in tool_names():
            self.reply(200, (ROOT / "tool.html").read_text())
        elif path.startswith("/live/") and name in tool_names():
            if self.headers["Origin"] != f"http://{host}" or not self.headers["Sec-WebSocket-Key"]:
                self.reply(403, "Forbidden")
            else:
                self.live(name)
        else:
            self.reply(404, "Not found")

    def reply(self, status, body="", kind="text/html", headers={}):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for header, value in headers.items():
            self.send_header(header, value)
        self.end_headers()
        self.wfile.write(data)

    def live(self, name):
        """A WebSocket held open by the tool's tab: the tool runs for as long as it is connected."""
        self.close_connection = True
        key = self.headers["Sec-WebSocket-Key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", base64.b64encode(hashlib.sha1(key.encode()).digest()).decode())
        self.end_headers()
        tool = acquire(name)
        try:
            msg = str(tool.port if tool.wait_ready(self.connection) else "failed").encode()
            self.wfile.write(bytes([0x81, len(msg)]) + msg)
            self.connection.recv(1)  # the page never sends, so this returns only when the tab goes away
        except OSError:
            pass
        finally:
            release(tool)

    def log_message(self, *args):
        pass


def main():
    url = f"http://127.0.0.1:{PORT}/"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        print(f"Port {PORT} is in use; assuming the knowledge centre is already running.")
        webbrowser.open(url)
        return
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, lambda *_: sys.exit())
    print(f"Knowledge centre: {url}  (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for tool in list(running.values()):
            tool.stop()


if __name__ == "__main__":
    main()
