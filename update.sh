#!/bin/bash
# Safe updater: staging and backups are deliberately retained.
set -euo pipefail
HERE="$(cd -- "$(dirname -- "$0")" && pwd -P)"
exec 3<&0
exec python3 - "$HERE" "$@" <<'PY'
import argparse, ctypes, hashlib, json, os, re, secrets, shutil, stat, subprocess, sys, tarfile, tempfile, urllib.parse, urllib.request
from pathlib import Path, PurePosixPath

HERE = Path(sys.argv[1])
p = argparse.ArgumentParser(description='Install a verified iPad Dashboard release without deleting user data')
p.add_argument('--install-dir', type=Path, default=HERE)
p.add_argument('--release-api', default='https://api.github.com/repos/aminrpg/ipad-dashboard/releases/latest')
p.add_argument('--yes', action='store_true')
a = p.parse_args(sys.argv[2:])
ROOT = a.install_dir.absolute()
STATE = '.ipad-dashboard-update-state.json'
ALLOWED = {'update.sh', 'VERSION', 'README.md', 'requirements.txt', 'config.example.json',
           'src/backend.py', 'src/backend_fixed.py', 'src/backend_with_psn.py', 'src/index.html',
           'src/dashboard-layout.css', 'src/ps5_scanner.py', 'src/psn_api.py',
           'src/psn_api_psnawp.py', 'src/weather_api_v2.py', 'src/icons/icon.svg',
           'src/manifest.json', 'src/icons/icon-180.png', 'src/icons/icon-192.png', 'src/icons/icon-512.png',
           'scripts/start.sh', 'scripts/stop.sh', 'scripts/setup.sh', 'scripts/setup_psn.sh',
           'scripts/install_dependencies.sh', 'scripts/install_qrcode.sh',
           'scripts/install_service.sh', 'scripts/uninstall_service.sh', 'scripts/deploy.sh'}
REQUIRED = {'config.example.json', 'update.sh', 'VERSION', 'src/index.html', 'src/backend.py', 'scripts/start.sh',
            'src/psn_api_psnawp.py', 'scripts/setup_psn.sh'}
# Only explicit release application paths may be adopted or replaced with approval.
MIGRATABLE = {name for name in ALLOWED if name.startswith(('src/', 'scripts/'))} | {'VERSION'}
INPUT = os.fdopen(3, 'r')
def ask(prompt):
    print(prompt, end='', flush=True)
    line = INPUT.readline()
    if not line: fail('Confirmation not provided; no changes made')
    return line.strip()
def fail(message):
    raise RuntimeError(message)
def digest(data):
    return hashlib.sha256(data).hexdigest()
def fetch(url, limit):
    u = urllib.parse.urlparse(url)
    if not (u.scheme == 'https' or (u.scheme == 'http' and u.hostname in ('127.0.0.1', 'localhost', '::1'))):
        fail('Only HTTPS or loopback HTTP URLs are accepted')
    req = urllib.request.Request(url, headers={'User-Agent': 'ipad-dashboard-updater', 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=30) as response:
        final = urllib.parse.urlparse(response.geturl())
        if not (final.scheme == 'https' or (final.scheme == 'http' and final.hostname in ('127.0.0.1', 'localhost', '::1'))):
            fail('Unsafe redirect URL')
        data = response.read(limit + 1)
    if len(data) > limit:
        fail('Download exceeds size limit')
    return data
def no_symlink(path):
    path = path.absolute()
    for part in (path, *path.parents):
        if part.is_symlink():
            fail('Symlink in destination path: ' + str(part))
def metadata(path):
    st = path.stat()
    xattrs = {name: os.getxattr(path, name) for name in os.listxattr(path)} if hasattr(os, 'listxattr') else {}
    return (stat.S_IMODE(st.st_mode), st.st_mtime_ns, st.st_uid, st.st_gid, xattrs)

def identity(path):
    st = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        fail('Destination is not a regular unlinked file: ' + str(path))
    return st.st_dev, st.st_ino, st.st_ctime_ns

def rename_atomic(dirfd, source, target, flags):
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, 'renameat2', None)
    if rename is None: fail('Atomic renameat2 unavailable; refusing unsafe update')
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(dirfd, os.fsencode(source), dirfd, os.fsencode(target), flags) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), target)

