#!/usr/bin/env python3
"""
RSSTRP Browser - Minimal GUI for the Markdown Internet
Usage: python rsstrp.py
       (opens the browser window)

Maps rsstrp://<site>.tar.go/<page> to raw GitHub content.
No server needed. GitHub is the host.
"""

import os
import sys
import json
import re
import shutil
import tempfile
import urllib.request
import tkinter as tk
from tkinter import ttk, messagebox

# ── Config ─────────────────────────────────────────────────────────

CONFIG_DIR = os.path.expanduser("~/.rsstrp")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
RAW_URL = "https://raw.githubusercontent.com/{user}/{repo}/{branch}/sites/{site}/{page}.md"

os.makedirs(CONFIG_DIR, exist_ok=True)

def load_config():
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
    url = url.strip()
    if url.startswith("rsstrp://"):
        url = url[9:]
    parts = url.split("/", 1)
    site_part = parts[0]
    page = parts[1] if len(parts) > 1 else "index"
    if not site_part.endswith(".tar.go"):
        site_part += ".tar.go"
    return site_part, page

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "RSSTRP-Browser/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8"), resp.status
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, 404
        return f"HTTP Error {e.code}: {e.reason}", e.code
    except Exception as e:
        return f"Error: {e}", 0

# ── Browser Window ────────────────────────────────────────────────

