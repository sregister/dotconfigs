# Ctrl+F workspace switcher for local Rex Rune (Linux/Wayland)

`~/.config/rex/init.lua` is a symlink to `~/system-quirks/rex-sessionizer/init.lua`. This directory is live, not a backup. There was no previous Rex Lua config. The original Bash Ctrl+F binding, tmux config and tmux-sessionizer are unchanged.

## Use

- **Ctrl+F** anywhere Rune handles terminal shortcuts: fuzzy search existing sessions and project directories together. Type a few letters, use the arrows, then **Enter**. **Esc** cancels. The picker closes after 23 seconds to stay within Rex's action timeout.
- `here` is the current session, `open` switches to a live session with its tabs intact, and `new` creates a session with an interactive shell in that directory. The old session stays running. No agent is launched automatically.
- **Ctrl+Alt+F** sends one literal Ctrl+F to the foreground application (e.g. Vim page forward). At a Bash prompt the old Ctrl+F binding still runs tmux-sessionizer. **Ctrl+Shift+F** remains Rune scrollback search. Ctrl+A is untouched.
- Prefer a tmux prefix instead? Replace both `rex.bind` lines with `rex.bind('ctrl+a>f', 'workspace_picker')` and `rex.bind('ctrl+a>ctrl+a', 'pane.send_key', {key = 'ctrl+a'})`. Then reload. That makes single Ctrl+A a prefix instead of beginning-of-line, and Ctrl+F returns to the underlying application.

## How it works

The Rex action runs `picker.py` locally using `rex.exec`. Fuzzel's `match-mode=fzf` gives fuzzy matching rather than Rune 0.18.0's substring filter. `fuzzel.ini` is dedicated to this picker; no desktop launcher settings changed. Only a numeric index selects a row. The helper returns a session ID and `rex.client.queue('session.select', ...)` tells the requesting Rune client to switch. No hardcoded client label, Remote Control, or script-prompt permission needed.

`ROOTS` in `picker.py` mirrors tmux-sessionizer: direct child directories of `~`, `~/scott/repos`, `~/repos`, `~/servers`, `~/repos/dotconfigs`. Missing roots and symlink entries are skipped. Real paths are deduplicated. Pre-existing sessions are listed even if their project is unknown; the first terminal's child cwd provides a best-effort exact match, not its title. An unrelated same-named session won't be reused. After selection the map is saved by path and session ID in `${XDG_STATE_HOME:-~/.local/state}/rex-sessionizer/workspaces.json`. Renaming a session doesn't break this link. Closed IDs are dropped on the next successful selection. To forget assignments, move that file aside while the picker is closed; this doesn't kill sessions.

## Check and maintain

```bash
cd ~/system-quirks/rex-sessionizer
rex config check
rex keymap
fuzzel --check-config --config "$PWD/fuzzel.ini"
env -u REX_BLOCK python3 -B test_picker.py 2>/dev/null  # disposable Rex server; omit redirection for logs
```

After Lua edits: `rex config check && rex config reload`. Python and Fuzzel edits apply the next time the picker opens. Requires `/usr/bin/{rex,python3,fuzzel}`, a local Rex server with the current Wayland display and user runtime directory, and a Rune client that supports custom actions. Test using the actual shortcut, not `rex do workspace_picker` (CLI-originated client actions can require Remote Control). If Rune does not pick up the reload, check its shortcut overrides and reconnect the client. Don't stop the server.

## Rollback

If the config is still just this link, unlink it and reload. This preserves all sessions, the code here, and the state file.

```bash
if [ "$(readlink ~/.config/rex/init.lua)" = "$HOME/system-quirks/rex-sessionizer/init.lua" ]; then
  unlink ~/.config/rex/init.lua && rex config reload
fi
```
