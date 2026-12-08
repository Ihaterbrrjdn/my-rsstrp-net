#!/usr/bin/env python3
"""
RSSTRP GitHub Client v3 - Bug fixes for Windows/PowerShell.
Usage:
  python rsstrp.py welcome.tar.go
  python rsstrp.py example.tar.go/about
  python rsstrp.py node add mynet USERNAME REPO
  python rsstrp.py node use mynet
  python rsstrp.py node list
  python rsstrp.py bookmark add example.tar.go
  python rsstrp.py bookmark list
  python rsstrp.py history
"""

import os
import sys
import json
import re
import urllib.request

CONFIG_DIR = os.path.expanduser("~/.rsstrp")
CONFIG_FILE = os.path.join(CONFIG_DIR, "github_config.json")
RAW_URL = "https://raw.githubusercontent.com/{user}/{repo}/{branch}/sites/{site}/{page}.md"

# ── Config ─────────────────────────────────────────────────────────

def ensure_dirs():
    os.makedirs(CONFIG_DIR, exist_ok=True)

def load_config():
    ensure_dirs()
    if not os.path.exists(CONFIG_FILE):
        default = {"default_node": None, "nodes": {}, "bookmarks": [], "history": []}
        save_config(default)
        return default
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

# ── Fetching ────────────────────────────────────────────────────────

def parse_rsstrp(url):
    """Parse rsstrp://site.tar.go/page into (site_folder, page).
    The site folder on GitHub INCLUDES .tar.go, e.g. welcome.tar.go"""
    url = url.strip()
    if url.startswith("rsstrp://"):
        url = url[9:]

    # Split by / to get site and page
    parts = url.split("/", 1)
    site_part = parts[0]
    page = parts[1] if len(parts) > 1 else "index"

    # The site folder name on GitHub keeps the .tar.go suffix
    # e.g. "welcome.tar.go" -> folder "welcome.tar.go"
    if not site_part.endswith(".tar.go"):
        site_part += ".tar.go"

    return site_part, page

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "RSSTRP-Client/3.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8"), resp.status
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, 404
        return f"HTTP Error {e.code}: {e.reason}", e.code
    except Exception as e:
        return f"Error: {e}", 0

# ── Rendering ───────────────────────────────────────────────────────

def render_markdown(md_text):
    lines = md_text.split("\n")
    output = []
    in_code = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_code:
                in_code = False
                output.append("")
            else:
                in_code = True
                output.append(f"    {'─' * 40} code ──")
            continue
        if in_code:
            output.append(f"    {line}")
            continue
        if stripped.startswith("# "):
            output.append(f"\n{'═' * 50}")
            output.append(f"  {stripped[2:].upper()}")
            output.append(f"{'═' * 50}")
        elif stripped.startswith("## "):
            output.append(f"\n  ▶ {stripped[3:]}")
        elif stripped.startswith("### "):
            output.append(f"    • {stripped[4:]}")
        elif stripped.startswith("#### "):
            output.append(f"      › {stripped[5:]}")
        elif stripped.startswith("- "):
            output.append(f"      ● {stripped[2:]}")
        elif stripped.startswith("* "):
            output.append(f"      ○ {stripped[2:]}")
        elif re.match(r'^\d+\.\s', stripped):
            num = re.match(r'^(\d+)\.', stripped).group(1)
            text = stripped[len(num)+2:]
            output.append(f"      {num}. {text}")
        elif stripped.startswith("> "):
            output.append(f"  │ {stripped[2:]}")
        elif stripped == "---" or stripped == "***":
            output.append(f"{'─' * 50}")
        elif "[" in stripped and "](" in stripped:
            def replace_link(m):
                text = m.group(1)
                url = m.group(2)
                return f"[{text}] ({url})"
            rendered = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', replace_link, stripped)
            output.append(f"  {rendered}")
        elif stripped:
            line = stripped
            line = re.sub(r'\*\*(.+?)\*\*', r'\1', line)
            line = re.sub(r'`([^`]+)`', r'`\1`', line)
            output.append(f"  {line}")
        else:
            output.append("")
    return "\n".join(output)

# ── Commands ────────────────────────────────────────────────────────

def cmd_node_add(config, args):
    if len(args) < 3:
        print("Usage: python rsstrp.py node add <name> <github-user> <repo> [branch]")
        return
    name, user, repo = args[0], args[1], args[2]
    branch = args[3] if len(args) > 3 else "main"
    config["nodes"][name] = {"user": user, "repo": repo, "branch": branch}
    if not config["default_node"]:
        config["default_node"] = name
    save_config(config)
    print(f"[OK] Node added: {name}")
    print(f"     github.com/{user}/{repo} ({branch})")
    if config.get("default_node") == name:
        print(f"     Set as default node")

