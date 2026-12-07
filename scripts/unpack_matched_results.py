"""Verify and unpack both matched-model cohorts, offline. Never overwrite changed evidence."""
import hashlib
import json
import tarfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
for cohort in ['matched_tuning_2026-12-06','simple_matched_2026-12-06']:
    source=ROOT/'experiments'/cohort
    archive=source/'results.tar.gz'
    expected=json.loads((source/'checksums.json').read_text())
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected['sha256'],cohort
    destination=ROOT/'results/review_backup'
    with tarfile.open(archive,'r:gz') as tar:
        for member in tar.getmembers():
            path=Path(member.name)
            assert not path.is_absolute() and '..' not in path.parts,member.name
            assert path.parts[0]==cohort,member.name
            assert member.isfile() or member.isdir(),member.name
            target=destination/path
            assert target.resolve().is_relative_to(destination.resolve()),member.name
            if member.isdir():
                target.mkdir(parents=True,exist_ok=True)
                continue
            data=tar.extractfile(member).read()
            if target.exists():
                assert target.read_bytes()==data, f'Existing file differs: {target}'
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(data)
    print(f'Verified and unpacked: {cohort}')
