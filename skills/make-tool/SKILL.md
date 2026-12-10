---
name: make-tool
description: Add a tool or project to the user's knowledge centre (local web hub at http://127.0.0.1:7777), or start one that is already there. Use for /make-tool, "add this to the knowledge centre", "save this as a tool", and for "start <name>" or "open <name>" when the name is a tool or project in the knowledge centre.
argument-hint: "[tool name | project folder]"
---

# make-tool

The hub is `~/Desktop/projects/knowledge-centre`. Every folder in `tools/` is one block in its UI, and the folder name is the name shown. New folders appear on the next page refresh, so nothing needs restarting.

Request: $ARGUMENTS

## Starting a tool ("start X", "open X")

1. `ls ~/Desktop/projects/knowledge-centre/tools` and pick the matching name. If nothing matches, or several do, say so and list the names.
2. `systemctl --user start knowledge-centre` (does nothing if it is already up).
3. `xdg-open "http://127.0.0.1:7777/t/<name, URL-encoded>"`

That is all. Opening the tab is what starts the servers, and closing it stops them. Never start a tool's servers yourself.

## Adding a tool

Work out what is being added:

- **A folder path:** that existing project.
- **A name:** a new tool. Follow the user's lavish-first rule before building it.
- **Nothing:** what was just built in this conversation, otherwise the current project folder. If neither is clear, ask.

Name it in plain lower-case words with spaces, like `base64 encoder`. If that name already exists, ask before replacing it.

### A single page with no backend

Save it as `tools/<name>/index.html`, self-contained. For UI work apply the baseline-ui and fixing-accessibility skills, and match the look of `tools/base64 encoder/index.html`.

### Anything with a server, or an existing project

Leave the project where it is. Read its README and config to find every process it needs, then write `tools/<name>/run.sh`:

```bash
# Page, Python API

cd ~/Desktop/projects/example
run update ~/Desktop/projects/knowledge-centre/update.sh . frontend
API_PORT=$((PORT - 10000))

# 1. API
run api .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port $API_PORT &
while ! (: < /dev/tcp/127.0.0.1/$API_PORT) 2>/dev/null && kill -0 $!; do sleep 1; done
kill -0 $!  # stop here if the API did not start

# 2. Page
cd frontend
export VITE_API_URL=http://127.0.0.1:$API_PORT
run page npx vite --host 127.0.0.1 --port $PORT --strictPort
```

- The first line, `# ...`, is the description on the block.
- `run update .../update.sh [folders]` comes right after `cd`, in every run.sh that points at a project. It does the git pull and package install on each start. List every folder that has its own packages (default: the current one). For Python it installs into `.venv`, so run Python from there.
- `run <label> <command>` labels a process in the Logs page. Give each backend its own label.
- Start order is database, backends, then the page. Background everything but the page with `&`.
- The page must listen on exactly `127.0.0.1:$PORT`. Give backends `$((PORT - 10000))` and nearby ports, not their defaults, so they cannot clash with a copy already running.
- Nothing may daemonise or detach: everything must die with the script. Run containers in the foreground (`docker compose up <service> &`, never `-d`), and skip any that are already running so closing the tab does not stop the user's own copy.
- The page is shown in an iframe. If it sends `X-Frame-Options` or a `frame-ancestors` policy, tell the user.
- Put no secrets in run.sh; it is shown by the Commands button. Load the project's `.env`.

`tools/event management/run.sh` is a full working example.

## Check it, then report

1. Start it as above.
2. Wait until `curl -s http://127.0.0.1:7777/status` shows it as `running`, then check that the page answers and that `logs/<name>.log` in the hub folder shows no real errors.
3. Say it is added, that "start <name>" opens it, and anything it still needs (keys, missing code). If it did not start, show the log lines that say why.