def cmd_node_use(config, args):
    # FIX: args is already the remaining args after "node use"
    if len(args) < 1:
        print("Usage: python rsstrp.py node use <name>")
        return
    name = args[0]  # FIX: was args[1], should be args[0]
    if name in config["nodes"]:
        config["default_node"] = name
        save_config(config)
        print(f"[OK] Default node set to: {name}")
    else:
        print(f"[ERROR] Node not found: {name}")

def cmd_node_list(config, args):
    if config["nodes"]:
        print("\nNodes:")
        for name, info in config["nodes"].items():
            marker = " <-- default" if config.get("default_node") == name else ""
            print(f"  > {name}{marker}")
            print(f"    github.com/{info['user']}/{info['repo']} ({info.get('branch','main')})")
        print()
    else:
        print("No nodes configured")

def cmd_bookmark(config, args):
    if len(args) < 1:
        print("Usage: python rsstrp.py bookmark add|remove|list [site]")
        return
    action = args[0]
    if action == "list":
        if config["bookmarks"]:
            print("\nBookmarks:")
            for b in config["bookmarks"]:
                print(f"  > rsstrp://{b}")
            print()
        else:
            print("No bookmarks saved")
    elif action == "add" and len(args) > 1:
        site = args[1].replace("rsstrp://", "").strip("/")
        if site not in config["bookmarks"]:
            config["bookmarks"].append(site)
            save_config(config)
            print(f"[OK] Bookmarked: rsstrp://{site}")
    elif action == "remove" and len(args) > 1:
        site = args[1].replace("rsstrp://", "")
        if site in config["bookmarks"]:
            config["bookmarks"].remove(site)
            save_config(config)
            print(f"[OK] Removed bookmark: {site}")
    else:
        print("Usage: python rsstrp.py bookmark add|remove|list [site]")

def cmd_history(config, args):
    if config["history"]:
        print("\nHistory:")
        for i, h in enumerate(config["history"][:20], 1):
            print(f"  {i}. {h}")
        print()
    else:
        print("No history yet")

def cmd_browse(config, url):
    site, page = parse_rsstrp(url)
    node = config.get("default_node")
    if not node:
        print("[ERROR] No default node configured")
        print("  Run: python rsstrp.py node add <name> <github-user> <repo>")
        print("  Then: python rsstrp.py node use <name>")
        return
    node_info = config["nodes"].get(node)
    if not node_info:
        print(f"[ERROR] Node '{node}' not found")
        return
    user = node_info["user"]
    repo = node_info["repo"]
    branch = node_info.get("branch", "main")
    raw_url = RAW_URL.format(user=user, repo=repo, branch=branch, site=site, page=page)
    print(f"Fetching rsstrp://{site}/{page} ...")
    content, status = fetch(raw_url)
    if status == 200 and content:
        entry = f"rsstrp://{site}/{page}"
        if entry not in config["history"]:
            config["history"].insert(0, entry)
            config["history"] = config["history"][:50]
            save_config(config)
        print(f"\n[OK] rsstrp://{site}/{page}")
        print(f"     via github.com/{user}/{repo} ({branch})\n")
        print(render_markdown(content))
        print()
    elif status == 404:
        print(f"[ERROR] 404: Page not found")
        print(f"        {raw_url}")
        print(f"\nThe site or page does not exist in this node.")
        print(f"Make sure you uploaded the sites/ folder to your GitHub repo.")
    else:
        print(f"[ERROR] Failed to load")
        if content:
            print(content)

def show_help():
    print(r"""
RSSTRP GitHub Client v3

Usage:
  python rsstrp.py welcome.tar.go              Visit a site
  python rsstrp.py example.tar.go/about      Visit a specific page
  python rsstrp.py node add mynet user repo    Add a GitHub node
  python rsstrp.py node use mynet              Set default node
  python rsstrp.py node list                   Show all nodes
  python rsstrp.py bookmark add example.tar.go Bookmark a site
  python rsstrp.py bookmark list               Show bookmarks
  python rsstrp.py history                     Show browsing history
""")

# ── Main ────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]
    config = load_config()

    if len(args) == 0:
        show_help()
        return

    # Detect subcommands
    if args[0] == "node" and len(args) >= 2:
        sub = args[1]
        remainder = args[2:]
        if sub == "add":
            cmd_node_add(config, remainder)
        elif sub == "use":
            cmd_node_use(config, remainder)
        elif sub == "list":
            cmd_node_list(config, remainder)
        else:
            print(f"Unknown node command: {sub}")
    elif args[0] == "bookmark":
        cmd_bookmark(config, args[1:])
    elif args[0] == "history":
        cmd_history(config, args[1:])
    elif args[0] in ("-h", "--help", "help"):
        show_help()
    else:
        # Treat as a URL to browse
        url = args[0]
        cmd_browse(config, url)

if __name__ == "__main__":
    main()
