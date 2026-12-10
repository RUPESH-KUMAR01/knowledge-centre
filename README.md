# Knowledge centre

**One home for all the HTML docs you ask AI to make, filed by project and searchable. It starts your projects too.**

[![Demo: browsing docs by project, opening one, searching, and starting a project](media/demo.gif)](media/demo.mp4)

[Watch it full size (42 seconds)](media/demo.mp4)

## What it solves

Ask Claude for a diagram, a plan or a cheat sheet as a web page, and you get a lovely HTML file. Do it every day and you have dozens, spread over folders and downloads, and you can't find the one you want.

| The problem | What this does |
|---|---|
| HTML docs scattered everywhere | **Docs** is a file explorer with a folder for each project. |
| "Where did that diagram go?" | One search covers every doc and tool. |
| Filing each one by hand | `/make-html` writes the doc and puts it in the right folder. |
| "How do I start this project again?" | Every project has a **Start** button that brings up all its servers. |
| Forgotten servers left running | Close the tab, and everything it started shuts down. |

## Quick start

You need Linux and Python 3. There is nothing else to install.

```bash
git clone https://github.com/RUPESH-KUMAR01/knowledge-centre
cd knowledge-centre
python3 hub.py
```

It opens http://127.0.0.1:7777. Your docs are under **Docs**, and everything you can start is under **Tools**.

## Add a document

Save any HTML file as `files/<project>/<name>.html`, and it appears in the Docs tab. Or let [Claude Code](#use-it-with-claude-code) write and file it:

```
/make-html my-project endpoints as a diagram
/make-html git cheat sheet
```

The first goes in `my-project`. The second isn't about a project, so it goes in `other`.

Documents open in a sandbox, so a script inside one can't read your other docs or start anything.

## Add a tool or project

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

Git ignores the tools and documents you add, so they stay private.

## Use it with Claude Code

Two skills add things for you:

| Type this | And it |
|---|---|
| `/make-html my-project endpoints as a diagram` | reads the code, writes the document, and files it |
| `/make-tool JSON formatter` | builds a tool and adds its block |
| `/make-tool ~/code/my-project` | works out how to start a project, tests it, and adds its block |
| `start my-project` | opens it |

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
