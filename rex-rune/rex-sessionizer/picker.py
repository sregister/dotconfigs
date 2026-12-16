"""Print the Rex session ID selected by the local Wayland user, or nothing on Esc."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

HOME = Path.home()
ROOTS = [HOME / name for name in ('', 'scott/repos', 'repos', 'servers', 'repos/dotconfigs')]
STATE = Path(os.getenv('XDG_STATE_HOME') or HOME / '.local/state') / 'rex-sessionizer'
REX = ['/usr/bin/rex', '--autostart=false']
FIRST_CWD = '''
local v = rex.call('session.view', {session_id=rex.session_id})
local block = v.windows[1].layers[1].blocks[1]
local p = rex.block.call('com.superlogical.terminal', 'process', {block_id=block.block_id})
return {cwd=p and p.child and p.child.cwd}
'''


def rex(*args):
    return json.loads(subprocess.check_output([*REX, *args, '--json'], timeout=3))


def directories():
    paths = set()
    for root in ROOTS:
        try:
            for path in root.iterdir():
                if path.is_dir() and not path.is_symlink():
                    paths.add(str(path.resolve()))
        except (FileNotFoundError, PermissionError):
            continue
    return sorted(paths, key=str.casefold)


def inventory():
    sessions = {s['session_id']: s['label'] for s in rex('ls')['sessions']}
    paths = directories()
    db = STATE / 'workspaces.json'
    saved = json.loads(db.read_text()) if db.exists() else {}
    links = {p: sid for p, sid in saved.items() if sid in sessions}
    # Adopt existing workspaces by exact directory, never just a shared basename.
    for sid in sessions:
        if sid in links.values():
            continue
        try:
            cwd = rex('do', '-s', sid, '-e', FIRST_CWD).get('cwd')
        except (subprocess.SubprocessError, ValueError):
            continue  # Empty, closing or non-terminal session; still selectable.
        if cwd in paths:
            links.setdefault(cwd, sid)
    return sessions, paths, links


def rows(current, sessions, paths, links):
    by_id = {v: k for k, v in links.items()}
    for sid, title in sessions.items():
        prefix = 'here' if sid == current else 'open'
        yield (f'{prefix}   {title}', by_id.get(sid), sid)
    for path in paths:
        if path not in links:
            yield (f'new    {Path(path).name}', path, None)


def display(row):
    title, path, _ = row
    text = title + ('    ' + path.replace(str(HOME) + '/', '~/', 1) if path else '')
    return ''.join(c if c.isprintable() else '?' for c in text)


def choose(options):
    result = subprocess.run(['/usr/bin/fuzzel', '--dmenu', '--index', '--only-match',
                             '--prompt=Rex > ', '--config', str(Path(__file__).with_name('fuzzel.ini'))],
                            input=''.join(display(row) + '\n' for row in options),
                            text=True, stdout=subprocess.PIPE, timeout=23)
    if result.returncode == 2 or not result.stdout.strip() and result.returncode == 0:
        return None
    result.check_returncode()
    index = int(result.stdout)
    if not 0 <= index < len(options):
        raise ValueError('Invalid picker selection')
    return options[index]


def resolve(row):
    _, path, sid = row
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        sessions, _, links = inventory()  # Another picker may have created it.
        if sid and sid not in sessions:
            raise ValueError('Session closed; reopen the picker.')
        if not sid:
            sid = links.get(path)
            if not sid:
                directory = Path(path)
                if not directory.is_dir() or str(directory.resolve()) != path:
                    raise ValueError('Project directory changed; reopen the picker.')
                label = directory.name
                if label in sessions.values():
                    label = f'{directory.parent.name}/{label}'
                if label.startswith('-'):
                    label = 'project-' + label
                sid = rex('new', '-c', path, label[:128])['session_id']
                links[path] = sid
        temp = STATE / 'workspaces.tmp'
        temp.write_text(json.dumps(links, indent=2, sort_keys=True) + '\n')
        temp.replace(STATE / 'workspaces.json')
        return sid


def main(current):
    data = inventory()
    if current not in data[0]:
        raise ValueError('Current session not found on the local Rex server.')
    selection = choose(list(rows(current, *data)))
    if selection:
        print(resolve(selection))


if __name__ == '__main__':
    try:
        main(sys.argv[1])
    except subprocess.TimeoutExpired:
        sys.exit('Workspace picker timed out; press Ctrl+F to reopen.')
    except (OSError, ValueError, subprocess.CalledProcessError) as err:
        sys.exit(str(err))
