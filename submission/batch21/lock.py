"""Compare byte hashes, allowing Git's LF/CRLF checkout conversion only."""
import hashlib


def check_files(folder, hashes):
    for name, expected in hashes.items():
        raw = (folder / name).read_bytes()
        lf = raw.replace(b"\r\n", b"\n")
        if not any(hashlib.sha256(data).hexdigest() == expected
                   for data in (raw, lf, lf.replace(b"\n", b"\r\n"))):
            raise ValueError(f"Archived research input changed: {name}")