def open_parent(dest):
    # Pin each directory without following links; later operations stay in this
    # directory even if another process renames a path component.
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in dest.parent.parts[1:]:
            try:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            except FileNotFoundError:
                try: os.mkdir(part, 0o755, dir_fd=fd)
                except FileExistsError: pass
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise

def atomic_install(dest, data, expected, expected_identity, mode):
    # Replacements are per-file atomic, NOT a multi-file transaction. Originals,
    # partial stages and verified backups are retained for manual recovery.
    parent = open_parent(dest)
    try:
        for attempt in range(100):
            tempname = '.ipad-dashboard-stage-' + dest.name + '-' + secrets.token_hex(8)
            try:
                fd = os.open(tempname, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
                break
            except FileExistsError: continue
        else: fail('Cannot allocate destination staging file')
        try:
            view = memoryview(data)
            while view:
                written = os.write(fd, view)
                if written <= 0: fail('Short write while staging: ' + str(dest))
                view = view[written:]
            os.fchmod(fd, mode)
            os.fsync(fd)
            staged_stat = os.fstat(fd)
        finally:
            os.close(fd)
        staged = Path('/proc/self/fd') / str(parent) / tempname
        anchored = Path('/proc/self/fd') / str(parent) / dest.name
        if digest(staged.read_bytes()) != digest(data): fail('Destination staging verification failed: ' + str(dest))
        no_symlink(dest)
        if expected is None:
            # RENAME_NOREPLACE prevents racing creation from being overwritten.
            rename_atomic(parent, tempname, dest.name, 1)
        else:
            if identity(anchored) != expected_identity or (digest(anchored.read_bytes()), metadata(anchored)) != expected:
                fail('Destination changed during installation: ' + str(dest))
            # Exchange retains the exact displaced inode, allowing us to detect
            # a raced symlink/hardlink/change after the last check.
            rename_atomic(parent, tempname, dest.name, 2)
            displaced = staged.lstat()
            if (not stat.S_ISREG(displaced.st_mode) or displaced.st_nlink != 1 or
                (displaced.st_dev, displaced.st_ino) != expected_identity[:2] or
                (digest(staged.read_bytes()), metadata(staged)) != expected):
                current = anchored.lstat()
                if (current.st_dev, current.st_ino) == (staged_stat.st_dev, staged_stat.st_ino):
                    rename_atomic(parent, tempname, dest.name, 2)
                fail('Destination raced during atomic replacement: ' + str(dest))
        if digest(anchored.read_bytes()) != digest(data): fail('Installed file verification failed: ' + str(dest))
        os.fsync(parent)
    finally:
        os.close(parent)

def main():
    no_symlink(ROOT)
    if not ROOT.is_dir(): fail('Install directory must already exist: ' + str(ROOT))
    release = json.loads(fetch(a.release_api, 2_000_000))
    tag = release.get('tag_name', '')
    if not isinstance(tag, str) or not re.fullmatch(r'v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?', tag): fail('Invalid release tag')
    assets = [x for x in release.get('assets', []) if x.get('name') == 'ipad-dashboard.tar.gz']
    if len(assets) != 1: fail('Expected exactly one ipad-dashboard.tar.gz asset for ' + tag)
    archive = fetch(assets[0]['browser_download_url'], 100_000_000)
    stage = Path(tempfile.mkdtemp(prefix='ipad-dashboard-update-', dir=str(ROOT.parent)))
    print('Retained staging and backups:', stage, flush=True)
    (stage / 'release.tar.gz').write_bytes(archive)
    print('Each file is replaced atomically, but an update is not transactional. '
          'On failure retain backups and staged files, repair before restart, and '
          'restart the dashboard after recovery.')
    content = {}
    with tarfile.open(stage / 'release.tar.gz', 'r:gz') as tar:
        for member in tar:
            name = member.name
            parts = PurePosixPath(name).parts
            if name.startswith('/') or any(x in ('..', '.') for x in name.split('/')) or not parts or parts[0] != 'ipad-dashboard':
                fail('Unsafe archive path: ' + name)
            if member.isdir(): continue
            if not member.isfile() or member.issym() or member.islnk(): fail('Unsupported archive entry: ' + name)
            if len(parts) < 2: fail('Invalid archive layout')
            rel = '/'.join(parts[1:])
            if rel in content: fail('Duplicate archive entry: ' + rel)
            if rel != 'release-manifest.json' and rel not in ALLOWED: fail('Unapproved release file: ' + rel)
            if member.size > 20_000_000: fail('Release file too large: ' + rel)
            content[rel] = tar.extractfile(member).read()
            if sum(map(len, content.values())) > 100_000_000: fail('Expanded archive too large')
    if 'release-manifest.json' not in content: fail('Missing release manifest; legacy assets are not safely installable')
    manifest = json.loads(content.pop('release-manifest.json'))
    files = manifest.get('files')
    if manifest.get('version') != tag: fail('Release tag and manifest version mismatch')
    if not isinstance(files, dict) or set(files) != set(content) or not REQUIRED.issubset(content): fail('Invalid release layout or manifest file list')
    for name, data in content.items():
        if files[name] != digest(data): fail('Checksum mismatch: ' + name)
    version_bytes = tag[1:].encode('ascii')
    if content['VERSION'] not in (version_bytes, version_bytes + b'\n'):
        fail('VERSION and release tag mismatch')
    state_path = ROOT / STATE
    no_symlink(state_path)
    state = {'version': None, 'files': {}}
    if state_path.exists():
        if not state_path.is_file() or state_path.stat().st_nlink != 1: fail('Invalid or hardlinked updater state')
        state = json.loads(state_path.read_text())
        if not isinstance(state, dict) or state.get('format') != 1 or not isinstance(state.get('files'), dict): fail('Invalid updater state; refusing to overwrite')
    old = state['files']
    first_migration = not state_path.exists()
    changes = []
    conflicts = []
    preserved_updater = False
    preserved_unmanaged = []
    observations = {}
    for name, data in sorted(content.items()):
        dest = ROOT / name
        no_symlink(dest)
        if dest.exists():
            if not dest.is_file() or dest.stat().st_nlink != 1: fail('Destination is not a regular unlinked file: ' + name)
            initial_atime = dest.stat().st_atime_ns
            current = digest(dest.read_bytes())
            observations[name] = (current, metadata(dest), initial_atime)
            if name == 'update.sh' and name not in old:
                preserved_updater = True
                continue
            if current != files[name]:
                if current != old.get(name):
                    if name in MIGRATABLE:
                        conflicts.append(name)
                        changes.append(name)
                        continue
                    if name not in MIGRATABLE and name not in old:
                        preserved_unmanaged.append(name)
                        continue
                    fail('Unmanaged or locally modified file; no changes made: ' + name)
                changes.append(name)
            elif name.endswith('.sh') and not os.access(dest, os.X_OK):
                changes.append(name)
        else:
            observations[name] = None
            changes.append(name)
    if preserved_unmanaged:
        print('Preserving unmanaged non-code files: ' + ', '.join(preserved_unmanaged))
    if conflicts:
        print('Unmanaged or locally modified code files will be backed up and overwritten:')
        for name in conflicts: print('  ' + name)
        print('Config, photos, unknown files and the old updater are preserved.')
        if not INPUT.isatty() or not sys.stdout.isatty():
            fail('Unmanaged or locally modified files require interactive approval; no changes made')
        if ask('Replace these files? [y/N] ').lower() != 'y':
            fail('Migration not approved; no changes made')
    if not a.yes:
        if ask('Install %s into %s? [y/N] ' % (tag, ROOT)).lower() != 'y':
            fail('Update cancelled; no changes made')
    backup = stage / 'backup'
    backup.mkdir()
    snapshots = {}
    identities = {}
    for name in changes + ([STATE] if state_path.exists() else []):
        dest = ROOT / name
        no_symlink(dest)
        if name == STATE and first_migration:
            fail('Updater state appeared since review; no changes made')
        if dest.exists():
            if not dest.is_file() or dest.stat().st_nlink != 1: fail('Unsafe backup source: ' + name)
            original_meta = metadata(dest)
            original_digest = digest(dest.read_bytes())
            if name != STATE and (observations[name] is None or observations[name][:2] != (original_digest, original_meta)):
                fail('File changed since review; no changes made: ' + name)
            saved = backup / name; saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, saved)
            backup_atime = dest.stat().st_atime_ns if name == STATE else observations[name][2]
            os.utime(saved, ns=(backup_atime, original_meta[1]))
            # Ownership cannot generally be copied without privileges: fail closed if it differs.
            if (digest(saved.read_bytes()) != original_digest or metadata(saved) != original_meta
                    or digest(dest.read_bytes()) != original_digest or metadata(dest) != original_meta):
                fail('Backup verification failed: ' + name)
            os.utime(saved, ns=(backup_atime, original_meta[1]))
            if metadata(saved) != original_meta or saved.stat().st_atime_ns != backup_atime:
                fail('Backup timestamp verification failed: ' + name)
            snapshots[name] = (original_digest, original_meta)
            identities[name] = identity(dest)
        else:
            if name != STATE and observations[name] is not None:
                fail('File changed since review; no changes made: ' + name)
            snapshots[name] = None
    # Stage all bytes before touching installation. Do not remove stale files.
    for name, data in content.items():
        path = stage / 'files' / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
        if digest(path.read_bytes()) != files[name]: fail('Staging verification failed: ' + name)
    if first_migration:
        snapshots[STATE] = None
    for name, expected in snapshots.items():
        dest = ROOT / name
        no_symlink(dest)
        if expected is None:
            if dest.exists(): fail('Destination appeared before installation; no changes made: ' + name)
        elif (not dest.is_file() or dest.stat().st_nlink != 1 or
              (digest(dest.read_bytes()), metadata(dest)) != expected):
            fail('Destination changed before installation; no changes made: ' + name)
    try:
        for name in changes:
            dest = ROOT / name
            atomic_install(dest, content[name], snapshots[name], identities.get(name),
                           0o755 if name.endswith('.sh') else 0o644)
        # Ensure self-update is runnable even if matching an existing non-executable file.
        updater = ROOT / 'update.sh'
        if not preserved_updater and not os.access(updater, os.X_OK):
            fail('Installed update.sh is not executable; chmod it and retry')
        tracked = {**old, **files}
        for name in preserved_unmanaged:
            tracked.pop(name, None)
        if preserved_updater:
            tracked.pop('update.sh', None)
        new_state = {'format': 1, 'version': tag, 'files': tracked}
        state_data = (json.dumps(new_state, indent=2) + '\n').encode()
        atomic_install(state_path, state_data, snapshots[STATE], identities.get(STATE), 0o644)
        if json.loads(state_path.read_text()) != new_state: fail('State verification failed')
    except BaseException:
        print('Installation may be partial. Backup retained at %s; restart may be required.' % backup, file=sys.stderr)
        raise
    print('Installed', tag, '(previous:', state.get('version') or 'unmanaged', ')')
    if preserved_updater:
        print('Unmanaged update.sh was preserved. Do not run it if it is the old unsafe updater; use the verified updater separately.')
    print('Backups retained:', backup)
    active = False
    try:
        active = subprocess.run(['systemctl', 'is-active', '--quiet', 'ipad-dashboard.service'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    except OSError: pass
    if active:
        is_root = os.geteuid() == 0
        if is_root:
            print('Restarting service...')
            restart = subprocess.run(['systemctl', 'restart', 'ipad-dashboard.service'], capture_output=True, text=True)
            if restart.returncode == 0:
                print('Service restarted successfully.')
            else:
                print('Service restart failed:', restart.stderr, file=sys.stderr)
                print('Restart manually: sudo systemctl restart ipad-dashboard.service')
        else:
            print('Active systemd service detected. Restart required: sudo systemctl restart ipad-dashboard.service')
    else:
        print('Restart required if the dashboard server is running; stop and start it using your usual method. No service was restarted.')
try:
    main()
except (Exception, KeyboardInterrupt) as e:
    print('Update failed:', e, file=sys.stderr)
    sys.exit(1)
PY
