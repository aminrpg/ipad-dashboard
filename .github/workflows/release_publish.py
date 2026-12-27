#!/usr/bin/env python3
"""Create a new tag and release only; never modify or delete an old release."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request


class API:
    def __init__(self, repo, token):
        self.base = 'https://api.github.com/repos/' + repo
        self.token = token

    def request(self, method, path, payload=None, content_type=None):
        url = path if path.startswith('https://uploads.github.com/') else self.base + path
        headers = {'Authorization': 'Bearer ' + self.token, 'Accept': 'application/vnd.github+json',
                   'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'ipad-dashboard-release'}
        if payload is not None:
            if content_type:
                data = payload
                headers['Content-Type'] = content_type
            else:
                data = json.dumps(payload).encode()
                headers['Content-Type'] = 'application/json'
        else:
            data = None
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if method == 'GET' and exc.code == 404:
                return None
            raise


def publish(api, repo, tag, sha, directory):
    if not re.fullmatch(r'v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)', tag):
        raise ValueError('invalid release tag')
    if not re.fullmatch(r'[0-9a-f]{40}', sha) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo):
        raise ValueError('invalid source SHA or repository')
    payloads = ('ipad-dashboard.tar.gz', 'bootstrap.sh', 'update.sh')
    names = tuple(item for name in payloads for item in (name, name + '.sha256'))
    assets = {name: (directory / name).read_bytes() for name in names}
    for name in payloads:
        checksum = hashlib.sha256(assets[name]).hexdigest()
        if assets[name + '.sha256'] != (checksum + '  ' + name + '\n').encode():
            raise ValueError('local checksum mismatch: ' + name)
    main = api.request('GET', '/git/ref/heads/main')
    if not main or main['object']['type'] != 'commit' or main['object']['sha'] != sha:
        raise ValueError('source commit is no longer the main tip; start a new authorized run')
    if api.request('GET', '/git/ref/tags/' + tag) is not None:
        raise ValueError('tag already exists; do not replace it')
    if api.request('GET', '/releases/tags/' + tag) is not None:
        raise ValueError('release already exists; do not replace it')
    # Creating a ref is atomic and fails if another run creates it first.
    ref = api.request('POST', '/git/refs', {'ref': 'refs/tags/' + tag, 'sha': sha})
    if ref['object']['type'] != 'commit' or ref['object']['sha'] != sha:
        raise ValueError('created tag does not point to the tested source')
    release = api.request('POST', '/releases', {'tag_name': tag, 'target_commitish': sha, 'name': tag,
        'body': 'Version: ' + tag + '\nSource commit: ' + sha, 'draft': True, 'prerelease': False,
        'generate_release_notes': False})
    release_id = release['id']
    if not isinstance(release_id, int) or release_id <= 0 or not release['draft'] or release['tag_name'] != tag:
        raise ValueError('unexpected draft response')
    for name, data in assets.items():
        url = 'https://uploads.github.com/repos/' + repo + '/releases/' + str(release_id) + '/assets?name=' + name
        api.request('POST', url, data, 'application/octet-stream')
    draft = api.request('GET', '/releases/' + str(release_id))
    uploaded = draft['assets']
    if not draft['draft'] or draft['tag_name'] != tag or len(uploaded) != len(names):
        raise ValueError('draft release does not match')
    for name, data in assets.items():
        matches = [item for item in uploaded if item['name'] == name]
        if len(matches) != 1 or matches[0]['state'] != 'uploaded' or matches[0]['size'] != len(data) or matches[0].get('digest') != 'sha256:' + hashlib.sha256(data).hexdigest():
            raise ValueError('uploaded asset integrity mismatch: ' + name)
    # Re-check tag immediately before publishing. Never move it.
    ref = api.request('GET', '/git/ref/tags/' + tag)
    if ref['object']['type'] != 'commit' or ref['object']['sha'] != sha:
        raise ValueError('tag changed before publication')
    api.request('PATCH', '/releases/' + str(release_id), {'draft': False})
    result = api.request('GET', '/releases/' + str(release_id))
    if result['draft'] or result['tag_name'] != tag:
        raise ValueError('publication could not be verified')
    print('Published', tag, 'from', sha, 'release id', release_id)


if __name__ == '__main__':
    try:
        repo = os.environ['REPO']
        publish(API(repo, os.environ['GH_TOKEN']), repo, os.environ['RELEASE_TAG'], os.environ['SOURCE_SHA'], Path(os.environ['RUNNER_TEMP']))
    except (KeyError, OSError, ValueError, urllib.error.URLError) as exc:
        print('Release failed; preserve any tag or draft and investigate:', exc, file=sys.stderr)
        sys.exit(1)
