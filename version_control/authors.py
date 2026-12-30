#!/usr/bin/env python3

'''
TODO
- Exclude/include specific email domain
- Support plotting

DONE
- Support author exclusion
- Support scoping for specific files
- Support linux/MAINTAINERS auto parsing
- Identify authors using only name
- Make --max_nr_authors 30 by default
- Print rank of each authors in output
- Support outputs per interval (e.g., --since 2020-01-01 --until 2022-12-31 --interval 30days)
'''

import argparse
import datetime
import os
import subprocess

def author_id(author, identify_with):
    if identify_with == 'all':
        return author
    elif identify_with == 'name':
        return ' '.join(author.split()[0:-1])
    elif identify_with == 'email':
        return author.split()[-1][1:-1]
    elif identify_with == 'domain':
        email = author.split()[-1][1:-1]
        fields = email.split('@')
        return '@'.join(fields[1:])

def count_score(author, author_score_map, count_for, stat):
    if author not in author_score_map:
        author_score_map[author] = 0
    if count_for == 'commits':
        author_score_map[author] += 1
        return
    stat = stat.strip()
    if stat == '':
        return
    changes_fields = stat.split()
    for idx, field in enumerate(changes_fields):
        if field in ['insertions(+),', 'insertions(+)', 'deletions(-)',
                'insertion(+),', 'insertion(+)', 'deletion(-)']:
            author_score_map[author] += int(changes_fields[idx - 1])

def parse_git_output(git_output, sortby, author_identity, tags):
    # example output:
    #     <\x1e>sj38.park@gmail.com<\x1f> # <- empty commit
    #     <\x1e>sj38.park@gmail.com<\x1f>
    #
    #      1 file changed, 1 insertion(+), 1 deletion(-)
    #     <\x1e>sj38.park@gmail.com<\x1f>
    #
    #      1 file changed, 2 insertions(+)

    author_score_map = {}
    commit_outputs = git_output.split('\x1e')[1:]
    for commit_output in commit_outputs:
        log, stat = commit_output.split('\x1f')
        authors = []
        if tags is None:
            author = log.strip()
            authors.append(author_id(author, author_identity))
        else:
            log_lines = log.split('\n')
            for line in log_lines:
                fields = line.split()
                if len(fields) < 1:
                    continue
                maybe_tag = fields[0]
                if maybe_tag not in tags:
                    continue
                author_fields = []
                for field in fields[1:]:
                    if field == '#':
                        break
                    author_fields.append(field)
                author = ' '.join(author_fields)
                author == author_id(author, author_identity)
                if not author in authors:
                    authors.append(author)
        for author in authors:
            count_score(author, author_score_map, sortby, stat.strip())
    return author_score_map

def files_for_linux_subsystems(repo, subsystems):
    maintainers_file = os.path.join(repo, 'MAINTAINERS')
    if not os.path.isfile(maintainers_file):
        print('MAINTAINERS file is not found in %s' % repo)
        exit(1)

    with open(maintainers_file, 'r') as f:
        content = f.read()

    maintainers_list = content.split('Maintainers List\n----------------\n')[1]
    subsys_descs = maintainers_list.split('\n\n')[1:]
    if len(subsys_descs) == 0:
        print('subsystems descriptions not found in the MAINTAINERS file')
        exit(1)

    files = []
    for subsys_desc in subsys_descs:
        lines = subsys_desc.strip().split('\n')
        name = lines[0].strip()
        if not name in subsystems:
            continue
        for line in lines[1:]:
            if not line.startswith('F:'):
                continue
            files.append(line.split()[1])
    return files

def get_authors(args):
    cmd = ('git -C %s log' % args.repo).split()
    if args.tag is None:
        cmd.append('--pretty=%x1e%an <%ae>%x1f')
    else:
        cmd.append('--pretty=%x1e%b%x1f')
    if args.commits_range:
        cmd.append('%s' % args.commits_range)
    if args.since:
        cmd.append('--since=%s' % args.since)
    if args.until:
        cmd.append('--until=%s' % args.until)
    if args.sortby == 'lines':
        cmd.append('--shortstat')
        args.skip_merge_commits = True
    if args.skip_merge_commits:
        cmd.append('--no-merges')

    if args.linux_subsystems:
        if args.files == None:
            args.files = []
        args.files += files_for_linux_subsystems(args.repo,
                args.linux_subsystems)

    if args.files:
        cmd.append('--')
        cmd += args.files

    git_output = subprocess.check_output(cmd).decode()
    author_score_map = parse_git_output(
            git_output, args.sortby, args.author_identity, args.tag)
    if args.exclude:
        author_score_map = {k:v for k,v in author_score_map.items()
                            if not k in args.exclude}
    authors_sorted = sorted(
            author_score_map, key=author_score_map.get, reverse=True)
    if args.max_nr_authors:
        authors_sorted = authors_sorted[:args.max_nr_authors]
    return authors_sorted, author_score_map

def pr_total_line(author_score_map, sortby):
    print('# %d authors, %d %s in total' % (len(author_score_map),
        sum(author_score_map.values()), sortby))

