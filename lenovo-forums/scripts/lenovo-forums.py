#!/usr/bin/env python3
"""Export a Lenovo Community thread or board listing as JSON (Python 3)."""
# Example usage:
# python3 "$skill_dir/scripts/lenovo-forums.py" 'https://forums.lenovo.com/t5/Ubuntu/x1-Gen-14-Linux-Ubuntu-webcam-not-working/m-p/10043740' -o webcam-thread.json

import argparse
import base64
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = 'https://forums.lenovo.com'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None  # Never forward session headers to a redirect target.


def api(endpoint, **params):
    headers = {'DisplayId': 'Community-EN', 'language': 'en', 'Referer': ROOT + '/'}
    for key in ('Authorization', 'Cookie'):
        if value := os.getenv('LENOVO_' + key.upper()):
            headers[key] = value
    query = urlencode(dict(params, _=time.time_ns()))
    req = Request(f'{ROOT}/api/v2/{endpoint}?{query}', headers=headers)
    with build_opener(NoRedirect()).open(req, timeout=30) as resp:
        result = json.load(resp)
    if result['code'] != 100000:
        raise ValueError(f"{endpoint}: {result['code']} {result.get('msg', '')}")
    data = result['data']
    return json.loads(base64.b64decode(data)) if isinstance(data, str) else data


def boards(nodes):
    for node in nodes:
        yield node
        yield from boards(node.get('child') or [])


def resolve(url):
    link = urlsplit(url)
    if link.scheme != 'https' or link.netloc != 'forums.lenovo.com':
        raise ValueError('Expected an https://forums.lenovo.com/t5/ URL')
    path = unquote(link.path).rstrip('/')
    if m := re.fullmatch(r'/t5/[^/]+/bd-p/([^/]+)', path):
        board = api('forums/getForumByDisplayId', displayId=m[1])
        if not board:
            raise ValueError('Board not found')
        return board, None
    if m := re.fullmatch(r'/t5/([^/]+)/[^/]+/m-p/(\d+)', path):
        prefix = '/t5/' + m[1] + '/bd-p/'
        matches = [b for b in boards(api('forums/getForumTrees')['rootForums'])
                   if unquote(b.get('seolink') or '').startswith(prefix)]
        if len({b['fid'] for b in matches}) == 1:
            return matches[0], int(m[2])
        raise ValueError('Could not uniquely resolve the board for this thread')
    raise ValueError('Expected a thread (/m-p/) or board (/bd-p/) link')


def export(url):
    board, tid = resolve(url)
    fid = board['fid']
    result = {'board': board['f_name'], 'fid': fid}
    rows = {}
    page = 1
    while True:
        if tid:
            data = api('topic/getTopic', fid=fid, tid=tid, page=page)
            if int(data['tid']) != tid or int(data['page']) != page:
                raise ValueError('Forum returned an unexpected thread or page')
            result.update(tid=tid, subject=data['topicInfo']['subject'])
            batch, total = data['postsInfo'], int(data['postsNum'])
            key, fields = 'pid', ('pid', 'author_name', 'create_time', 'message')
        else:
            data = api('forums/getRecentTopics', fid=fid, page=page)
            batch, total = data['topics'], int(data['totalNum'])
            key, fields = 'tid', ('tid', 'subject', 'author_name', 'create_time', 'replies')
        before = len(rows)
        for item in batch:
            if int(item['fid']) != fid:
                raise ValueError('Forum returned a record from another board')
            row = {f: item.get(f) for f in fields}
            if not tid:
                row['url'] = ROOT + item['seolink']
            rows[item[key]] = row
        if len(rows) >= total:
            break
        if len(rows) == before:
            raise ValueError(f'Pagination stopped at {len(rows)} of {total} records')
        page += 1
        time.sleep(0.5)
    result['posts' if tid else 'topics'] = list(rows.values())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog='Optional: set LENOVO_AUTHORIZATION or LENOVO_COOKIE to the exact local request-header value.')
    parser.add_argument('url')
    parser.add_argument('-o', '--output', type=Path, help='JSON file (default: stdout)')
    args = parser.parse_args()
    try:
        text = json.dumps(export(args.url), ensure_ascii=False, indent=2) + '\n'
        if args.output:
            args.output.write_text(text, encoding='utf-8')
        else:
            sys.stdout.write(text)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f'lenovo-forums: {exc}\n')


if __name__ == '__main__':
    main()
