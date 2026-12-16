#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0

import argparse
import datetime
import json
import os
import urllib.parse
import urllib.request

def sashiko_open(method, path, data=None, params=None, token=None):
    url = 'https://sashiko.dev/%s' % path
    if data is not None:
        data = json.dumps(data).encode()
    if params is not None:
        url += '?' + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header('User-Agent', 'lazybox/sashiko_bugs')
    req.add_header('Accept', 'application/json')
    req.add_header('Content-Type', 'application/json')
    if token is not None:
        req.add_header('Authorization', 'Bearer ' + token)
    resp = urllib.request.urlopen(req, timeout=30)
    resp_raw = resp.read().decode('utf-8', 'replace')
    if resp_raw:
        return json.loads(resp_raw)
    return None

def cmd_login(args):
    if args.action == 'request':
        sashiko_open('POST', 'api/auth/request-link', {'email': args.email})
        print('Sashiko may sent the sign-in link to the mail address.')
        print('Execute "login verify" with the sign-in link to '\
                'complete sign-in.')
    elif args.action == 'verify':
        if not args.link.startswith('https://sashiko.dev/auth/verify#token='):
            print('wrong link: %s' % args.link)
            exit(1)
        token = args.link.split('https://sashiko.dev/auth/verify#token=')[1]
        resp = sashiko_open('GET', 'api/auth/verify',
                            params={'token': token})
        if not resp:
            print('empty resp: %s' % resp)
            exit(1)
        if not 'token' in resp:
            print('no token in resp: %s' % resp)
            exit(1)
        token = resp['token']
        print('token: ', token)
        config_file = os.path.join(
                os.getenv('HOME'), '.config/sashiko_bugs.json')
        with open(config_file, 'w') as f:
            json.dump({'token': token}, f, indent=4, sort_keys=True)

def retrieve_cached_token(args):
    if args.token is not None:
        return
    config_file = os.path.join(
            os.getenv('HOME'), '.config/sashiko_bugs.json')
    with open(config_file, 'r') as f:
        config = json.load(f)
    args.token = config.get('token')

def list_should_skip(idx, bug, unassigned, items_to_show):
    if unassigned is True:
        return bug['assignee'] is not None

    if items_to_show is None:
        return False
    if '%d' % idx in items_to_show:
        return False
    bugid = bug['bugid']
    if bugid in items_to_show:
        return False

    return True

def cmd_list(args):
    retrieve_cached_token(args)
    if args.print is not None:
        if 'comments' in args.print and args.token is None:
            print('--token is required for printing comments')
    if args.cached is not None:
        with open(args.cached, 'r') as f:
            resp = json.load(f)
    else:
        params = {
                'lifecycle_status': 'open',
                'per_page': '1000',
                }
        resp = sashiko_open('GET', 'api/bugs', params=params, token=args.token)
    if args.json is True:
        print(json.dumps(resp, indent=4))
        exit(0)
    print('%d page, %d per_page, %d total items' % (
        resp['page'], resp['per_page'], resp['total']))
    bug_items = resp['items']
    for idx, bug in enumerate(bug_items):
        if list_should_skip(idx, bug, args.unassigned, args.items):
            continue
        print('%d: %s' % (idx, bug['problem']))
        print('    %s, %s, %s' % (
            datetime.datetime.fromtimestamp(int(bug['created_at'])),
            bug['assignee'], bug['bugid']
            ))
        if args.print is not None:
            if 'description' in args.print:
                print()
                print('Description')
                print('===========')
                print()
                print('%s' % bug['description'])
            if 'comments' in args.print:
                comments = []
                resp = sashiko_open(
                        'GET', 'api/bug', params={'bugid': bug['bugid']},
                        token=args.token)
                evidence = resp.get('evidence')
                if not evidence:
                    continue
                activities = evidence.get('activity')
                if not activities:
                    continue
                for activity in activities:
                    kind = activity.get('kind')
                    if kind != 'comment':
                        continue
                    comments.append(activity)
                if len(comments) == 0:
                    continue
                print()
                print('Comments')
                print('========')
                print()
                for activity in comments:
                    print('%s, %s' % (
                        activity.get('author'),
                        datetime.datetime.fromtimestamp(
                            int(activity.get('created_at')))))
                    print('%s' % activity.get('content'))
            print()

def cmd_assign(args):
    retrieve_cached_token(args)
    params = {
            'bugid': args.bugid,
            }
    data = {
            'action': 'assign',
            'assignee': args.assignee,
            }
    sashiko_open('POST', 'api/bug/action', params=params, data=data,
                 token=args.token)

def cmd_comment(args):
    retrieve_cached_token(args)
    content = args.comment
    if os.path.isfile(content):
        with open(content, 'r') as f:
            content = f.read()
    params = {
            'bugid': args.bugid,
            }
    data = {
            'action': 'comment',
            'content': content,
            }
    sashiko_open('POST', 'api/bug/action', params=params, data=data,
                 token=args.token)

def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest='command')

    parser_login = subparsers.add_parser('login', help='login via email')

    login_subparsers = parser_login.add_subparsers(dest='action')

    parser_login_req = login_subparsers.add_parser(
            'request', help='request sign-in link')
    parser_login_req.add_argument('email', metavar='email',
                                  help='email to receive the sign-in link')

    parser_login_verify = login_subparsers.add_parser(
            'verify', help='verify sign-in link')
    parser_login_verify.add_argument('link', metavar='link',
                                     help='received sign-in link')

    parser_list = subparsers.add_parser('list', help='list bugs')
    parser_list.add_argument('--token', metavar='<token>',
                             help='login token')
    parser_list.add_argument('--cached', metavar='<json file>',
                             help='cached list content')
    parser_list.add_argument('--json', action='store_true',
                             help='print in json format')
    parser_list.add_argument('--items', nargs='+', metavar='<index or bugid>',
                             help='item indices to list for')
    parser_list.add_argument('--print', choices=['description', 'comments'],
                             nargs='+',
                             help='fields to print in addition to default')
    parser_list.add_argument('--unassigned', action='store_true',
                             help='list unassigned bugs only')

    parser_assign = subparsers.add_parser('assign', help='assign bug')
    parser_assign.add_argument('--token', metavar='<token>',
                               help='login token')
    parser_assign.add_argument('bugid', metavar='<bug id>',
                               help='id of the bug to assign')
    parser_assign.add_argument('assignee', metavar='<emai>',
                               help='assignee of the bug')

    parser_comment = subparsers.add_parser('comment', help='add comment')
    parser_comment.add_argument('--token', metavar='<token>',
                               help='login token')
    parser_comment.add_argument('bugid', metavar='<bug id>',
                                help='id of the bug to comment for')
    parser_comment.add_argument('comment', metavar='<text or file>',
                                help='comment content')

    args = parser.parse_args()
    if args.command == 'login':
        cmd_login(args)
    elif args.command == 'list':
        cmd_list(args)
    elif args.command == 'assign':
        cmd_assign(args)
    elif args.command == 'comment':
        cmd_comment(args)

if __name__ == '__main__':
    main()
