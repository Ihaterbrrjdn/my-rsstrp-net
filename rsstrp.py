#!/usr/bin/env python3
"""
RSSTRP GitHub Client - Remote Secure Send Transfer Receive Protocol
Maps rsstrp://<site>.tar.go/<page> to raw GitHub content.
No server needed. GitHub is the host.
"""

import os
import sys
import json
import re
import urllib.request
import argparse
from pathlib import Path

CONFIG_DIR = os.path.expanduser("~/.rsstrp")
CONFIG_FILE = os.path.join(CONFIG_DIR, "github_config.json")
CACHE_DIR = os.path.join(CONFIG_DIR, "cache")

RAW_URL = "https://raw.githubusercontent.com/{user}/{repo}/{branch}/sites/{site}/{page}.md"

def ensure_dirs():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)

def load_config():
    ensure_dirs()
    if not os.path.exists(CONFIG_FILE):
        default = {
            "default_node": None,
            "nodes": {},
            "bookmarks": [],
            "history": []
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(default, f, indent=2)
        return default
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

def parse_rsstrp(url):
    """Parse rsstrp://site.tar.go/page or site.tar.go/page"""
    url = url.strip()
    if url.startswith("rsstrp://"):
        url = url[9:]

    # Handle .tar.go suffix
    if ".tar.go" in url:
        parts = url.split("/", 1)
        site = parts[0].replace(".tar.go", "")
        page = parts[1] if len(parts) > 1 else "index"
    else:
        parts = url.split("/", 1)
        site = parts[0]
        page = parts[1] if len(parts) > 1 else "index"

    return site, page

def build_raw_url(user, repo, branch, site, page):
    return RAW_URL.format(user=user, repo=repo, branch=branch, site=site, page=page)

def fetch(url):
    """Fetch content from raw GitHub URL"""
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "RSSTRP-Client/1.0"
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8"), resp.status
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, 404
        return f"HTTP Error {e.code}: {e.reason}", e.code
    except Exception as e:
        return f"Error: {e}", 0

def render_markdown(md_text):
    """Render Markdown as styled terminal text"""
    lines = md_text.split("\n")
    output = []
    in_code = False
    code_lang = ""

    for line in lines:
        stripped = line.strip()

        # Code blocks
        if stripped.startswith("```"):
            if in_code:
                in_code = False
                output.append("")
            else:
                in_code = True
                code_lang = stripped[3:].strip()
                output.append(f"\033[90m{'─' * 40} {code_lang or 'code'} ──\033[0m")
            continue

        if in_code:
            output.append(f"    \033[36m{line}\033[0m")
            continue

        # Headers
        if stripped.startswith("# "):
            output.append(f"\n\033[1;35m{'═' * 50}\033[0m")
            output.append(f"\033[1;35m  {stripped[2:].upper()}\033[0m")
            output.append(f"\033[1;35m{'═' * 50}\033[0m")
        elif stripped.startswith("## "):
            output.append(f"\n\033[1;33m  ▶ {stripped[3:]}\033[0m")
        elif stripped.startswith("### "):
            output.append(f"\033[1;36m    • {stripped[4:]}\033[0m")
        elif stripped.startswith("#### "):
            output.append(f"\033[1;32m      › {stripped[5:]}\033[0m")
        # Lists
        elif stripped.startswith("- "):
            output.append(f"    \033[0;32m  ●\033[0m {stripped[2:]}")
        elif stripped.startswith("* "):
            output.append(f"    \033[0;32m  ○\033[0m {stripped[2:]}")
        elif re.match(r'^\d+\.\s', stripped):
            num = re.match(r'^(\d+)\.', stripped).group(1)
            text = stripped[len(num)+2:]
            output.append(f"    \033[0;33m  {num}.\033[0m {text}")
        # Blockquote
        elif stripped.startswith("> "):
            output.append(f"  \033[90m│\033[0m \033[3m{stripped[2:]}\033[0m")
        # Horizontal rule
        elif stripped == "---" or stripped == "***":
            output.append(f"\033[90m{'─' * 50}\033[0m")
        # Links
        elif "[" in stripped and "](" in stripped:
            def replace_link(m):
                text = m.group(1)
                url = m.group(2)
                if url.startswith("rsstrp://"):
                    return f"\033[1;34m[{text}]\033[0m (\033[4;34m{url}\033[0m)"
                else:
                    return f"\033[1;34m[{text}]\033[0m (\033[4;36m{url}\033[0m)"
            rendered = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', replace_link, stripped)
            output.append(f"  {rendered}")
        # Bold/italic inline
        elif stripped:
            line = stripped
            # Bold **text**
            line = re.sub(r'\*\*(.+?)\*\*', r'\033[1m\1\033[0m', line)
            # Italic *text* (but not inside words)
            line = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'\033[3m\1\033[0m', line)
            # Inline code `code`
            line = re.sub(r'`([^`]+)`', r'\033[36m`\1`\033[0m', line)
            output.append(f"  {line}")
        else:
            output.append("")

    return "\n".join(output)