class RSSTRPBrowser:
    def __init__(self, root):
        self.root = root
        self.root.title("RSSTRP Browser")
        self.root.geometry("900x700")
        self.root.configure(bg="#0d1117")

        self.config = load_config()
        self.current_site = ""
        self.current_page = ""
        self.back_stack = []

        # Temp directory for any file operations
        self.temp_dir = tempfile.mkdtemp(prefix="rsstrp_")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.build_ui()

        # If no node, prompt setup
        if not self.config.get("default_node"):
            self.root.after(300, self.prompt_setup)
        else:
            self.root.after(300, lambda: self.navigate("welcome.tar.go"))

    def build_ui(self):
        # ── Top Bar ──
        top = tk.Frame(self.root, bg="#161b22", height=44)
        top.pack(fill="x", padx=0, pady=0)
        top.pack_propagate(False)

        # Back button
        self.back_btn = tk.Button(top, text="◀", command=self.go_back,
                                   bg="#21262d", fg="#c9d1d9", activebackground="#30363d",
                                   font=("Segoe UI", 11), bd=0, padx=12, cursor="hand2")
        self.back_btn.pack(side="left", padx=(8, 2), pady=6)

        # Home button
        tk.Button(top, text="🏠", command=self.go_home,
                  bg="#21262d", fg="#c9d1d9", activebackground="#30363d",
                  font=("Segoe UI", 11), bd=0, padx=10, cursor="hand2").pack(side="left", padx=2, pady=6)

        # Address bar
        self.addr_var = tk.StringVar()
        self.addr = tk.Entry(top, textvariable=self.addr_var,
                             bg="#0d1117", fg="#c9d1d9", insertbackground="#58a6ff",
                             font=("Consolas", 11), bd=1, relief="flat",
                             highlightthickness=1, highlightcolor="#58a6ff",
                             highlightbackground="#30363d")
        self.addr.pack(side="left", fill="x", expand=True, padx=6, pady=6, ipady=4)
        self.addr.bind("<Return>", lambda e: self.navigate())

        # Go button
        tk.Button(top, text="Go", command=self.navigate,
                  bg="#238636", fg="white", activebackground="#2ea043",
                  font=("Segoe UI", 10, "bold"), bd=0, padx=16, pady=2,
                  cursor="hand2").pack(side="left", padx=(0, 4), pady=6)

        # Menu button
        tk.Button(top, text="☰", command=self.show_menu,
                  bg="#21262d", fg="#c9d1d9", activebackground="#30363d",
                  font=("Segoe UI", 11), bd=0, padx=12, cursor="hand2").pack(side="left", padx=(2, 8), pady=6)

        # ── Status Bar ──
        self.status = tk.Label(self.root, text="Ready", anchor="w",
                               bg="#010409", fg="#8b949e", font=("Consolas", 9))
        self.status.pack(fill="x", side="bottom")

        # ── Content Area ──
        self.text = tk.Text(self.root, wrap="word", state="disabled",
                            bg="#0d1117", fg="#c9d1d9",
                            font=("Segoe UI", 12),
                            padx=24, pady=20,
                            bd=0, highlightthickness=0)
        self.text.pack(fill="both", expand=True)

        # Scrollbar
        sb = ttk.Scrollbar(self.text, command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # ── Text Tags ──
        self.text.tag_configure("h1", font=("Segoe UI", 22, "bold"),
                                foreground="#58a6ff", spacing3=6)
        self.text.tag_configure("h2", font=("Segoe UI", 16, "bold"),
                                foreground="#7ee787", spacing3=4)
        self.text.tag_configure("h3", font=("Segoe UI", 13, "bold"),
                                foreground="#d2a8ff", spacing3=2)
        self.text.tag_configure("h4", font=("Segoe UI", 12, "bold"),
                                foreground="#79c0ff")
        self.text.tag_configure("code", font=("Consolas", 10),
                                foreground="#79c0ff", spacing1=2, spacing3=2)
        self.text.tag_configure("quote", font=("Segoe UI", 11, "italic"),
                                foreground="#8b949e")
        self.text.tag_configure("list", font=("Segoe UI", 11),
                                foreground="#c9d1d9", spacing1=2)
        self.text.tag_configure("rule", font=("Consolas", 9),
                                foreground="#30363d")
        self.text.tag_configure("link", font=("Segoe UI", 11, "underline"),
                                foreground="#58a6ff")
        self.text.tag_configure("bold", font=("Segoe UI", 11, "bold"))
        self.text.tag_configure("italic", font=("Segoe UI", 11, "italic"))
        self.text.tag_configure("error", font=("Segoe UI", 12),
                                foreground="#f85149")

        # Cursor change on link hover
        self.text.bind("<Motion>", self.on_motion)

    def prompt_setup(self):
        result = messagebox.askyesno("Welcome to RSSTRP",
                                     "No GitHub node configured yet.\n\n"
                                     "A node is a GitHub repo that hosts your RSSTRP network.\n\n"
                                     "Add one now?")
        if result:
            self.open_node_dialog()
        else:
            self.render_error("No node configured.\n\n"
                              "Click the menu (☰) > Add Node to set one up.")

    def open_node_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("Add Node")
        win.geometry("380x240")
        win.configure(bg="#161b22")
        win.transient(self.root)
        win.grab_set()
        win.resizable(False, False)

        tk.Label(win, text="Node name (anything you want):", bg="#161b22", fg="#c9d1d9",
                 font=("Segoe UI", 10)).pack(anchor="w", padx=18, pady=(18, 0))
        name_var = tk.StringVar(value="mynet")
        tk.Entry(win, textvariable=name_var, font=("Consolas", 10),
                 bg="#0d1117", fg="#c9d1d9", insertbackground="white",
                 bd=1, relief="flat", highlightthickness=1,
                 highlightcolor="#58a6ff", highlightbackground="#30363d").pack(fill="x", padx=18, pady=4)

        tk.Label(win, text="GitHub username:", bg="#161b22", fg="#c9d1d9",
                 font=("Segoe UI", 10)).pack(anchor="w", padx=18, pady=(10, 0))
        user_var = tk.StringVar()
        tk.Entry(win, textvariable=user_var, font=("Consolas", 10),
                 bg="#0d1117", fg="#c9d1d9", insertbackground="white",
                 bd=1, relief="flat", highlightthickness=1,
                 highlightcolor="#58a6ff", highlightbackground="#30363d").pack(fill="x", padx=18, pady=4)

        tk.Label(win, text="Repo name:", bg="#161b22", fg="#c9d1d9",
                 font=("Segoe UI", 10)).pack(anchor="w", padx=18, pady=(10, 0))
        repo_var = tk.StringVar()
        tk.Entry(win, textvariable=repo_var, font=("Consolas", 10),
                 bg="#0d1117", fg="#c9d1d9", insertbackground="white",
                 bd=1, relief="flat", highlightthickness=1,
                 highlightcolor="#58a6ff", highlightbackground="#30363d").pack(fill="x", padx=18, pady=4)

        def do_add():
            name = name_var.get().strip()
            user = user_var.get().strip()
            repo = repo_var.get().strip()
            if name and user and repo:
                self.config["nodes"][name] = {"user": user, "repo": repo, "branch": "main"}
                self.config["default_node"] = name
                save_config(self.config)
                self.set_status(f"Node added: {name}")
                win.destroy()
                self.navigate("welcome.tar.go")

        tk.Button(win, text="Add Node", command=do_add,
                  bg="#238636", fg="white", activebackground="#2ea043",
                  font=("Segoe UI", 10, "bold"), bd=0, padx=24, pady=5,
                  cursor="hand2").pack(pady=16)

    def set_status(self, msg):
        self.status.config(text=msg)
        self.root.update_idletasks()

    def navigate(self, url=None):
        if url is None:
            url = self.addr_var.get().strip()
        if not url:
            return

        # Save current for back button
        if self.current_site:
            current_full = f"rsstrp://{self.current_site}/{self.current_page}"
            self.back_stack.append(current_full)

        site, page = parse_rsstrp(url)
        self.current_site = site
        self.current_page = page

        display_url = f"rsstrp://{site}/{page}"
        self.addr_var.set(display_url)

        node = self.config.get("default_node")
        if not node:
            self.prompt_setup()
            return

        node_info = self.config["nodes"].get(node)
        if not node_info:
            self.render_error(f"Node '{node}' not found.\n\n"
                              "Click the menu (☰) > Nodes to check your setup.")
            return

        user = node_info["user"]
        repo = node_info["repo"]
        branch = node_info.get("branch", "main")
        raw_url = RAW_URL.format(user=user, repo=repo, branch=branch, site=site, page=page)

        self.set_status(f"Fetching {display_url} ...")
        self.root.update()

        content, status = fetch(raw_url)

        if status == 200 and content:
            entry = f"rsstrp://{site}/{page}"
            if entry not in self.config["history"]:
                self.config["history"].insert(0, entry)
                self.config["history"] = self.config["history"][:50]
                save_config(self.config)
            self.render(content)
            self.set_status(f"Loaded {display_url}  |  github.com/{user}/{repo} ({branch})")
        elif status == 404:
            self.render_error(
                f"404: Page not found\n\n"
                f"{display_url}\n\n"
                f"{raw_url}\n\n"
                f"Make sure:\n"
                f"  1. The repo exists on GitHub\n"
                f"  2. The sites/ folder was uploaded\n"
                f"  3. The file {site}/{page}.md exists in the repo\n\n"
                f"If you just created the repo, make sure you uploaded all the files from the zip."
            )
            self.set_status("404 Not Found")
        else:
            self.render_error(f"Failed to load\n\n{content or 'Unknown error'}")
            self.set_status("Error loading page")

    def render(self, md_text):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")

        lines = md_text.split("\n")
        in_code = False

        for line in lines:
            stripped = line.strip()

            # Code block toggle
            if stripped.startswith("```"):
                if in_code:
                    in_code = False
                    self.text.insert("end", "\n", "normal")
                else:
                    in_code = True
                    self.text.insert("end", f"{'─' * 50}\n", "rule")
                continue

            if in_code:
                self.text.insert("end", f"  {line}\n", "code")
                continue

            # Horizontal rule
            if stripped in ("---", "***", "___"):
                self.text.insert("end", f"{'─' * 60}\n", "rule")
            # Headers
            elif stripped.startswith("# "):
                self.text.insert("end", "\n", "normal")
                self.text.insert("end", f"{stripped[2:]}\n", "h1")
                self.text.insert("end", f"{'━' * 60}\n", "rule")
            elif stripped.startswith("## "):
                self.text.insert("end", "\n", "normal")
                self.text.insert("end", f"{stripped[3:]}\n", "h2")
            elif stripped.startswith("### "):
                self.text.insert("end", f"  {stripped[4:]}\n", "h3")
            elif stripped.startswith("#### "):
                self.text.insert("end", f"    {stripped[5:]}\n", "h4")
            # Blockquote
            elif stripped.startswith("> "):
                self.text.insert("end", f"  │ {stripped[2:]}\n", "quote")
            # Lists
            elif stripped.startswith("- ") or stripped.startswith("* "):
                self.text.insert("end", f"    • {stripped[2:]}\n", "list")
            elif re.match(r'^\d+\.\s', stripped):
                num = re.match(r'^(\d+)\.', stripped).group(1)
                text = stripped[len(num)+2:]
                self.text.insert("end", f"    {num}. {text}\n", "list")
            # Empty
            elif not stripped:
                self.text.insert("end", "\n", "normal")
            # Normal paragraph with inline formatting
            else:
                self.insert_rich_text("  " + stripped + "\n")

        self.text.config(state="disabled")

    def insert_rich_text(self, text):
        """Insert text with inline bold, italic, code, and links."""
        remaining = text
        link_pattern = re.compile(r'\[([^\]]+)\]\(([^\)]+)\)')
        bold_pattern = re.compile(r'\*\*(.+?)\*\*')
        italic_pattern = re.compile(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)')
        code_pattern = re.compile(r'`([^`]+)`')

        while remaining:
            patterns = []

            m_link = link_pattern.search(remaining)
            if m_link:
                patterns.append((m_link.start(), m_link.end(), "link", m_link))
            m_bold = bold_pattern.search(remaining)
            if m_bold:
                patterns.append((m_bold.start(), m_bold.end(), "bold", m_bold))
            m_italic = italic_pattern.search(remaining)
            if m_italic:
                patterns.append((m_italic.start(), m_italic.end(), "italic", m_italic))
            m_code = code_pattern.search(remaining)
            if m_code:
                patterns.append((m_code.start(), m_code.end(), "code", m_code))

            if not patterns:
                self.text.insert("end", remaining, "normal")
                break

            patterns.sort(key=lambda x: x[0])
            start, end, ptype, match = patterns[0]

            if start > 0:
                self.text.insert("end", remaining[:start], "normal")

            if ptype == "link":
                link_text = match.group(1)
                link_url = match.group(2)
                tag_name = f"lnk_{id(match)}"
                self.text.insert("end", link_text, ("link", tag_name))
                self.text.tag_bind(tag_name, "<Button-1>",
                                   lambda e, u=link_url: self.handle_link(u))
            elif ptype == "bold":
                self.text.insert("end", match.group(1), "bold")
            elif ptype == "italic":
                self.text.insert("end", match.group(1), "italic")
            elif ptype == "code":
                self.text.insert("end", match.group(1), "code")

            remaining = remaining[end:]

    def handle_link(self, url):
        if url.startswith("rsstrp://"):
            self.navigate(url.replace("rsstrp://", ""))
        else:
            import webbrowser
            webbrowser.open(url)

    def render_error(self, msg):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("end", "\n\n", "normal")
        self.text.insert("end", "  ✗ ERROR\n", "h1")
        self.text.insert("end", f"{'━' * 60}\n\n", "rule")
        for line in msg.split("\n"):
            self.text.insert("end", f"{line}\n", "error")
        self.text.config(state="disabled")

    def go_back(self):
        if self.back_stack:
            url = self.back_stack.pop()
            self.navigate(url.replace("rsstrp://", ""))

    def go_home(self):
        self.back_stack.clear()
        self.navigate("welcome.tar.go")

    def show_menu(self):
        menu = tk.Menu(self.root, tearoff=0, bg="#161b22", fg="#c9d1d9",
                       activebackground="#238636", activeforeground="white",
                       bd=0, font=("Segoe UI", 10))
        menu.add_command(label="➕ Add Node", command=self.open_node_dialog)
        menu.add_command(label="📁 Nodes", command=self.show_nodes)
        menu.add_command(label="🔖 Bookmarks", command=self.show_bookmarks)
        menu.add_command(label="🕐 History", command=self.show_history)
        menu.add_separator()
        menu.add_command(label="ℹ️ About", command=self.show_about)

        try:
            menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
        finally:
            menu.grab_release()

    def show_nodes(self):
        nodes = self.config.get("nodes", {})
        if not nodes:
            messagebox.showinfo("Nodes", "No nodes configured.")
            return
        msg = "Nodes:\n\n"
        for name, info in nodes.items():
            marker = "  <-- default" if self.config.get("default_node") == name else ""
            msg += f"  {name}{marker}\n"
            msg += f"  github.com/{info['user']}/{info['repo']} ({info.get('branch','main')})\n\n"
        messagebox.showinfo("Nodes", msg)

    def show_bookmarks(self):
        bms = self.config.get("bookmarks", [])
        if not bms:
            messagebox.showinfo("Bookmarks", "No bookmarks saved.")
            return
        win = tk.Toplevel(self.root)
        win.title("Bookmarks")
        win.geometry("400x300")
        win.configure(bg="#0d1117")
        win.transient(self.root)

        lb = tk.Listbox(win, bg="#0d1117", fg="#c9d1d9", font=("Consolas", 11),
                        selectbackground="#238636", bd=0, highlightthickness=0)
        lb.pack(fill="both", expand=True, padx=10, pady=10)
        for b in bms:
            lb.insert("end", f"rsstrp://{b}")

        def on_select(event):
            sel = lb.curselection()
            if sel:
                url = lb.get(sel[0])
                win.destroy()
                self.navigate(url.replace("rsstrp://", ""))

        lb.bind("<Double-Button-1>", on_select)

    def show_history(self):
        hist = self.config.get("history", [])[:20]
        if not hist:
            messagebox.showinfo("History", "No history yet.")
            return
        win = tk.Toplevel(self.root)
        win.title("History")
        win.geometry("400x300")
        win.configure(bg="#0d1117")
        win.transient(self.root)

        lb = tk.Listbox(win, bg="#0d1117", fg="#c9d1d9", font=("Consolas", 11),
                        selectbackground="#238636", bd=0, highlightthickness=0)
        lb.pack(fill="both", expand=True, padx=10, pady=10)
        for h in hist:
            lb.insert("end", h)

        def on_select(event):
            sel = lb.curselection()
            if sel:
                url = lb.get(sel[0])
                win.destroy()
                self.navigate(url.replace("rsstrp://", ""))

        lb.bind("<Double-Button-1>", on_select)

    def show_about(self):
        messagebox.showinfo("About RSSTRP",
            "RSSTRP Browser v1.0\n\n"
            "Remote Secure Send Transfer Receive Protocol\n\n"
            "A minimal Markdown internet browser.\n"
            "GitHub hosts the content.\n"
            "No server required.\n\n"
            "rsstrp://<site>.tar.go/<page>")

    def on_motion(self, event):
        tag = self.text.tag_names("@{},{}".format(event.x, event.y))
        if any(t.startswith("lnk_") for t in tag):
            self.text.config(cursor="hand2")
        else:
            self.text.config(cursor="xterm")

    def on_close(self):
        try:
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except:
            pass
        self.root.destroy()

# ── Main ────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    app = RSSTRPBrowser(root)
    root.mainloop()

if __name__ == "__main__":
    main()
