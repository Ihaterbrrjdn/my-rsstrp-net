# RSSTRP - GitHub Edition

A private, invite-only internet built entirely on Markdown and hosted on GitHub.
No server required.

## What is RSSTRP?

RSSTRP (Remote Secure Send Transfer Receive Protocol) is a markdown-only "internet" for you and your friends. Instead of running a server, you use a GitHub repo as the host.

Sites use the format: `rsstrp://<name>.tar.go/<page>`

## How It Works

```
rsstrp://example.tar.go/about
```

maps to:

```
https://raw.githubusercontent.com/<you>/<repo>/main/sites/example.tar.go/about.md
```

- GitHub stores the Markdown files
- GitHub manages access (collaborators = invited users)
- Publishing is a `git commit` or pull request
- The client fetches raw content and renders it in your terminal

## Project Structure

```
rsstrp-github/
├── rsstrp.py                      # The client (single file!)
├── sites/
│   ├── example.tar.go/
│   │   ├── index.md
│   │   └── about.md
│   ├── welcome.tar.go/
│   │   └── index.md
│   └── template.tar.go/         # Copy this to make new sites
│       ├── index.md
│       ├── about.md
│       ├── blog.md
│       └── links.md
├── README.md
└── LICENSE
```

## Quick Start

### 1. Set Up the Repo

1. Create a new GitHub repo (private or public)
2. Upload this folder to the repo
3. Invite friends as collaborators (they are your invited users)

### 2. Install the Client

```bash
# Just download rsstrp.py
wget https://raw.githubusercontent.com/<you>/<repo>/main/rsstrp.py

# Or clone the whole repo
git clone https://github.com/<you>/<repo>.git
cd repo
```

### 3. Configure the Client

```bash
python3 rsstrp.py node add mynet <github-username> <repo-name>
python3 rsstrp.py node use mynet
```

### 4. Browse

```bash
python3 rsstrp.py welcome.tar.go
python3 rsstrp.py example.tar.go/about
```

## Creating a New Site

1. Copy the template:
   ```bash
   cp -r sites/template.tar.go sites/mysite.tar.go
   ```

2. Edit the `.md` files inside `sites/mysite.tar.go/`

3. Commit and push:
   ```bash
   git add sites/mysite.tar.go
   git commit -m "Add mysite.tar.go"
   git push
   ```

4. Visit: `rsstrp://mysite.tar.go`

## Client Commands

| Command | Description |
|---------|-------------|
| `rsstrp example.tar.go` | Visit a site |
| `rsstrp example.tar.go/about` | Visit a specific page |
| `rsstrp node add name user repo` | Add a GitHub node |
| `rsstrp node use name` | Set default node |
| `rsstrp node list` | Show all nodes |
| `rsstrp bookmark add site.tar.go` | Bookmark a site |
| `rsstrp bookmark list` | Show bookmarks |
| `rsstrp history` | Show browsing history |

## Why GitHub?

| Benefit | How RSSTRP Uses It |
|---------|------------------|
| Free hosting | Raw file serving via `raw.githubusercontent.com` |
| Access control | Repo collaborators = invited users |
| Version history | Every commit is a snapshot of the network |
| Pull requests | Propose changes before publishing |
| No server maintenance | GitHub handles uptime and scaling |

## Markdown Support

- Headers (`#`, `##`, `###`)
- Bold (`**text**`) and italic (`*text*`)
- Links (`[text](url)`) - supports rsstrp:// and https://
- Bullet lists (`- item`)
- Numbered lists (`1. item`)
- Code blocks (```` ``` ````)
- Inline code (`` `code` ``)
- Blockquotes (`> quote`)
- Horizontal rules (`---`)

## No HTML

RSSTRP is Markdown-only. No HTML tags, no CSS, no JavaScript. Just clean, readable text.

## Multiple Nodes

You can belong to multiple RSSTRP networks:

```bash
rsstrp node add friends alice rsstrp-friends
rsstrp node add work    bob   rsstrp-work
rsstrp node add club    carol rsstrp-club

rsstrp -n friends example.tar.go
rsstrp -n work    dashboard.tar.go
```

## License

MIT - Use it, share it, modify it.
