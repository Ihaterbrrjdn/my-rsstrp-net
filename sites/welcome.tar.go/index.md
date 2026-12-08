# Welcome to the RSSTRP Network

## Your Private Markdown Internet on GitHub

You have access to a **RSSTRP Network** - a private, invite-only internet built entirely on Markdown and hosted on GitHub.

## How It Works

### No Server Needed

Unlike traditional web servers, RSSTRP uses GitHub as the host:

- Markdown files live in a GitHub repo under `sites/<name>.tar.go/`
- The client fetches raw content from `raw.githubusercontent.com`
- Repo collaborators are your invited users
- Publishing is a `git commit` or pull request

### URL Mapping

```
rsstrp://example.tar.go/about
```

becomes:

```
https://raw.githubusercontent.com/<user>/<repo>/main/sites/example.tar.go/about.md
```

## Quick Start

### For Visitors

1. Clone or download the RSSTRP client (`rsstrp.py`)
2. Add the GitHub node:
   ```bash
   python3 rsstrp.py node add mynet <github-user> <repo-name>
   python3 rsstrp.py node use mynet
   ```
3. Start browsing:
   ```bash
   python3 rsstrp.py example.tar.go
   ```

### For Publishers

1. Get access to the GitHub repo
2. Create a folder: `sites/yoursite.tar.go/`
3. Add `index.md` and any other `.md` pages
4. Commit and push
5. Share `rsstrp://yoursite.tar.go` with the network

## Network Rules

- Be respectful to other users
- No illegal content
- Keep it Markdown, no HTML
- Have fun!

## Explore

- [Example Site](rsstrp://example.tar.go)
- [How to Build a Site](rsstrp://template.tar.go)

---

*RSSTRP v1.0 - Remote Secure Send Transfer Receive Protocol*
*GitHub Edition - No server required*
