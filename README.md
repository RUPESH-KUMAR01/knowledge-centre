# Knowledge centre

**One page on your laptop that starts any of your projects, and keeps the docs you make about them.**

[![Demo: starting a project, reading its logs, closing it, and browsing docs](media/demo.gif)](media/demo.mp4)

[Watch it full size (51 seconds)](media/demo.mp4)

## What it solves

If you build a lot of small tools and side projects, you probably know these:

| The problem | What this does |
|---|---|
| "How do I start this one again?" | Every project is a block with a **Start** button. |
| It needs a database, an API and a page, in three terminals | Start brings them all up, in order, and opens the page. |
| Forgotten servers eating ports and memory | Close the tab and everything it started shuts down. |
| "Why isn't it working?" | **Logs** shows every server's output, live, in one place. |
| HTML files and notes scattered everywhere | **Docs** files them by project, and one search covers it all. |

## Quick start

You need Linux and Python 3. There is nothing else to install.

```bash
git clone https://github.com/RUPESH-KUMAR01/knowledge-centre
cd knowledge-centre
python3 hub.py
```

It opens http://127.0.0.1:7777. Try **base64 encoder**, then add your own.

## Add your own

Each folder in `tools/` is one block, named after the folder. Refresh the page to see it.

**A single page:** put an `index.html` in the folder. That's all.

**A project with servers:** put a `run.sh` in the folder:

```bash
# Page, Python API

cd ~/code/my-project

run api python3 -m uvicorn app:app --port 8000 &
run page npx vite --host 127.0.0.1 --port $PORT --strictPort
```

- The first line is the description on the block.
- `run <label> <command>` labels that server in the logs.
- Put `&` after everything except the page.
- The page must listen on `127.0.0.1:$PORT`.

To pull the latest code and install packages on every start, add this after `cd`:

```bash
run update ~/path/to/knowledge-centre/update.sh
```

It only fast-forwards, so it never overwrites work you haven't committed. It does mean Start runs whatever was last pushed, so use it only on repos you trust.

**A document:** save it as `files/<project>/<name>.html`.

Git ignores the tools and documents you add, so they stay private.

## Use it with Claude Code

Two skills add things for you:

| Type this | And it |
|---|---|
| `/make-tool JSON formatter` | builds a tool and adds its block |
| `/make-tool ~/code/my-project` | works out how to start a project, tests it, and adds its block |
| `start my-project` | opens it |
| `/make-html my-project endpoints as a diagram` | reads the code, writes the document, and files it |

```bash
ln -s "$PWD/skills/make-tool" "$PWD/skills/make-html" ~/.claude/skills/
```

## Start it when you log in

```bash
cp knowledge-centre.service ~/.config/systemd/user/
# edit the paths in it, then:
systemctl --user enable --now knowledge-centre
```

## How it works

Each open tool keeps a connection to the hub. When the tab closes, the connection drops, and the hub stops everything that tool started. A three-second wait means a reload doesn't restart it.

That is why any project works unchanged: nothing is added to its code. The hub is only reachable from your own computer.

Run the tests with `python3 test_hub.py`.