def browse(url, config):
    site, page = parse_rsstrp(url)
    node = config.get("default_node")

    if not node:
        print("\033[1;31m✗ No default node configured\033[0m")
        print("Use: rsstrp node add <name> <github-user> <repo> [branch]")
        print("Then: rsstrp node use <name>")
        return

    node_info = config["nodes"].get(node)
    if not node_info:
        print(f"\033[1;31m✗ Node '{node}' not found\033[0m")
        return

    user = node_info["user"]
    repo = node_info["repo"]
    branch = node_info.get("branch", "main")

    raw_url = build_raw_url(user, repo, branch, site, page)

    print(f"\033[90mFetching rsstrp://{site}.tar.go/{page}...\033[0m")
    content, status = fetch(raw_url)

    if status == 200 and content:
        # Add to history
        entry = f"rsstrp://{site}.tar.go/{page}"
        if entry not in config["history"]:
            config["history"].insert(0, entry)
            config["history"] = config["history"][:50]
            save_config(config)

        print(f"\n\033[1;32m✓ rsstrp://{site}.tar.go/{page}\033[0m")
        print(f"\033[90m  via github.com/{user}/{repo} ({branch})\033[0m\n")
        print(render_markdown(content))
        print("\n")
    elif status == 404:
        print(f"\033[1;31m✗ 404: Page not found\033[0m")
        print(f"\033[90m  {raw_url}\033[0m")
        print(f"\nThe site or page does not exist in this node.")
    else:
        print(f"\033[1;31m✗ Failed to load\033[0m")
        if content:
            print(content)

