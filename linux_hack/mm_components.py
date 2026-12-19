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
    components = []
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
                components.append(lines[reverse_idx])
                break

    for known_component in [
            'DAMON',
            'CONTROL GROUP - MEMORY RESOURCE CONTROLLER (MEMCG)',
            'HMM - Heterogeneous Memory Management',
            'HUGETLB SUBSYSTEM',
            'HWPOISON MEMORY FAILURE HANDLING',
            'KASAN',
            'KEXEC HANDOVER (KHO)',
            'KFENCE',
            'KMEMLEAK',
            'KMSAN',
            'MEMBLOCK AND MEMORY MANAGEMENT INITIALIZATION',
            'MEMORY ALLOCATION PROFILING',
            'MEMORY HOT(UN)PLUG',
            'MEMORY MANAGEMENT',
            'MEMORY MANAGEMENT - BALLOON',
            'MEMORY MANAGEMENT - CORE',
            'MEMORY MANAGEMENT - EXECMEM',
            'MEMORY MANAGEMENT - GUP (GET USER PAGES)',
            'MEMORY MANAGEMENT - KSM (Kernel Samepage Merging)',
            'MEMORY MANAGEMENT - MEMORY POLICY AND MIGRATION',
            'MEMORY MANAGEMENT - MGLRU (MULTI-GEN LRU)',
            'MEMORY MANAGEMENT - MISC',
            'MEMORY MANAGEMENT - NUMA MEMBLOCKS AND NUMA EMULATION',
            'MEMORY MANAGEMENT - OOM KILLER',
            'MEMORY MANAGEMENT - PAGE ALLOCATOR',
            'MEMORY MANAGEMENT - RECLAIM',
            'MEMORY MANAGEMENT - RMAP (REVERSE MAPPING)',
            'MEMORY MANAGEMENT - SECRETMEM',
            'MEMORY MANAGEMENT - SWAP',
            'MEMORY MANAGEMENT - THP (TRANSPARENT HUGE PAGE)',
            'MEMORY MANAGEMENT - USERFAULTFD',
            'MEMORY MANAGEMENT - RUST',
            'MEMORY MAPPING',
            'MEMORY MAPPING - LOCKING',
            'MEMORY MAPPING - MADVISE (MEMORY ADVICE)',
            'PAGE CACHE',
            'PAGE TABLE CHECK',
            'PER-CPU MEMORY ALLOCATOR',
            'SHRINKER',
            'SLAB ALLOCATOR',
            'VMALLOC',
            'ZSMALLOC COMPRESSED SLAB MEMORY ALLOCATOR',
            'ZSWAP COMPRESSED SWAP CACHING',
            'ZRAM COMPRESSED RAM BLOCK DEVICE DRVIER',
            ]:
        if known_component in components:
            continue
        if known_component not in lines:
            continue
        components.append(known_component)

    print('\n'.join(components))

if __name__ == '__main__':
    main()
