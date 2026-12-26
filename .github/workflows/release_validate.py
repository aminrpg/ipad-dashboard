#!/usr/bin/env python3
"""Fail closed before releasing an exact checked-out main-branch commit."""
import os
from pathlib import Path
import re
import subprocess
import sys

VERSION = re.compile(rb'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\n?\Z')
SHA = re.compile(r'[0-9a-f]{40}\Z')


def git(*args):
    return subprocess.check_output(['git', *args], stderr=subprocess.PIPE)


def parse(data):
    match = VERSION.fullmatch(data)
    if not match:
        raise ValueError('VERSION must contain only a stable X.Y.Z version and optional newline')
    return tuple(int(part) for part in match.groups())


def main():
    sha = os.environ['GITHUB_SHA']
    event = os.environ['GITHUB_EVENT_NAME']
    if not SHA.fullmatch(sha) or git('rev-parse', 'HEAD').decode().strip() != sha:
        raise ValueError('checkout does not match event commit')
    committed = git('show', sha + ':VERSION')
    version = parse(committed)
    if Path('VERSION').read_bytes() != committed:
        raise ValueError('working VERSION differs from committed version')
    if event == 'push':
        base = os.environ['BASE_SHA']
        if not SHA.fullmatch(base) or base == '0' * 40:
            raise ValueError('missing push base; use an explicitly authorized dispatch')
        subprocess.run(['git', 'merge-base', '--is-ancestor', base, sha], check=True)
        previous = parse(git('show', base + ':VERSION'))
        if version <= previous:
            raise ValueError('VERSION must increase over the previous main revision')
    elif event != 'workflow_dispatch':
        raise ValueError('unsupported event')
    tag = 'v' + '.'.join(str(part) for part in version)
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        output.write('tag=' + tag + '\nsha=' + sha + '\n')
    print('Validated', tag, 'from', sha, 'event', event)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print('Release validation failed:', exc, file=sys.stderr)
        sys.exit(1)