def main():
    parser = argparse.ArgumentParser(
        description="RSSTRP GitHub Client - Browse the Markdown Internet",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  rsstrp example.tar.go                 Visit a site
  rsstrp example.tar.go/about             Visit a specific page
  rsstrp rsstrp://example.tar.go/blog   Full URL format
  rsstrp node add mynet user repo         Add a GitHub node
  rsstrp node use mynet                 Set default node
  rsstrp node list                       Show all nodes
  rsstrp bookmark add example.tar.go     Bookmark a site
  rsstrp bookmark list                   Show bookmarks
  rsstrp history                         Show browsing history
        """
    )

    parser.add_argument("url", nargs="?", help="RSSTRP URL to visit")
    parser.add_argument("--node", "-n", help="Override default node")

    subparsers = parser.add_subparsers(dest="command")

    # Node management
    node_parser = subparsers.add_parser("node", help="Manage GitHub nodes")
    node_sub = node_parser.add_subparsers(dest="node_action")

    node_add = node_sub.add_parser("add", help="Add a node")
    node_add.add_argument("name", help="Node name (e.g. mynet)")
    node_add.add_argument("user", help="GitHub username")
    node_add.add_argument("repo", help="GitHub repo name")
    node_add.add_argument("branch", nargs="?", default="main", help="Branch (default: main)")

    node_use = node_sub.add_parser("use", help="Set default node")
    node_use.add_argument("name", help="Node name")

    node_sub.add_parser("list", help="List nodes")
    node_sub.add_parser("remove", help="Remove a node").add_argument("name")

    # Bookmark
    bm_parser = subparsers.add_parser("bookmark", help="Manage bookmarks")
    bm_parser.add_argument("action", choices=["add", "remove", "list"])
    bm_parser.add_argument("site", nargs="?", help="Site to bookmark")

    # History
    subparsers.add_parser("history", help="Show browsing history")

    args = parser.parse_args()
    config = load_config()

    if args.command == "node":
        if args.node_action == "add":
            config["nodes"][args.name] = {
                "user": args.user,
                "repo": args.repo,
                "branch": args.branch
            }
            if not config["default_node"]:
                config["default_node"] = args.name
            save_config(config)
            print(f"\033[1;32m✓ Node added: {args.name}\033[0m")
            print(f"  github.com/{args.user}/{args.repo} ({args.branch})")
            if not config.get("default_node") or config["default_node"] == args.name:
                print(f"  Set as default node")

        elif args.node_action == "use":
            if args.name in config["nodes"]:
                config["default_node"] = args.name
                save_config(config)
                print(f"\033[1;32m✓ Default node set to: {args.name}\033[0m")
            else:
                print(f"\033[1;31m✗ Node not found: {args.name}\033[0m")

        elif args.node_action == "list":
            if config["nodes"]:
                print("\n\033[1;33mNodes\033[0m")
                for name, info in config["nodes"].items():
                    marker = " ✓" if config.get("default_node") == name else ""
                    print(f"  \033[1;34m▸\033[0m {name}{marker}")
                    print(f"     github.com/{info['user']}/{info['repo']} ({info.get('branch','main')})")
                print()
            else:
                print("No nodes configured")

        elif args.node_action == "remove":
            if args.name in config["nodes"]:
                del config["nodes"][args.name]
                if config.get("default_node") == args.name:
                    config["default_node"] = None
                save_config(config)
                print(f"Removed node: {args.name}")
            else:
                print(f"Node not found: {args.name}")
        return

    if args.command == "bookmark":
        if args.action == "list":
            if config["bookmarks"]:
                print("\n\033[1;33mBookmarks\033[0m")
                for b in config["bookmarks"]:
                    print(f"  \033[1;34m▸\033[0m rsstrp://{b}")
                print()
            else:
                print("No bookmarks saved")
        elif args.action == "add" and args.site:
            site = args.site.replace("rsstrp://", "").strip("/")
            if site not in config["bookmarks"]:
                config["bookmarks"].append(site)
                save_config(config)
                print(f"\033[1;32m✓ Bookmarked: rsstrp://{site}\033[0m")
        elif args.action == "remove" and args.site:
            site = args.site.replace("rsstrp://", "")
            if site in config["bookmarks"]:
                config["bookmarks"].remove(site)
                save_config(config)
                print(f"Removed bookmark: {site}")
        return

    if args.command == "history":
        if config["history"]:
            print("\n\033[1;33mHistory\033[0m")
            for i, h in enumerate(config["history"][:20], 1):
                print(f"  \033[90m{i}.\033[0m {h}")
            print()
        else:
            print("No history yet")
        return

    if not args.url:
        parser.print_help()
        return

    if args.node:
        if args.node in config["nodes"]:
            old = config.get("default_node")
            config["default_node"] = args.node
            browse(args.url, config)
            config["default_node"] = old
        else:
            print(f"\033[1;31m✗ Node not found: {args.node}\033[0m")
    else:
        browse(args.url, config)

if __name__ == "__main__":
    main()
