#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0

'''
Print out MM component MAINTAINERS section names.
'''

import argparse
import os

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('linux_dir', metavar='<dir>', help='linux directory')
    args = parser.parse_args()

    with open(os.path.join(args.linux_dir, 'MAINTAINERS'), 'r') as f:
        content = f.read()

    lines = content.split('\n')
    for idx, line in enumerate(lines):
        if not line.startswith('T:'):
            continue
        fields = line.split()
        if len(fields) < 3:
            continue
        tree = fields[2]
        if '/git/akpm/mm' not in tree and '/git/mm/' not in tree:
            continue
        for reverse_idx in range(idx - 1, 0, -1):
            if lines[reverse_idx - 1].strip() == '':
                print(lines[reverse_idx])
                break

if __name__ == '__main__':
    main()
