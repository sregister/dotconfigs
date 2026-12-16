"""Run against a disposable private Rex socket; never switch the live client."""
import os
from pathlib import Path
import subprocess
import tempfile
import time
from unittest.mock import patch

import picker as p


def check(tmp):
    p.STATE = tmp / 'state'
    p.ROOTS = [tmp / 'a', tmp / 'b']
    for root in p.ROOTS:
        (root / 'my project').mkdir(parents=True)
    endpoint = 'unix://' + str(tmp / 'test.sock')
    p.REX = ['/usr/bin/rex', '-S', endpoint, '--autostart=false']
    env = {k: v for k, v in os.environ.items() if not k.startswith('REX_')}
    server = subprocess.Popen(['/usr/bin/rex', 'server', 'run', '--listen', endpoint,
                               '--restore=false', '--state-dir', str(tmp / 'server'),
                               '--config', str(Path(__file__).with_name('init.lua'))], env=env)
    try:
        for _ in range(100):
            if (tmp / 'test.sock').exists():
                break
            time.sleep(.03)
        assert p.rex('ls')['sessions'] == []
        options = list(p.rows(None, *p.inventory()))
        assert len(options) == 2
        with patch('picker.subprocess.run', return_value=subprocess.CompletedProcess([], 2, '')):
            assert p.choose(options) is None
        with patch('picker.subprocess.run', return_value=subprocess.CompletedProcess([], 0, '1\n')):
            assert p.choose(options) == options[1]
        first = p.resolve(options[0])
        assert p.rex('do', '-s', first, '-e', p.FIRST_CWD)['cwd'] == options[0][1]
        subprocess.run([*p.REX, 'session', 'rename', first, 'agent-renamed'], check=True)
        assert p.resolve(options[0]) == first
        second = p.resolve(options[1])
        assert first != second
        assert p.resolve(options[1]) == second
        assert len(list(p.rows(first, *p.inventory()))) == 2
        subprocess.run([*p.REX, 'kill', first], check=True)
        assert p.resolve(options[0]) not in (first, second)
        assert len(p.inventory()[0]) == 2
        print('PASS: cancel, index, cwd, duplicate basenames, rename, reuse and stale session')
    finally:
        if server.poll() is None:
            server.terminate()
        server.wait(timeout=5)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        check(Path(d))
