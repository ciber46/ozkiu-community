# Copyright (C) 2026 Jesus Nava
# SPDX-License-Identifier: AGPL-3.0-only

"""Create missing local configuration; never install or modify services."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def initialize(root=ROOT):
    root = Path(root)
    config = root / 'config'
    for example, target in [('settings.example.json', 'settings.json'),
                            ('personality.example.txt', 'personality.txt')]:
        data = (config / example).read_bytes()
        try:
            fd = os.open(config / target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            continue
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
    (root / 'memory').mkdir(mode=0o700, exist_ok=True)

if __name__ == '__main__':
    initialize()
    print('Local configuration ready. Existing files were not overwritten.')
