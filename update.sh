#!/usr/bin/env bash
# Usage: update.sh [folder...]   Run inside a project: pulls it, then installs packages in each folder (default: here).
# Never fails: whatever goes wrong, the copy already on this laptop can still start.
export GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -o BatchMode=yes"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "git pull"
  # Fast-forward only, so local work is never merged, stashed or overwritten.
  timeout 60 git pull --ff-only --no-rebase --no-autostash </dev/null || echo "WARNING: git pull failed; using the copy on this laptop"
fi

install() {
  cd "$1" || return
  if [ -f pnpm-lock.yaml ]; then pnpm install --frozen-lockfile || return
  elif [ -f yarn.lock ]; then yarn install --frozen-lockfile || return
  # --no-save: rewriting package-lock.json would block the next pull
  elif [ -f package.json ]; then npm install --no-save --no-audit --no-fund || return
  fi
  if [ -f requirements.txt ] || [ -f pyproject.toml ]; then
    [ -d .venv ] || python3 -m venv .venv || return
    if [ -f requirements.txt ]; then .venv/bin/python -m pip install -q -r requirements.txt || return
    else .venv/bin/python -m pip install -q -e . || return
    fi
  fi
  if [ -f pom.xml ]; then mvn -q -DskipTests package || return; fi
}

[ $# -gt 0 ] || set -- .
for folder in "$@"; do
  echo "installing packages in $folder"
  (install "$folder") </dev/null || echo "WARNING: install failed in $folder; trying with what is already there"
done
exit 0
