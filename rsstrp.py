#!/usr/bin/env python3
"""
RSSTRP Browser - Chrome-Style Full-Size Web & Markdown Browser
Usage: python rsstrp-v7.py
       (opens maximized like Google Chrome with tabs, bookmarks bar, and full web/Markdown support)

Maps rsstrp://<site>.tar.go/<file> to raw GitHub content.
If no file/page is specified (e.g. rsstrp://welcome.tar.go), auto-routes to index.md.
Supports full HTML5, CSS3, JavaScript, online CDNs, and Markdown.
Thread-safe for Windows WebView2.
"""

import os
import json
import html
import queue
import re
import threading
import urllib.request
import urllib.parse
import webbrowser
import markdown
import webview

# ── Config ─────────────────────────────────────────────────────────

CONFIG_DIR = os.path.expanduser("~/.rsstrp")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
RAW_BASE = "https://raw.githubusercontent.com/{user}/{repo}/{branch}/sites/{site}/"

os.makedirs(CONFIG_DIR, exist_ok=True)

def load_config():
    if not os.path.exists(CONFIG_FILE):
        default = {"default_node": None, "nodes": {}, "bookmarks": [], "history": []}
        save_config(default)
        return default
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

# ── Fetching & Routing ──────────────────────────────────────────────

def parse_rsstrp(url):
    url = url.strip()
    if url.startswith("rsstrp://"):
        url = url[9:]
    parts = url.split("/", 1)
    site_part = parts[0]
    page = parts[1].strip("/") if len(parts) > 1 and parts[1].strip("/") else "index.md"
    if not site_part.endswith(".tar.go"):
        site_part += ".tar.go"
    return site_part, page

def fetch_raw(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "RSSTRP-Browser/4.1"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="replace"), resp.status
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, 404
        return f"HTTP Error {e.code}: {e.reason}", e.code
    except Exception as e:
        return f"Error: {e}", 0

def resolve_github_page(base_url, page):
    """
    Fetches exact filenames without blindly appending .md.
    - Root site (no page specified, e.g. welcome.tar.go): auto-routes to index.md.
    - Explicit filename with extension (e.g. app.html, notes.md): fetches exact file.
    - Extensionless path: tries exact filename first, then .html, then .md.
    """
    if not page:
        candidates = ["index.md"]
    elif "." in os.path.basename(page):
        candidates = [page]
    else:
        candidates = [page, f"{page}.html", f"{page}.md"]

    last_status = 404
    last_err = None

    for candidate in candidates:
        target_url = base_url + candidate
        content, status = fetch_raw(target_url)
        if status == 200 and content is not None:
            return content, 200, candidate, target_url
        last_status = status
        last_err = content

    return last_err, last_status, candidates[0], base_url + candidates[0]


def normalize_markdown_links(content):
    """
    Accept both standard Markdown links and the malformed nested format:
      [Visit Example]\\([https://example.com](https://example.com))

    The malformed form is converted to:
      [Visit Example](https://example.com)

    Fenced code blocks are left untouched.
    """
    malformed_link = re.compile(
        r"\[([^\]]+)\]\\?\(\[([^\]]+)\]\((https?://[^)\s]+)\)\)"
    )

    # Split around fenced code blocks so examples in code remain unchanged.
    parts = re.split(r"(```[\\s\\S]*?```|~~~[\\s\\S]*?~~~)", content)
    for index in range(0, len(parts), 2):
        parts[index] = malformed_link.sub(
            lambda match: f"[{match.group(1)}]({match.group(3)})",
            parts[index]
        )
    return "".join(parts)

# ── Markdown & HTML Styling ─────────────────────────────────────────