def pr_authors(authors_sorted, author_score_map, sortby, hide_rank, pr_for_plot):
    if pr_for_plot:
        print(sortby)
    for idx, author in enumerate(authors_sorted):
        if pr_for_plot:
            line = '%d %d' % (idx + 1, author_score_map[author])
        else:
            line = '%s: %d %s' % (author, author_score_map[author], sortby)
            if not hide_rank:
                line = '%d. %s' % (idx + 1, line)
        print(line)

    pr_total_line(author_score_map, sortby)

def get_pr_authors(args):
    authors_sorted, author_score_map = get_authors(args)
    if args.total_only:
        pr_total_line(author_score_map, args.sortby)
        return
    pr_authors(authors_sorted, author_score_map, args.sortby, args.hide_rank,
               args.pr_for_plot)

def parse_time(time_input, repo):
    try:
        return datetime.date(*[int(x) for x in time_input.split('-')]), None
    except Exception as e:
        date_parse_err = '%s' % e
    try:
        return datetime.datetime.fromisoformat(time_input).astimezone(), None
    except Exception as e:
        date_iso_parse_err = '%s' % e

    cmd = ['git', '-C', repo, 'log', '-1', '--pretty=%cd', '--date=iso-strict',
           time_input]
    try:
        output = subprocess.check_output(cmd).decode().strip()
    except Exception as e:
        git_parse_err = '%s' % e
        return None, 'not date (%s), iso date (%s), git commit (%s)' % (
                date_parse_err, date_iso_parse_err, git_parse_err)
    return datetime.datetime.fromisoformat(output).astimezone(), None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('repo', metavar='<dir>',
            help='git repositories to get the stat from')
    parser.add_argument('--commits_range', metavar='<commits range>',
            help='git commits range to get the stat from')
    parser.add_argument('--files', nargs='+', metavar='<file>',
            help='authors for only the files')
    parser.add_argument('--linux_subsystems', nargs='+', metavar='<subsystem>',
            help='authors for the linux subsystems (in MAINTAINERS file)')
    parser.add_argument('--since', metavar='<date>',
            help='since when in YYYY-MM-DD format or git commit reference')
    parser.add_argument('--until', metavar='<date>',
            help='until when in YYYY-MM-DD format or git commit reference')
    parser.add_argument('--year', metavar='<year>', type=int,
                        help='set --since and --until for the year')
    parser.add_argument('--interval', metavar='<days>', type=int,
            help='interval days to print output for each')
    parser.add_argument('--exclude', metavar='<author>', nargs='+',
            help='authors to exclude from the output')
    parser.add_argument('--tag', metavar='<tag>', nargs='+',
                        help='count for tags, not authorship')
    parser.add_argument('--max_nr_authors', type=int, metavar='<number>',
            default=30,
            help='max number of authors to list')
    parser.add_argument('--sortby', choices=['commits', 'lines'],
            default='commits', help='metric to sort authors by')
    parser.add_argument('--skip_merge_commits', action='store_true',
            help='do not count merge commits')
    parser.add_argument('--author_identity', default='all',
            choices=['all', 'name', 'email', 'domain'],
            help='how to identify authors')
    parser.add_argument('--hide_rank', action='store_true',
            help='do not print rank')
    parser.add_argument('--pr_by_authors', action='store_true',
            help='print output by authors')
    parser.add_argument('--pr_for_plot', action='store_true',
            help='print output for easy plotting')
    parser.add_argument('--total_only', action='store_true',
                        help='print only the last total numbers summary line')
    args = parser.parse_args()

    if args.year is not None:
        args.since = '%d-01-01' % args.year
        args.until = '%d-12-31' % args.year

    if args.since is not None:
        args.since, err = parse_time(args.since, args.repo)
        if err is not None:
            print('cannot parse --since (%s)' % err)
    if args.until is not None:
        args.until, err = parse_time(args.until, args.repo)
        if err is not None:
            print('cannot parse --until (%s)' % err)

    if args.interval:
        if not args.since:
            print('\'--interval\' should given with \'--since\'')
            exit(1)
        orig_until = args.until
        if not orig_until:
            orig_until = datetime.date.today()
        args.until = args.since + datetime.timedelta(args.interval)

        if args.pr_by_authors:
            authors_by_time = []
            while args.since < orig_until:
                period = '%s to %s' % (args.since, args.until)
                authors_by_time.append([period, get_authors(args)])
                args.since = args.until
                args.until = args.since + datetime.timedelta(args.interval)
            total_authors = []
            for period, authors in authors_by_time:
                authors_sorted = authors[0]
                for author in authors_sorted:
                    if not author in total_authors:
                        total_authors.append(author)
            for author in total_authors:
                print('author:', author)
                for period, authors in authors_by_time:
                    authors_contribs = authors[1]
                    contribs = 0
                    if author in authors_contribs:
                        contribs = authors_contribs[author]
                    print(period, contribs, args.sortby)
                print()
            return

        while args.since < orig_until:
            print('\n# %s to %s' % (args.since, args.until))
            get_pr_authors(args)
            args.since = args.until
            args.until = args.since + datetime.timedelta(args.interval)
        return

    get_pr_authors(args)

if __name__ == '__main__':
    main()
