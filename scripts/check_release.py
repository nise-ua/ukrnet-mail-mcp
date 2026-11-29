#!/usr/bin/env python3
"""Validate release inputs without publishing or accessing credentials (Python 3.11+)."""
import argparse
import email
import hashlib
from pathlib import Path
import re
import tarfile
try:
    import tomllib
except ModuleNotFoundError:  # Release validation runs on Python 3.11 or newer.
    tomllib = None
import zipfile


def check_release(project, tag, notes, dist):
    if tomllib is None:
        raise ValueError('Release validation requires Python 3.11 or newer')
    data = tomllib.loads(project.read_text(encoding='utf-8'))['project']
    name, version = data['name'], data['version']
    if not re.fullmatch(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)', version):
        raise ValueError('Release version must be a stable MAJOR.MINOR.PATCH version')
    if tag != f'v{version}':
        raise ValueError(f'Tag must be v{version}')
    if not re.search(rf'(?m)^# {re.escape(tag)}\s*$', notes.read_text(encoding='utf-8')):
        raise ValueError(f'Release notes must contain a heading exactly matching # {tag}')
    normalized = re.sub(r'[-_.]+', '_', name).lower()
    expected = {f'{normalized}-{version}-py3-none-any.whl', f'{normalized}-{version}.tar.gz'}
    paths = list(dist.iterdir())
    if {p.name for p in paths} != expected or not all(p.is_file() for p in paths):
        raise ValueError(f'Distribution directory must contain exactly: {sorted(expected)}')
    for path in paths:
        if path.suffix == '.whl':
            with zipfile.ZipFile(path) as archive:
                candidates = [n for n in archive.namelist() if n == f'{normalized}-{version}.dist-info/METADATA']
                metadata = archive.read(candidates[0]) if len(candidates) == 1 else b''
        else:
            with tarfile.open(path, 'r:gz') as archive:
                candidates = [m for m in archive.getmembers() if m.name == f'{normalized}-{version}/PKG-INFO' and m.isfile()]
                metadata = archive.extractfile(candidates[0]).read() if len(candidates) == 1 else b''
        parsed = email.message_from_bytes(metadata)
        if re.sub(r'[-_.]+', '_', parsed.get('Name', '')).lower() != normalized or parsed.get('Version') != version:
            raise ValueError(f'Invalid package metadata in {path.name}')
    return [(p.name, hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(paths)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--notes', type=Path, required=True)
    parser.add_argument('--project', type=Path, default=Path('pyproject.toml'))
    parser.add_argument('--dist', type=Path, default=Path('dist'))
    args = parser.parse_args()
    try:
        checksums = check_release(args.project, args.tag, args.notes, args.dist)
    except (ValueError, OSError, KeyError, tarfile.TarError, zipfile.BadZipFile) as error:
        parser.exit(1, f'Release validation failed: {error}\n')
    for name, digest in checksums:
        print(f'{digest}  {name}')


if __name__ == '__main__':
    main()
