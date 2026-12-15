# RSSTRP Browser

**A GitHub-hosted web network with its own address scheme, browser, and private-node architecture.**

RSSTRP (Remote Secure Send Transfer Receive Protocol) is a browser-based way to publish and visit sites stored in GitHub repositories. It uses addresses such as `rsstrp://example.tar.go/about` and maps them to files in a configured GitHub node.

RSSTRP is designed to support both public sites and private, encrypted nodes. The browser provides a familiar multi-tab interface while GitHub supplies repository hosting, version history, and access control.

> **Project status:** The current browser implementation supports public GitHub nodes, HTML, CSS, JavaScript, Markdown, and ordinary web assets. The encrypted private-node system described below is under development and should not be considered available in a release until implementation and security review are complete.

---

## What RSSTRP provides

- **A dedicated address scheme:** Navigate to `rsstrp://site.tar.go/page`.
- **GitHub-backed hosting:** Store site files in a repository instead of operating a separate web server.
- **A desktop browser:** A tabbed browser interface built with Python and WebView2 through PyWebView.
- **Web content support:** HTML, CSS, JavaScript, Markdown, images, fonts, JSON, and other static resources.
- **Multiple nodes:** Configure and switch between different GitHub repositories.
- **Git-based publishing:** Use normal commits, branches, and pull requests to manage site changes.
- **Offline-oriented design:** Private-node content is intended to be cached in encrypted form for later access.

## How addresses work

A typical RSSTRP address looks like:

```text
rsstrp://example.tar.go/about
```

The address identifies a site and a path inside the active node. For a public node configured with:

- GitHub owner: `octocat`
- Repository: `my-rsstrp-network`
- Branch: `main`

the page is resolved from the repository's site directory:

```text
https://raw.githubusercontent.com/octocat/my-rsstrp-network/main/sites/example.tar.go/about
```

When a path has no extension, the browser can try the exact path, then an HTML page, then a Markdown page. A site root resolves to its default index page.

## Public and private nodes

RSSTRP is intended to have two node modes.

### Public nodes

Public nodes use ordinary GitHub repository content. Anyone who can access the public repository can retrieve its published files.

### Private encrypted nodes

Private nodes are designed for content that should not be readable from the repository itself. The intended design includes:

- GitHub-authenticated access to private repositories.
- Read-only repository access for browsing.
- A user-supplied passphrase to unlock encrypted content.
- A separate encryption key for each node by default.
- Optional per-file encryption keys for more granular key management.
- Local decryption inside the client application.
- Encrypted manifests and encrypted resource objects.
- Multiple private nodes and multiple authorized users.
- Session-based unlocking, so the passphrase is not repeatedly requested while the application session remains active.
- Offline caching of encrypted data.
- Support for HTML, CSS, JavaScript, images, fonts, JSON, and other web resources after local decryption.

The planned cryptographic design uses authenticated encryption and a password-based key derivation function. Encryption keys and passphrases are not intended to be stored in the Git repository or exposed to site JavaScript.

GitHub authentication and content decryption are separate: repository access establishes permission to retrieve the encrypted files, while the passphrase-derived key unlocks their contents.

Private-node support is under development. Until it is released and documented as implemented, do not rely on the feature list above as a security guarantee.

### Important limits of revocation

Removing a user's GitHub access can prevent future retrievals from the private repository. It cannot erase content that the user has already downloaded, decrypted, copied, or captured. If previously authorized users must lose access to future versions, the node's encryption keys must be rotated and affected content re-encrypted.

## Browser capabilities

The desktop browser is intended to provide:

- Multiple tabs.
- Address bar navigation.
- Back, forward, and reload controls.
- Bookmarks and browsing history.
- Multiple configured GitHub nodes.
- Relative links between pages on an RSSTRP site.
- External HTTPS links opened outside the RSSTRP content view.
- HTML and Markdown rendering.
- Standard web styling and client-side scripts for supported content.

Web content is treated as remotely supplied content. The browser's bridge between page content and the desktop application must remain isolated and validated; site scripts should not receive GitHub credentials, encryption keys, or privileged application secrets.

## Repository layout

A public-node repository can use a structure similar to:

```text
my-rsstrp-network/
├── sites/
│   ├── welcome.tar.go/
│   │   ├── index.md
│   │   └── about.md
│   ├── example.tar.go/
│   │   ├── index.html
│   │   ├── styles.css
│   │   ├── app.js
│   │   └── assets/
│   │       └── logo.png
│   └── docs.tar.go/
│       └── index.md
└── README.md
```

A private encrypted node is intended to use a flat object store. Its manifest maps logical resource paths to opaque object identifiers, while the manifest and resource objects are encrypted. This prevents the repository layout from directly exposing the original site structure.

## Content formats

RSSTRP is not limited to Markdown. Its browser is designed to handle ordinary web content, including:

| Format | Intended use |
|---|---|
| HTML / HTM | Pages and application interfaces |
| CSS | Page styling |
| JavaScript | Client-side application behavior |
| Markdown | Documentation and text pages |
| PNG, JPEG, GIF, SVG, WebP | Images and graphics |
| WOFF / WOFF2 / TTF / OTF | Fonts |
| JSON | Structured data and configuration |
| Other static files | Supporting assets served to a page |

For HTML pages, relative resource paths are resolved against the page's site location. External resources can use HTTPS URLs and may depend on network availability.

## GitHub as the hosting layer

RSSTRP uses GitHub repositories as content storage rather than requiring every node owner to operate a dedicated hosting server.

| GitHub feature | Role in RSSTRP |
|---|---|
| Repositories | Store node content |
| Branches | Separate versions or publishing channels |
| Commits | Publish updates and preserve history |
| Pull requests | Review and propose content changes |
| Repository permissions | Control access to private repositories |
| Raw file delivery / authenticated API | Retrieve repository content |

GitHub is the hosting and access-control layer, not the encryption system. Private-node confidentiality depends on client-side encryption and correct key handling.

## License

This project is distributed under the license included in this repository. See [LICENSE](LICENSE) for the applicable terms.