GITHUB_DARK_CSS = """
<style>
    body {
        background-color: #0d1117;
        color: #c9d1d9;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
        font-size: 16px;
        line-height: 1.65;
        padding: 32px 48px;
        margin: 0 auto;
        max-width: 1040px;
    }
    h1, h2, h3, h4 {
        margin-top: 24px;
        margin-bottom: 12px;
        font-weight: 600;
        line-height: 1.25;
    }
    h1 { font-size: 2.1em; color: #58a6ff; border-bottom: 1px solid #30363d; padding-bottom: 8px; }
    h2 { font-size: 1.55em; color: #7ee787; border-bottom: 1px solid #21262d; padding-bottom: 6px; }
    h3 { font-size: 1.25em; color: #d2a8ff; }
    h4 { font-size: 1.05em; color: #79c0ff; }
    a { color: #58a6ff; text-decoration: none; }
    a:hover { text-decoration: underline; }
    code {
        font-family: Consolas, "Liberation Mono", Menlo, monospace;
        background-color: #161b22;
        color: #79c0ff;
        padding: 2px 6px;
        border-radius: 4px;
        font-size: 0.9em;
    }
    pre {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 16px;
        overflow-x: auto;
    }
    pre code {
        background-color: transparent;
        padding: 0;
        color: #c9d1d9;
    }
    blockquote {
        margin: 14px 0;
        padding: 6px 18px;
        color: #8b949e;
        border-left: 4px solid #30363d;
        background-color: #161b22;
    }
    ul, ol { padding-left: 26px; }
    li { margin: 5px 0; }
    hr { border: 0; border-top: 1px solid #30363d; margin: 24px 0; }
    table {
        border-collapse: collapse;
        width: 100%;
        margin: 18px 0;
    }
    th, td {
        border: 1px solid #30363d;
        padding: 10px 14px;
        text-align: left;
    }
    th { background-color: #161b22; color: #f0f6fc; }
    tr:nth-child(even) { background-color: #161b22; }
    img { max-width: 100%; border-radius: 6px; }
    .error-box {
        border: 1px solid #f85149;
        background-color: #161b22;
        padding: 28px;
        border-radius: 10px;
        color: #f85149;
        margin-top: 24px;
    }
    .error-box h2 {
        color: #f85149;
        border-bottom: 1px solid #30363d;
        margin-top: 0;
    }
</style>
"""

LINK_INTERCEPTOR_JS = """
<script>
document.addEventListener('click', function(e) {
    const anchor = e.target.closest('a');
    if (!anchor) return;
    const href = anchor.getAttribute('href');
    if (!href || href.startsWith('#') || href.startsWith('javascript:')) return;

    e.preventDefault();
    if (window.parent && window.parent !== window) {
        window.parent.postMessage({
            type: 'rsstrp-link',
            href: href,
            newTab: e.ctrlKey || e.metaKey || e.button === 1
        }, '*');
    }
}, true);
</script>
"""

# ── Chrome-Style Browser Shell UI ───────────────────────────────────

