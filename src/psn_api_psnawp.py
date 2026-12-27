#!/usr/bin/env python3
"""Optional PSNAWP integration; never logs credentials or provider exceptions."""
import json
import os
import sys
import sysconfig


def fetch_status(token, api_factory=None):
    if api_factory is None:
        # A private complete dependency target must not mix with system/user packages.
        dependency_dir = os.path.join(os.path.expanduser('~'), '.local', 'share', 'ipad-dashboard', 'psn-deps')
        if os.path.isdir(dependency_dir):
            stdlib = sysconfig.get_path('stdlib')
            libdynload = os.path.join(stdlib, 'lib-dynload')
            sys.path[:] = [dependency_dir, stdlib, libdynload]
        else:
            raise ImportError('PSN dependencies not installed')
        from psnawp_api import PSNAWP
        api_factory = PSNAWP
    api = api_factory(token)
    account_id = api.me().account_id
    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError('Invalid account')
    presence = api.user(account_id=account_id).get_presence()
    if not isinstance(presence, dict) or not isinstance(presence.get('basicPresence'), dict):
        raise ValueError('Invalid presence')
    basic = presence['basicPresence']
    platform = basic.get('primaryPlatformInfo')
    if platform is None:
        if not basic:
            raise ValueError('Invalid presence')
        return {'status': 'unknown'}
    if not isinstance(platform, dict):
        raise ValueError('Invalid platform')
    state = platform.get('onlineStatus')
    if state == 'offline':
        return {'status': 'offline'}
    if state != 'online':
        return {'status': 'unknown'}
    games = basic.get('gameTitleInfoList', [])
    if not isinstance(games, list):
        raise ValueError('Invalid games')
    if platform.get('platform') == 'PS5' and games:
        if not isinstance(games[0], dict):
            raise ValueError('Invalid game')
        game = games[0].get('titleName')
        if not isinstance(game, str) or not game.strip() or len(game) > 200:
            raise ValueError('Invalid title')
        if token in game:
            raise ValueError('Invalid title')
        return {'status': 'playing', 'game': game.strip()}
    return {'status': 'online'}


def credential_path():
    return os.path.join(os.path.expanduser('~'), '.config', 'ipad-dashboard', 'psn.json')


def configure(token, target, validator=None):
    """Validate before creating a new credential file; never replace one."""
    import stat
    target = os.path.abspath(os.fspath(target))
    try:
        if not isinstance(token, str) or not token.strip() or os.path.lexists(target):
            return False
        root = os.path.realpath(os.path.dirname(__file__))
        if os.path.commonpath((root, os.path.realpath(target))) == root:
            return False
        status = (validator or fetch_status)(token)
        if not isinstance(status, dict) or status.get('status') not in ('playing', 'online', 'offline', 'unknown'):
            return False
        parent = os.path.dirname(target)
        os.makedirs(parent, mode=0o700, exist_ok=True)
        if os.path.islink(parent) or not stat.S_ISDIR(os.stat(parent).st_mode):
            return False
        # Do not accept an unsafe credential directory.
        if os.stat(parent).st_uid != os.getuid() or os.stat(parent).st_mode & 0o077:
            return False
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            json.dump({'npsso_token': token}, out)
        return True
    except Exception:
        return False


def main():
    import getpass
    import warnings
    import subprocess
    if len(sys.argv) == 2 and sys.argv[1] == '--worker':
        try:
            token = sys.stdin.read(4096)
            result = fetch_status(token)
            print(json.dumps(result))
            return 0
        except Exception:
            return 1
    if len(sys.argv) != 1:
        print('No arguments are accepted.', file=sys.stderr)
        return 2
    if sys.version_info < (3, 11):
        print('Optional PSN requires Python 3.11 or newer.', file=sys.stderr)
        return 1
    if not sys.stdin.isatty():
        print('PSN setup requires an interactive terminal.', file=sys.stderr)
        return 1
    target = credential_path()
    if os.path.lexists(target):
        print('PSN credential already exists; unchanged.', file=sys.stderr)
        return 1
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', getpass.GetPassWarning)
            token = getpass.getpass('NPSSO (hidden): ').strip()
        if not token:
            raise ValueError()
        # The child bounds total time including authentication, rate limits and DNS.
        def validate(value):
            child = subprocess.run([sys.executable, __file__, '--worker'], input=value,
                                   text=True, capture_output=True, timeout=30)
            if child.returncode:
                raise ValueError()
            return json.loads(child.stdout)
        if configure(token, target, validator=validate):
            print('PSN authentication verified; credential saved privately.')
            return 0
    except Exception:
        pass
    print('PSN setup failed; credentials were not saved.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
