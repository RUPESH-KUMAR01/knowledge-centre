"""Run: python3 test_hub.py"""
import http.client, socket, subprocess, tempfile, threading, time
from pathlib import Path

import hub

tmp = tempfile.TemporaryDirectory()
hub.TOOLS, hub.LOGS, hub.FILES, hub.GRACE = Path(tmp.name), Path(tmp.name) / "logs", Path(tmp.name) / "files", 0.5
for doc in ("other/a", "zed/b <x>"):
    (hub.FILES / doc).parent.mkdir(parents=True)
    (hub.FILES / f"{doc}.html").write_text(doc)
(hub.TOOLS / "secret.html").write_text("secret")
for name, file, text in [("my page", "index.html", "hello"),
                         ("my server", "run.sh", "# Page, API\n\nrun api bash -c 'trap \"sleep 1; touch cleaned; exit\" TERM; echo hi; sleep 99 & wait' &\n"
                          'run page python3 -m http.server "$PORT" --bind 127.0.0.1'),
                         ("broken", "run.sh", "exit 1"),
                         ("slow", "run.sh", "sleep 99")]:
    (hub.TOOLS / name).mkdir()
    (hub.TOOLS / name / file).write_text(text)
server = hub.ThreadingHTTPServer(("127.0.0.1", 0), hub.Handler)
hub.PORT = server.server_port
threading.Thread(target=server.serve_forever, daemon=True).start()


def get(path, **headers):
    c = http.client.HTTPConnection("127.0.0.1", hub.PORT)
    c.request("GET", path, headers=headers)
    r = c.getresponse()
    return r.status, r.read().decode()


def open_tab(name):
    s = socket.create_connection(("127.0.0.1", hub.PORT), 10)
    s.sendall(f"GET /live/{hub.quote(name)} HTTP/1.1\r\nHost: 127.0.0.1:{hub.PORT}\r\n"
              f"Origin: http://127.0.0.1:{hub.PORT}\r\nSec-WebSocket-Key: x\r\n\r\n".encode())
    data = b""
    while b"\r\n\r\n" not in data or not data.split(b"\r\n\r\n", 1)[1]:
        data += s.recv(4096)
    return s, data.split(b"\r\n\r\n", 1)[1][2:].decode()


def stopped(port):
    for _ in range(50):
        if hub.port_free(port):
            return True
        time.sleep(0.1)


assert "my%20page" in get("/")[1] and "my server" in get("/")[1]
assert "<p>Page, API</p>" in get("/")[1] and "run page" not in get("/")[1], "shows plain commands"
assert "\npython3 -m http.server" in get("/")[1]
assert get("/t/my%20page")[0] == 200 and get("/logs/my%20page")[0] == 200
assert get("/log/..%2F..")[0] == 404
assert get("/t/..%2F..")[0] == 404
assert get("/", Host="evil.com")[0] == 302
assert get("/live/my%20page", Origin="http://evil.com", **{"Sec-WebSocket-Key": "x"})[0] == 403
assert list(hub.docs()) == ["zed", "other"]
assert "b \\u003cx>" in get("/")[1]
assert get("/docs/zed/b%20%3Cx%3E.html") == (200, "zed/b <x>")
for bad in ("/docs/..%2Fsecret.html", "/docs/other/..%2F..%2Fsecret.html", "/docs/other/nope.html", "/docs/other"):
    assert get(bad)[0] == 404, bad
assert not hub.running, "nothing may start before a tab opens"

for name in ("my page", "my server"):
    a, port = open_tab(name)
    port = int(port)
    pid = hub.running[name].proc.pid
    assert hub.json.loads(get("/status")[1]) == {name: "running"}
    if name == "my server":
        assert "[api] hi\n" in get("/log/my%20server")[1]
    a.close()
    b, port2 = open_tab(name)  # a reload
    time.sleep(1)
    assert int(port2) == port and hub.running[name].proc.pid == pid, "a reload must not restart it"
    c, _ = open_tab(name)
    b.close()
    time.sleep(1)
    assert not hub.port_free(port), "must stay up while another tab is open"
    c.close()
    assert stopped(port), "must stop when the last tab closes"
    d, port3 = open_tab(name)
    assert int(port3) == port, "must come back on the same port"
    d.close()
    assert stopped(port)

for _ in range(50):
    if (hub.TOOLS / "my server" / "cleaned").exists():
        break
    time.sleep(0.1)
else:
    raise AssertionError("a server must get time to shut down cleanly")
assert open_tab("broken")[1] == "failed"

s = socket.create_connection(("127.0.0.1", hub.PORT))
s.sendall(f"GET /live/slow HTTP/1.1\r\nHost: 127.0.0.1:{hub.PORT}\r\nOrigin: http://127.0.0.1:{hub.PORT}\r\nSec-WebSocket-Key: x\r\n\r\n".encode())
time.sleep(0.5)
assert "slow" in hub.running
s.close()
time.sleep(2)
assert "slow" not in hub.running, "closing the tab while starting must stop it"

# update.sh: pulls new code, but never touches local work and never fails
git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C"]
sh = lambda *cmd: subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
up, mine = hub.TOOLS / "up", hub.TOOLS / "mine"
sh("git", "init", "-q", str(up))
def push(text):
    (up / "f").write_text(text)
    sh(*git, str(up), "add", "f")
    sh(*git, str(up), "commit", "-qm", text)
def update():
    return subprocess.run([hub.ROOT / "update.sh"], cwd=mine, check=True, capture_output=True, text=True).stdout
push("one")
sh("git", "clone", "-q", str(up), str(mine))
push("two")
update()
assert (mine / "f").read_text() == "two"
push("three")
(mine / "f").write_text("my unsaved work")
assert "WARNING" in update() and (mine / "f").read_text() == "my unsaved work"
(mine / "package.json").write_text("not json")
assert "install failed" in update()
print("ok")
