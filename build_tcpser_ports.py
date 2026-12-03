#!/usr/bin/env python3
"""Build next-release tcpser from the pinned archive; never publish artifacts."""
import argparse
from pathlib import Path
import subprocess

from prepare_release_1_2_2 import source
from patch_tcpser_ports import patch


def build(archive, output, cc='cc'):
    source(archive, output)
    patch(output)
    with (output / 'RCPM-CHANGES.txt').open('a') as changes:
        changes.write('Public caller port selection: bounded actual bind, strict policy, post-listen status.\n')
    subprocess.run(['make', '-C', str(output), 'CC=' + cc, 'CFLAGS=-O2 -Wall'], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True, help='Pinned tcpser source archive')
    parser.add_argument('--output', type=Path, required=True, help='New build directory')
    parser.add_argument('--cc', default='cc')
    args = parser.parse_args()
    build(args.source.resolve(), args.output.resolve(), args.cc)
