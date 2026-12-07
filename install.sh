#!/usr/bin/env bash
set -euo pipefail

SOURCE_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
APP_DIR="$(cd "$(dirname "$SOURCE_PATH")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_DIR"

chmod +x "$APP_DIR/slax" "$APP_DIR/server.py"
ln -sf "$APP_DIR/slax" "$BIN_DIR/slax"

cat <<'EOF' > "$ICON_DIR/slax.svg"
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <rect width="512" height="512" rx="64" fill="#000000"/>
  <path fill="#9ac61e" d="M378.625,209.465c-6.531-38.344-13.672-80-15.844-91.844c-5.313-28.906-43.375-45.063-71.656-24.234c-14.828,10.938-28.094,11.719-35.125,11.719s-14.828,1.563-35.125-11.719c-29.391-19.219-66.344-4.672-71.656,24.234c-2.172,11.844-9.313,53.5-15.844,91.844C53.906,219.418,0,238.778,0,261.012c0,32.438,114.625,58.719,256,58.719c141.391,0,256-26.281,256-58.719C512,238.778,458.094,219.418,378.625,209.465z"/>
  <path fill="#9ac61e" d="M109.125,330.45l7.547,86.515c39.563,6.719,79.734,10.219,119.703,11.078L256,401.278l19.625,26.765c39.969-0.859,80.141-4.359,119.703-11.078l7.547-86.515c-48.375,9.359-97.906,13.5-146.875,13.5C207.016,343.95,157.516,339.809,109.125,330.45z M186.688,401.997c-33.469-1.578-35.563-41.766-35.563-41.766l75.125,14.672C226.25,374.903,220.156,403.59,186.688,401.997z M360.875,360.231c0,0-2.094,40.188-35.563,41.766c-33.469,1.594-39.563-27.094-39.563-27.094L360.875,360.231z"/>
</svg>
EOF

cat <<EOF > "$APPS_DIR/slax.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=Slax
GenericName=Data Chain, Notes & Schedule
Comment=Local SQLite Workspace Desktop App
Exec=$BIN_DIR/slax
Icon=slax
Terminal=false
Categories=Utility;Development;Office;
Keywords=slax;workspace;sqlite;notes;schedule;chain;
StartupNotify=true
EOF

chmod +x "$APPS_DIR/slax.desktop"
update-desktop-database "$APPS_DIR" 2>/dev/null || true

echo "Slax installed!"
echo "Run 'slax' from terminal or launch 'Slax' from your application menu."