SHELL_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>RSSTRP Browser</title>
<style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body, html {
        height: 100vh;
        width: 100vw;
        background: #202124;
        color: #e8eaed;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        display: flex;
        flex-direction: column;
        overflow: hidden;
        user-select: none;
    }

    /* ── Chrome Tab Strip ── */
    #tab-strip {
        height: 38px;
        background: #202124;
        display: flex;
        align-items: flex-end;
        padding: 6px 10px 0 10px;
        gap: 4px;
        flex-shrink: 0;
        overflow-x: auto;
    }
    #tab-strip::-webkit-scrollbar { display: none; }
    .tab {
        height: 32px;
        min-width: 140px;
        max-width: 240px;
        flex: 1;
        background: #292a2d;
        color: #9aa0a6;
        border-radius: 8px 8px 0 0;
        display: flex;
        align-items: center;
        padding: 0 10px 0 12px;
        gap: 8px;
        font-size: 12px;
        cursor: pointer;
        position: relative;
        transition: background 0.12s;
    }
    .tab:hover { background: #323639; color: #e8eaed; }
    .tab.active {
        background: #35363a;
        color: #e8eaed;
        font-weight: 500;
    }
    .tab-icon {
        font-size: 12px;
        flex-shrink: 0;
    }
    .tab-title {
        flex: 1;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .tab-close {
        width: 18px;
        height: 18px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        color: #9aa0a6;
        flex-shrink: 0;
    }
    .tab-close:hover { background: rgba(255,255,255,0.15); color: #fff; }
    #new-tab-btn {
        width: 28px;
        height: 28px;
        margin-bottom: 2px;
        border-radius: 50%;
        border: none;
        background: transparent;
        color: #9aa0a6;
        font-size: 18px;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    #new-tab-btn:hover { background: #323639; color: #e8eaed; }

    /* ── Chrome Omnibox Toolbar ── */
    #toolbar {
        height: 44px;
        background: #35363a;
        display: flex;
        align-items: center;
        padding: 0 10px;
        gap: 6px;
        flex-shrink: 0;
    }
    .chrome-btn {
        width: 30px;
        height: 30px;
        border-radius: 50%;
        border: none;
        background: transparent;
        color: #e8eaed;
        font-size: 15px;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .chrome-btn:hover { background: rgba(255,255,255,0.1); }
    .chrome-btn:disabled { opacity: 0.35; cursor: default; }
    .chrome-btn:disabled:hover { background: transparent; }

    #omnibox-wrap {
        flex: 1;
        height: 32px;
        background: #202124;
        border: 1px solid transparent;
        border-radius: 16px;
        display: flex;
        align-items: center;
        padding: 0 12px;
        gap: 8px;
    }
    #omnibox-wrap:focus-within {
        background: #202124;
        border-color: #8ab4f8;
        box-shadow: 0 0 0 1px #8ab4f8;
    }
    #protocol-badge {
        font-size: 11px;
        color: #8ab4f8;
        background: rgba(138, 180, 248, 0.14);
        padding: 2px 7px;
        border-radius: 10px;
        font-weight: 600;
        flex-shrink: 0;
    }
    #addr {
        flex: 1;
        background: transparent;
        border: none;
        color: #e8eaed;
        font-family: Consolas, "Liberation Mono", Menlo, monospace;
        font-size: 13px;
        outline: none;
    }
    #star-btn {
        background: transparent;
        border: none;
        color: #9aa0a6;
        font-size: 15px;
        cursor: pointer;
        padding: 2px 4px;
        border-radius: 50%;
    }
    #star-btn:hover { color: #fdd663; background: rgba(255,255,255,0.08); }
    #star-btn.bookmarked { color: #8ab4f8; }

    #node-pill {
        background: #292a2d;
        border: 1px solid #3c4043;
        color: #81c995;
        font-size: 11px;
        padding: 4px 10px;
        border-radius: 12px;
        cursor: pointer;
        white-space: nowrap;
        flex-shrink: 0;
    }
    #node-pill:hover { background: #3c4043; }

    /* ── Chrome Bookmarks Bar ── */
    #bookmarks-bar {
        height: 30px;
        background: #35363a;
        border-bottom: 1px solid #202124;
        display: flex;
        align-items: center;
        padding: 0 12px;
        gap: 6px;
        overflow-x: auto;
        flex-shrink: 0;
    }
    #bookmarks-bar::-webkit-scrollbar { display: none; }
    .bm-chip {
        height: 22px;
        padding: 0 9px;
        border-radius: 11px;
        background: transparent;
        color: #bdc1c6;
        font-size: 12px;
        display: flex;
        align-items: center;
        gap: 5px;
        cursor: pointer;
        white-space: nowrap;
    }
    .bm-chip:hover { background: rgba(255,255,255,0.1); color: #fff; }

    /* ── Viewport Container ── */
    #viewport-container {
        flex: 1;
        width: 100%;
        position: relative;
        background: #0d1117;
    }
    .tab-frame {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        border: none;
        background: #0d1117;
        display: none;
    }
    .tab-frame.active { display: block; }

    /* ── Subtle Status Bar ── */
    #statusbar {
        height: 22px;
        background: #202124;
        border-top: 1px solid #292a2d;
        color: #9aa0a6;
        font-family: Consolas, monospace;
        font-size: 11px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 12px;
        flex-shrink: 0;
    }

    /* ── Chrome 3-Dots Dropdown Menu ── */
    #menu-dropdown {
        position: absolute;
        top: 80px;
        right: 10px;
        background: #292a2d;
        border: 1px solid #3c4043;
        border-radius: 8px;
        width: 230px;
        box-shadow: 0 8px 24px rgba(0,0,0,0.65);
        display: none;
        flex-direction: column;
        padding: 6px 0;
        z-index: 1000;
    }
    #menu-dropdown.open { display: flex; }
    .menu-item {
        padding: 8px 16px;
        font-size: 13px;
        cursor: pointer;
        color: #e8eaed;
        display: flex;
        justify-content: space-between;
    }
    .menu-item:hover { background: #3c4043; }
    .menu-shortcut { color: #9aa0a6; font-size: 11px; }
    .menu-sep { height: 1px; background: #3c4043; margin: 4px 0; }

    /* ── Modals ── */
    #modal-overlay {
        position: fixed;
        inset: 0;
        background: rgba(0, 0, 0, 0.7);
        display: none;
        align-items: center;
        justify-content: center;
        z-index: 2000;
    }
    #modal-overlay.open { display: flex; }
    #modal-box {
        background: #292a2d;
        border: 1px solid #3c4043;
        border-radius: 12px;
        width: 440px;
        max-width: 92vw;
        padding: 22px;
        box-shadow: 0 12px 36px rgba(0,0,0,0.75);
    }
    #modal-title { font-size: 16px; font-weight: 600; margin-bottom: 14px; color: #e8eaed; }
    .field { margin-bottom: 12px; }
    .field label { display: block; font-size: 12px; color: #9aa0a6; margin-bottom: 4px; }
    .field input {
        width: 100%;
        height: 34px;
        background: #202124;
        border: 1px solid #3c4043;
        border-radius: 6px;
        color: #e8eaed;
        padding: 0 10px;
        font-family: Consolas, monospace;
        font-size: 13px;
    }
    .field input:focus { border-color: #8ab4f8; outline: none; }
    .modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
    .modal-btn {
        height: 32px;
        padding: 0 14px;
        border-radius: 6px;
        border: 1px solid #3c4043;
        background: #35363a;
        color: #e8eaed;
        font-size: 13px;
        cursor: pointer;
    }
    .modal-btn:hover { background: #3c4043; }
    .modal-btn.primary {
        background: #8ab4f8;
        color: #202124;
        border-color: #8ab4f8;
        font-weight: 600;
    }
    .modal-btn.primary:hover { background: #aecbfa; }
    .list-item {
        padding: 9px 12px;
        border-bottom: 1px solid #3c4043;
        font-family: Consolas, monospace;
        font-size: 12px;
        cursor: pointer;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .list-item:hover { background: #35363a; }
    .list-scroll { max-height: 280px; overflow-y: auto; border: 1px solid #3c4043; border-radius: 8px; background: #202124; }
</style>
</head>
<body>
    <!-- Chrome Tab Bar -->
    <div id="tab-strip">
        <button id="new-tab-btn" onclick="createTab('welcome.tar.go')" title="New Tab (Ctrl+T)">+</button>
    </div>

    <!-- Chrome Navigation & Omnibox Bar -->
    <div id="toolbar">
        <button class="chrome-btn" id="btn-back" onclick="tabBack()" title="Back (Alt+Left)">&#8592;</button>
        <button class="chrome-btn" id="btn-fwd" onclick="tabForward()" title="Forward (Alt+Right)">&#8594;</button>
        <button class="chrome-btn" id="btn-reload" onclick="tabReload()" title="Reload (Ctrl+R)">&#8635;</button>
        <button class="chrome-btn" onclick="navigateActive('welcome.tar.go')" title="Home">&#8962;</button>

        <div id="omnibox-wrap">
            <span id="protocol-badge">RSSTRP</span>
            <input id="addr" type="text" placeholder="Search or enter rsstrp://<site>.tar.go/<file>" onkeydown="if(event.key==='Enter') go()">
            <button id="star-btn" onclick="toggleCurrentBookmark()" title="Bookmark this tab">&#9734;</button>
        </div>

        <div id="node-pill" onclick="openNodesModal()" title="Active GitHub Node">No Node</div>
        <button class="chrome-btn" onclick="toggleMenu(event)" title="Customize and control RSSTRP">&#8942;</button>
    </div>

    <!-- Chrome Bookmarks Bar -->
    <div id="bookmarks-bar"></div>

    <!-- Multi-Tab Viewport Container -->
    <div id="viewport-container"></div>

    <!-- Status Bar -->
    <div id="statusbar">
        <span id="status-left">Ready</span>
        <span id="status-right">RSSTRP Engine v4.1</span>
    </div>

    <!-- Chrome 3-Dot Menu -->
    <div id="menu-dropdown">
        <div class="menu-item" onclick="createTab('welcome.tar.go')">New tab <span class="menu-shortcut">Ctrl+T</span></div>
        <div class="menu-sep"></div>
        <div class="menu-item" onclick="openAddNodeModal()">Add GitHub node...</div>
        <div class="menu-item" onclick="openNodesModal()">Manage nodes</div>
        <div class="menu-sep"></div>
        <div class="menu-item" onclick="openBookmarksModal()">Bookmarks</div>
        <div class="menu-item" onclick="openHistoryModal()">History <span class="menu-shortcut">Ctrl+H</span></div>
        <div class="menu-sep"></div>
        <div class="menu-item" onclick="openAboutModal()">About RSSTRP</div>
    </div>

    <!-- Modal Dialog -->
    <div id="modal-overlay" onclick="if(event.target===this) closeModal()">
        <div id="modal-box">
            <div id="modal-title">Modal</div>
            <div id="modal-body"></div>
        </div>
    </div>

<script>
    let tabs = [];
    let activeTabId = null;
    let tabCounter = 0;
    let cachedState = { default_node: null, nodes: {}, bookmarks: [], history: [] };

    function getActiveTab() {
        return tabs.find(t => t.id === activeTabId) || null;
    }

    function createTab(initialUrl = 'welcome.tar.go') {
        const id = 'tab_' + (++tabCounter);
        const iframe = document.createElement('iframe');
        iframe.id = 'frame_' + id;
        iframe.className = 'tab-frame';
        iframe.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-forms allow-popups allow-modals');
        document.getElementById('viewport-container').appendChild(iframe);

        const tabObj = {
            id: id,
            title: 'New Tab',
            url: '',
            history: [],
            historyIndex: -1,
            status: 'Ready'
        };
        tabs.push(tabObj);
        switchTab(id);

        if (initialUrl) {
            navigateTab(id, initialUrl, true);
        }
        return id;
    }

    function closeTab(id, e) {
        if (e) e.stopPropagation();
        const idx = tabs.findIndex(t => t.id === id);
        if (idx === -1) return;

        const frame = document.getElementById('frame_' + id);
        if (frame) frame.remove();
        tabs.splice(idx, 1);

        if (tabs.length === 0) {
            createTab('welcome.tar.go');
            return;
        }
        if (activeTabId === id) {
            const nextIdx = Math.min(idx, tabs.length - 1);
            switchTab(tabs[nextIdx].id);
        } else {
            renderTabStrip();
        }
    }

    function switchTab(id) {
        activeTabId = id;
        document.querySelectorAll('.tab-frame').forEach(f => f.classList.remove('active'));
        const activeFrame = document.getElementById('frame_' + id);
        if (activeFrame) activeFrame.classList.add('active');

        const tab = getActiveTab();
        if (tab) {
            document.getElementById('addr').value = tab.url;
            document.getElementById('status-left').textContent = tab.status;
            document.title = tab.title + ' - RSSTRP Browser';
            updateNavButtons(tab);
            updateStarButton(tab.url);
        }
        renderTabStrip();
    }

    function renderTabStrip() {
        const strip = document.getElementById('tab-strip');
        const newBtn = document.getElementById('new-tab-btn');
        strip.querySelectorAll('.tab').forEach(el => el.remove());

        tabs.forEach(t => {
            const el = document.createElement('div');
            el.className = 'tab' + (t.id === activeTabId ? ' active' : '');
            el.onclick = () => switchTab(t.id);
            el.innerHTML = `
                <span class="tab-icon">&#127760;</span>
                <span class="tab-title">${escapeHtml(t.title)}</span>
                <span class="tab-close" onclick="closeTab('${t.id}', event)" title="Close tab">&#10005;</span>
            `;
            strip.insertBefore(el, newBtn);
        });
    }

    function updateNavButtons(tab) {
        document.getElementById('btn-back').disabled = !(tab && tab.historyIndex > 0);
        document.getElementById('btn-fwd').disabled = !(tab && tab.historyIndex < tab.history.length - 1);
    }

    function updateStarButton(url) {
        const star = document.getElementById('star-btn');
        const isBm = (cachedState.bookmarks || []).includes(url);
        star.innerHTML = isBm ? '&#9733;' : '&#9734;';
        star.classList.toggle('bookmarked', isBm);
    }

    function renderBookmarksBar() {
        const bar = document.getElementById('bookmarks-bar');
        const bms = cachedState.bookmarks || [];
        let html = `<div class="bm-chip" onclick="navigateActive('welcome.tar.go')">&#8962; Home</div>`;
        bms.forEach(u => {
            const label = u.replace('rsstrp://', '');
            html += `<div class="bm-chip" onclick="navigateActive('${u}')">&#128196; ${escapeHtml(label)}</div>`;
        });
        bar.innerHTML = html;
    }

    function go() {
        const val = document.getElementById('addr').value.trim();
        if (val) navigateActive(val);
    }

    function navigateActive(url) {
        if (!activeTabId) createTab(url);
        else navigateTab(activeTabId, url, true);
    }

    function navigateTab(tabId, url, pushHistory = true) {
        const tab = tabs.find(t => t.id === tabId);
        if (!tab) return;
        tab.status = 'Fetching ' + url + ' ...';
        if (tab.id === activeTabId) {
            document.getElementById('status-left').textContent = tab.status;
        }
        pywebview.api.fetch_page(tabId, url, pushHistory);
    }

    function tabBack() {
        const tab = getActiveTab();
        if (tab && tab.historyIndex > 0) {
            tab.historyIndex--;
            const targetUrl = tab.history[tab.historyIndex];
            navigateTab(tab.id, targetUrl, false);
        }
    }

    function tabForward() {
        const tab = getActiveTab();
        if (tab && tab.historyIndex < tab.history.length - 1) {
            tab.historyIndex++;
            const targetUrl = tab.history[tab.historyIndex];
            navigateTab(tab.id, targetUrl, false);
        }
    }

    function tabReload() {
        const tab = getActiveTab();
        if (tab && tab.url) {
            navigateTab(tab.id, tab.url, false);
        }
    }

    async function toggleCurrentBookmark() {
        const tab = getActiveTab();
        if (!tab || !tab.url) return;
        cachedState = await pywebview.api.toggle_bookmark(tab.url);
        updateStarButton(tab.url);
        renderBookmarksBar();
    }

    function applyUpdate(msg) {
        if (msg.open_add_node) {
            openAddNodeModal();
        }
        if (msg.state) {
            cachedState = msg.state;
            const defNode = cachedState.default_node;
            const nodePill = document.getElementById('node-pill');
            if (defNode && cachedState.nodes[defNode]) {
                const n = cachedState.nodes[defNode];
                nodePill.textContent = `${defNode} (${n.user}/${n.repo})`;
            } else {
                nodePill.textContent = 'No Node (Click to Setup)';
            }
            renderBookmarksBar();
            const activeTab = getActiveTab();
            if (activeTab) updateStarButton(activeTab.url);
        }
        if (msg.tab_id) {
            const tab = tabs.find(t => t.id === msg.tab_id);
            if (!tab) return;
            if (msg.title) tab.title = msg.title;
            if (msg.url) {
                tab.url = msg.url;
                if (msg.push_history) {
                    tab.history = tab.history.slice(0, tab.historyIndex + 1);
                    if (tab.history[tab.history.length - 1] !== msg.url) {
                        tab.history.push(msg.url);
                        tab.historyIndex = tab.history.length - 1;
                    }
                }
            }
            if (msg.status) tab.status = msg.status;
            if (msg.html !== undefined) {
                const frame = document.getElementById('frame_' + tab.id);
                if (frame) frame.srcdoc = msg.html;
            }
            if (tab.id === activeTabId) {
                document.getElementById('addr').value = tab.url;
                document.getElementById('status-left').textContent = tab.status;
                document.title = tab.title + ' - RSSTRP Browser';
                updateNavButtons(tab);
                updateStarButton(tab.url);
            }
            renderTabStrip();
        }
    }

    setInterval(async () => {
        if (!window.pywebview || !window.pywebview.api) return;
        try {
            const items = await pywebview.api.poll_updates();
            if (Array.isArray(items)) {
                for (const item of items) applyUpdate(item);
            }
        } catch (e) {}
    }, 50);

    window.addEventListener('message', async (event) => {
        if (event.data && event.data.type === 'rsstrp-link') {
            const activeTab = getActiveTab();
            const currentUrl = activeTab ? activeTab.url : '';
            const resolved = await pywebview.api.resolve_link(currentUrl, event.data.href);
            if (resolved.external) {
                pywebview.api.open_external(resolved.url);
            } else if (event.data.newTab) {
                createTab(resolved.url);
            } else {
                navigateActive(resolved.url);
            }
        }
    });

    document.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key.toLowerCase() === 't') {
            e.preventDefault();
            createTab('welcome.tar.go');
        } else if (e.ctrlKey && e.key.toLowerCase() === 'w') {
            e.preventDefault();
            if (activeTabId) closeTab(activeTabId);
        } else if (e.ctrlKey && e.key.toLowerCase() === 'l') {
            e.preventDefault();
            const addr = document.getElementById('addr');
            addr.focus();
            addr.select();
        } else if (e.ctrlKey && e.key.toLowerCase() === 'r') {
            e.preventDefault();
            tabReload();
        } else if (e.ctrlKey && e.key.toLowerCase() === 'h') {
            e.preventDefault();
            openHistoryModal();
        } else if (e.altKey && e.key === 'ArrowLeft') {
            e.preventDefault();
            tabBack();
        } else if (e.altKey && e.key === 'ArrowRight') {
            e.preventDefault();
            tabForward();
        }
    });

    function toggleMenu(e) {
        e.stopPropagation();
        document.getElementById('menu-dropdown').classList.toggle('open');
    }
    document.addEventListener('click', () => {
        document.getElementById('menu-dropdown').classList.remove('open');
    });

    function openModal(title, bodyHtml) {
        document.getElementById('modal-title').textContent = title;
        document.getElementById('modal-body').innerHTML = bodyHtml;
        document.getElementById('modal-overlay').classList.add('open');
    }
    function closeModal() {
        document.getElementById('modal-overlay').classList.remove('open');
    }

    function openAddNodeModal() {
        openModal('Add GitHub Node', `
            <div class="field"><label>Node Name</label><input id="n-name" value="mynet"></div>
            <div class="field"><label>GitHub Username</label><input id="n-user" placeholder="octocat"></div>
            <div class="field"><label>Repository Name</label><input id="n-repo" placeholder="rsstrp-sites"></div>
            <div class="field"><label>Branch</label><input id="n-branch" value="main"></div>
            <div class="modal-actions">
                <button class="modal-btn" onclick="closeModal()">Cancel</button>
                <button class="modal-btn primary" onclick="submitNode()">Save & Connect</button>
            </div>
        `);
    }

    async function submitNode() {
        const name = document.getElementById('n-name').value.trim();
        const user = document.getElementById('n-user').value.trim();
        const repo = document.getElementById('n-repo').value.trim();
        const branch = document.getElementById('n-branch').value.trim() || 'main';
        if (name && user && repo) {
            closeModal();
            cachedState = await pywebview.api.add_node(name, user, repo, branch);
            applyUpdate({ state: cachedState });
            navigateActive('welcome.tar.go');
        }
    }

    function openNodesModal() {
        const nodes = cachedState.nodes || {};
        const defNode = cachedState.default_node;
        const keys = Object.keys(nodes);
        if (!keys.length) {
            openModal('GitHub Nodes', '<p style="color:#9aa0a6;font-size:13px;">No nodes configured yet.</p><div class="modal-actions"><button class="modal-btn primary" onclick="openAddNodeModal()">Add Node</button></div>');
            return;
        }
        let rows = keys.map(k => {
            const info = nodes[k];
            const active = k === defNode ? ' <span style="color:#81c995;">(Active)</span>' : '';
            return `<div class="list-item" onclick="selectNode('${k}')">
                <div><strong>${escapeHtml(k)}</strong>${active}<br><span style="color:#9aa0a6;">github.com/${escapeHtml(info.user)}/${escapeHtml(info.repo)} (${escapeHtml(info.branch || 'main')})</span></div>
            </div>`;
        }).join('');
        openModal('Select Active GitHub Node', `<div class="list-scroll">${rows}</div><div class="modal-actions"><button class="modal-btn" onclick="openAddNodeModal()">+ Add New</button><button class="modal-btn" onclick="closeModal()">Close</button></div>`);
    }

    async function selectNode(name) {
        closeModal();
        cachedState = await pywebview.api.set_default_node(name);
        applyUpdate({ state: cachedState });
        navigateActive('welcome.tar.go');
    }

    function openBookmarksModal() {
        const bms = cachedState.bookmarks || [];
        if (!bms.length) {
            openModal('Bookmarks', '<p style="color:#9aa0a6;font-size:13px;">No bookmarks yet. Click &#9734; in the address bar to save a page.</p><div class="modal-actions"><button class="modal-btn" onclick="closeModal()">Close</button></div>');
            return;
        }
        let rows = bms.map(b => `<div class="list-item" onclick="navigateActive('${b}'); closeModal();">${escapeHtml(b)}</div>`).join('');
        openModal('Bookmarks', `<div class="list-scroll">${rows}</div><div class="modal-actions"><button class="modal-btn" onclick="closeModal()">Close</button></div>`);
    }

    function openHistoryModal() {
        const hist = (cachedState.history || []).slice(0, 30);
        if (!hist.length) {
            openModal('History', '<p style="color:#9aa0a6;font-size:13px;">No browsing history yet.</p><div class="modal-actions"><button class="modal-btn" onclick="closeModal()">Close</button></div>');
            return;
        }
        let rows = hist.map(h => `<div class="list-item" onclick="navigateActive('${h}'); closeModal();">${escapeHtml(h)}</div>`).join('');
        openModal('History', `<div class="list-scroll">${rows}</div><div class="modal-actions"><button class="modal-btn" onclick="closeModal()">Close</button></div>`);
    }

    function openAboutModal() {
        openModal('About RSSTRP Browser', `
            <p style="font-size:13px;line-height:1.6;color:#bdc1c6;">
                <strong>RSSTRP Browser v4.1</strong><br>
                Remote Secure Send Transfer Receive Protocol<br><br>
                Full-screen Chrome-style browser for HTML5, CSS3, JavaScript, online CDNs, and Markdown hosted on GitHub repositories.<br><br>
                Shortcuts: <code>Ctrl+T</code> New Tab &bull; <code>Ctrl+W</code> Close Tab &bull; <code>Ctrl+L</code> Address Bar &bull; <code>Ctrl+R</code> Reload
            </p>
            <div class="modal-actions"><button class="modal-btn primary" onclick="closeModal()">Done</button></div>
        `);
    }

    function escapeHtml(str) {
        return String(str).replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
    }

    window.addEventListener('pywebviewready', async () => {
        cachedState = await pywebview.api.get_state();
        applyUpdate({ state: cachedState });
        if (!cachedState.default_node) {
            createTab('');
            openAddNodeModal();
        } else {
            createTab('welcome.tar.go');
        }
    });
</script>
</body>
</html>
"""

# ── Thread-Safe Python Backend API ──────────────────────────────────

class RSSTRPApi:
    def __init__(self):
        self.config = load_config()
        self._ui_queue = queue.Queue()

    def _push_ui(self, **kwargs):
        self._ui_queue.put(kwargs)

    def poll_updates(self):
        items = []
        while True:
            try:
                items.append(self._ui_queue.get_nowait())
            except queue.Empty:
                break
        return items

    def get_state(self):
        return self.config

    def add_node(self, name, user, repo, branch="main"):
        self.config["nodes"][name] = {"user": user, "repo": repo, "branch": branch}
        self.config["default_node"] = name
        save_config(self.config)
        return self.config

    def set_default_node(self, name):
        if name in self.config.get("nodes", {}):
            self.config["default_node"] = name
            save_config(self.config)
        return self.config

    def toggle_bookmark(self, url):
        bms = self.config.setdefault("bookmarks", [])
        if url in bms:
            bms.remove(url)
        else:
            bms.insert(0, url)
        save_config(self.config)
        return self.config

    def open_external(self, url):
        webbrowser.open(url)

    def resolve_link(self, current_url, href):
        if href.startswith("rsstrp://"):
            return {"external": False, "url": href}
        if href.startswith(("http://", "https://")):
            return {"external": True, "url": href}
        site, page = parse_rsstrp(current_url) if current_url else ("welcome.tar.go", "index.md")
        current_dir = os.path.dirname(page)
        joined = urllib.parse.urljoin(f"{current_dir}/" if current_dir else "", href).lstrip("/")
        return {"external": False, "url": f"rsstrp://{site}/{joined}"}

    def fetch_page(self, tab_id, url, push_history=True):
        site, page = parse_rsstrp(url)
        node = self.config.get("default_node")
        if not node or node not in self.config.get("nodes", {}):
            self._push_ui(open_add_node=True)
            return

        node_info = self.config["nodes"][node]
        user = node_info["user"]
        repo = node_info["repo"]
        branch = node_info.get("branch", "main")
        base_url = RAW_BASE.format(user=user, repo=repo, branch=branch, site=site)

        def worker():
            content, status, resolved_file, raw_url = resolve_github_page(base_url, page)
            final_url = f"rsstrp://{site}/{resolved_file}"

            if status == 200 and content is not None:
                hist = self.config.setdefault("history", [])
                if final_url in hist:
                    hist.remove(final_url)
                hist.insert(0, final_url)
                self.config["history"] = hist[:50]
                save_config(self.config)

                rendered_html = self.build_page_html(content, resolved_file, base_url)
                self._push_ui(
                    tab_id=tab_id,
                    title=f"{resolved_file} ({site})",
                    url=final_url,
                    push_history=push_history,
                    status=f"Loaded {final_url}  |  github.com/{user}/{repo} ({branch})",
                    html=rendered_html
                )
            elif status == 404:
                err_html = self.build_error_html(
                    f"404: File not found\n\n"
                    f"Requested: {final_url}\n"
                    f"GitHub URL: {raw_url}\n\n"
                    f"Make sure the file exists inside sites/{site}/ in your repository."
                )
                self._push_ui(
                    tab_id=tab_id,
                    title=f"404 - {site}",
                    url=final_url,
                    push_history=push_history,
                    status="404 Not Found",
                    html=err_html
                )
            else:
                err_html = self.build_error_html(f"Failed to load\n\n{content or 'Unknown error'}")
                self._push_ui(
                    tab_id=tab_id,
                    title="Error",
                    url=final_url,
                    push_history=push_history,
                    status="Error loading page",
                    html=err_html
                )

        threading.Thread(target=worker, daemon=True).start()

    def build_page_html(self, content, filename, base_url):
        lower_name = filename.lower()
        stripped = content.lstrip().lower()

        is_html = (
            lower_name.endswith((".html", ".htm"))
            or stripped.startswith("<!doctype")
            or stripped.startswith("<html")
            or "<script" in stripped
            or "<style" in stripped
        )

        if is_html:
            if "<head>" in content.lower():
                idx = content.lower().find("<head>") + 6
                final_html = content[:idx] + f'\n<base href="{base_url}">\n' + content[idx:]
            else:
                final_html = (
                    f'<!DOCTYPE html><html><head><meta charset="utf-8">'
                    f'<base href="{base_url}"></head><body>{content}</body></html>'
                )
            final_html += LINK_INTERCEPTOR_JS
        else:
            # Normalize the browser's supported shorthand/malformed link format
            # before passing the document to Python-Markdown. Standard Markdown
            # links continue to work normally.
            content = normalize_markdown_links(content)
            html_body = markdown.markdown(
                content,
                extensions=["fenced_code", "tables", "nl2br", "sane_lists"]
            )
            final_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <base href="{base_url}">
    {GITHUB_DARK_CSS}
</head>
<body>
    {html_body}
    {LINK_INTERCEPTOR_JS}
</body>
</html>"""
        return final_html

    def build_error_html(self, msg):
        escaped = html.escape(msg).replace("\n", "<br>")
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    {GITHUB_DARK_CSS}
</head>
<body>
    <div class="error-box">
        <h2>&#10007; Error</h2>
        <p>{escaped}</p>
    </div>
</body>
</html>"""

# ── Main ────────────────────────────────────────────────────────────

def main():
    api = RSSTRPApi()
    webview.create_window(
        "RSSTRP Browser",
        html=SHELL_HTML,
        maximized=True,
        background_color="#202124",
        js_api=api
    )
    webview.start()

if __name__ == "__main__":
    main()