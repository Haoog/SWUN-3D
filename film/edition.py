"""Shared delivery paths for the Python, Blender, and Bash entry points."""

import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def output_dir():
    return ROOT / (os.environ.get('CAMPUS_OUTPUT') or 'outputs/实景校准版')


def qa_dir():
    return ROOT / (os.environ.get('CAMPUS_QA') or 'work/v3/qa')


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', choices=('output', 'qa'))
    args = parser.parse_args()
    print(output_dir() if args.directory == 'output' else qa_dir())
