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
        # PSNAWP 3.1.0 otherwise creates a new SQLite directory for every
        # process.  Use an in-memory SQLite limiter: the 60-second parent
        # cache bounds process creation, and each worker keeps its limiter
        # for all requests during its 30-second lifetime.
        import importlib.util
        if importlib.util.find_spec('psnawp_api.core') is not None:
            from psnawp_api.core import request_builder
            request_builder.get_temp_db_path = lambda: ':memory:'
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
    # A different primary device cannot establish PS5 presence.
    if platform.get('platform') != 'PS5':
        return {'status': 'unknown'}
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


def open_private_parent(target, create=False):
    """Open each directory without following links; reject untrusted parents."""
    import stat
    path = os.path.abspath(os.fspath(target))
    parts = path.split(os.sep)[1:-1]
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts:
            try:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                os.mkdir(part, 0o700, dir_fd=fd)
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
            info = os.fstat(fd)
            # Root-owned sticky directories such as /tmp are safe entry points;
            # the next component must still be owned by the user or root.
            if info.st_uid not in (0, os.getuid()) or (info.st_mode & 0o022 and not (info.st_uid == 0 and info.st_mode & stat.S_ISVTX)):
                raise PermissionError('Unsafe directory')
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError('Credential directory must be private')
        return fd
    except BaseException:
        os.close(fd)
        raise


def configure(token, target, validator=None):
    """Validate, stage durably, and publish without replacing anything."""
    import secrets
    target = os.path.abspath(os.fspath(target))
    stage = None
    parent_fd = None
    published = False
    try:
        if not isinstance(token, str) or not token.strip() or os.path.lexists(target):
            return False
        root = os.path.realpath(os.path.dirname(__file__))
        if os.path.commonpath((root, target)) == root:
            return False
        # Refuse unsafe existing ancestry before sending a credential anywhere.
        parent_fd = open_private_parent(target, create=True)
        status = (validator or fetch_status)(token)
        if not isinstance(status, dict) or status.get('status') not in ('playing', 'online', 'offline', 'unknown'):
            return False
        stage_name = '.' + os.path.basename(target) + '.stage-' + secrets.token_hex(16)
        fd = os.open(stage_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent_fd)
        stage = stage_name
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            json.dump({'npsso_token': token}, out)
            out.flush()
            os.fsync(out.fileno())
        os.fsync(parent_fd)
        os.link(stage, os.path.basename(target), src_dir_fd=parent_fd, dst_dir_fd=parent_fd, follow_symlinks=False)
        published = True
        os.fsync(parent_fd)
        return True
    except Exception:
        if stage is not None:
            try:
                directory = os.readlink('/proc/self/fd/' + str(parent_fd))
            except OSError:
                directory = os.path.dirname(target)
            print('PSN setup failed; retained staging file (possibly incomplete): ' + os.path.join(directory, stage), file=sys.stderr)
            if published:
                print('Credential was published but durability could not be confirmed: ' + os.path.join(directory, os.path.basename(target)), file=sys.stderr)
        return False
    finally:
        if parent_fd is not None:
            os.close(parent_fd)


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
    print('PSN setup failed; see any retained-stage details above.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
