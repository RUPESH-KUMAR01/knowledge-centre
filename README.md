# Knowledge centre

A local page, http://127.0.0.1:7777, that lists your tools, projects and documents. Start opens one in a new tab and runs its servers; closing the tab stops them.

- Run it: `python3 hub.py` (no packages needed)
- Run it at every login: copy `knowledge-centre.service` to `~/.config/systemd/user/`, fix its paths, then `systemctl --user enable --now knowledge-centre`
- Add a tool: a folder in `tools/` holding `index.html` or `run.sh`, or use the `/make-tool` skill in Claude Code: `ln -s "$PWD/skills/make-tool" ~/.claude/skills/`
- Add a document: `files/<project>/<name>.html`, or use the `/make-html` skill, installed the same way. Documents are not committed.
- Test: `python3 test_hub.py`

`tools/*/run.sh` expects the projects in `~/Desktop/projects`.
