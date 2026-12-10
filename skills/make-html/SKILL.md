---
name: make-html
description: Write an HTML document and file it in the user's knowledge centre (local web hub at http://127.0.0.1:7777), under the project it is about. Use for /make-html, or when the user asks for an HTML page, document, explainer or diagram to keep and read.
argument-hint: "[project] <what the document is about>"
---

# make-html

Request: $ARGUMENTS

For something interactive to run rather than read, use make-tool instead.

## 1. Pick the folder

Documents are saved as `~/Desktop/projects/knowledge-centre/files/<project>/<name>.html`.

- `ls` that `files` folder, `~/Desktop/projects/knowledge-centre/tools` and `~/Desktop/projects` to see the projects. Match short names and abbreviations: "ems" is `event management`.
- Use the existing folder in `files`, else the name of the project's block in `tools`, else the project's folder name in plain words.
- No project, or unclear: `other`. Do not ask.
- Name the document in plain lower-case words, leaving out the project: `/make-html ems repo structure` is `event management/repo structure.html`.
- If that file already exists, ask before replacing it.

## 2. Write it

- A document about a project must come from reading that project, not from memory or guesses.
- One self-contained file: inline CSS, scripts and SVG, no CDN links. It is served sandboxed, so no localStorage or cookies.
- Apply the baseline-ui and fixing-accessibility skills. Match the colours in `~/Desktop/projects/knowledge-centre/home.html` (`:root`), which cover light and dark.
- Lead with the answer. Use diagrams and tables where they beat prose.
- Never include passwords, keys or other secrets found in the project.
- Skip the lavish page for documents: the user agreed to this, since the document is itself a page.

## 3. Show it

`systemctl --user start knowledge-centre`, then `xdg-open "http://127.0.0.1:7777/docs/<project>/<name>.html"` with each part URL-encoded. Look at it rendered before saying it is done. Tell the user the folder it went in.

Documents stay on this laptop: `files/` is git-ignored because the repo is public. Never force-add it.
