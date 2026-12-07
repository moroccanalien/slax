# Slax

A fast, zero-bloat local desktop workspace for Linux. It bundles a visual node graph (**Data Chain**), a searchable **Notes** board, and a chronological **Schedule & Timeline** into one native window—backed directly by local **SQLite** databases on your machine.

No cloud accounts, no subscriptions, no Electron overhead, and no browser tabs cluttering your workflow.

---

## What's Inside

* **Data Chain:** An interactive canvas where you can drop nodes, connect them with directional links, drag them into whatever layout makes sense, and inspect/edit details on the fly.
* **Notes:** A straightforward Markdown-friendly plain-text scratchpad with instant filtering and timestamps.
* **Schedule & Timeline:** Switch between a grouped vertical timeline and a compact schedule table, filter by status (`Planned`, `In Progress`, `Done`), and cycle statuses with one click.
* **Isolated Workspaces:** Every workspace lives in its own `.db` file under `~/.local/share/slax/workspaces/`. Keep client work, kernel/system notes, and personal tasks completely separate, and switch between them from the top bar or the CLI.
* **JSON Import & Export:** Every module supports exporting and importing clean `.json` snapshots whenever you want to move data around.

---

## Requirements (Debian / Ubuntu / Kali)

Slax runs on Python 3, GTK 3, WebKit2GTK, and SQLite—all available straight from `apt`:

```bash
sudo apt update && sudo apt install -y \
  python3 \
  python3-gi \
  python3-gi-cairo \
  gir1.2-gtk-3.0 \
  gir1.2-webkit2-4.1 \
  sqlite3
```

*(If you are on an older Debian release where `gir1.2-webkit2-4.1` isn't packaged yet, install `gir1.2-webkit2-4.0` instead—`slax` automatically detects whichever version you have.)*

---

## Installation

Clone the repository and run the installer script:

```bash
git clone https://github.com/moroccanalien/slax.git
cd slax
chmod +x install.sh
./install.sh
```

What `install.sh` sets up:
1. Symlinks `slax` into `~/.local/bin/slax`.
2. Installs the `#9ac61e` vector icon into `~/.local/share/icons/hicolor/scalable/apps/slax.svg`.
3. Registers `slax.desktop` so **Slax** shows up in your desktop application menu.

*(Make sure `~/.local/bin` is in your `PATH` if you want to launch `slax` from any terminal directory.)*

---

## Usage

### Desktop Window
Launch from your application menu or run:

```bash
slax
```

Open straight into a specific workspace:

```bash
slax open client-alpha
```

When you launch Slax, it spins up a local loopback HTTP/SQLite bridge on an ephemeral port and shuts it down automatically the moment you close the window.

### Terminal Commands

You don't have to open the GUI just to check or back up your data:

```bash
# List all workspaces and see node/note/schedule counts
slax list

# Create a new isolated SQLite workspace
slax create "Client Alpha" "API architecture and sprint milestones"

# Take a hot SQLite backup (saved to ~/.local/share/slax/backups/)
slax backup client-alpha

# Drop straight into an interactive sqlite3 shell for a workspace
slax shell client-alpha
```

---

## Project Structure

```text
slax/
├── slax          # GTK3 + WebKit2GTK desktop launcher & CLI tool
├── server.py     # Local HTTP + SQLite persistence layer (Python stdlib)
├── index.html    # Single-file UI (Data Chain canvas, Notes, Schedule, Workspaces)
└── install.sh    # User-level installer for CLI symlink, icon, and .desktop entry
```

---

## Where Your Data Lives

All databases stay locally in your XDG data directory:

```text
~/.local/share/slax/
├── workspaces/
│   ├── default.db
│   └── <workspace-slug>.db
└── backups/
    └── <workspace-slug>-YYYYMMDD-HHMMSS.db
```

Because each workspace is a standard SQLite database in WAL mode, you can query it with `sqlite3`, script against it, or back it up with standard Unix tools.
