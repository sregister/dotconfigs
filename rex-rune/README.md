# Rex Rune (Linux)

`workspace.preferences.json` is a snapshot of Rune preferences, not a live workspace file. It excludes hosts, last host, session IDs and SSH settings. `rex-sessionizer/` is a snapshot of the Ctrl+F picker, including the Lua config behind `~/.config/rex/init.lua`.

## Restore

Run from this directory. Start Rune once to create the local workspace, then quit Rune before merging. This preserves local connections and saves a backup.

```bash
(
  set -eu
  file="${XDG_CONFIG_HOME:-$HOME/.config}/rex-rune/workspace.json"
  cp -p "$file" "$file.bak-$(date +%Y%m%d-%H%M%S)"
  tmp=$(mktemp "$file.XXXXXX")
  jq -s '.[0] * .[1]' "$file" workspace.preferences.json > "$tmp"
  mv "$tmp" "$file"
)
```

For the picker on a fresh machine with Rex, Python 3 and Fuzzel installed:

```bash
(
  set -eu
  mkdir -p ~/system-quirks ~/.config/rex
  test ! -e ~/system-quirks/rex-sessionizer
  cp -r rex-sessionizer ~/system-quirks/
  ln -s ~/system-quirks/rex-sessionizer/init.lua ~/.config/rex/init.lua
  rex config check && rex config reload
)
```

If you already have an `init.lua`, merge the action and bindings instead. See [picker notes](rex-sessionizer/README.md) for shortcuts, testing and rollback.
