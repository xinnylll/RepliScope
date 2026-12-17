"""Read-only SHA-256 inventory check. No third-party packages, provider or data required."""
from pathlib import Path, PurePosixPath
import hashlib
import sys


def verify(folder):
    root=Path(folder).resolve(strict=True)
    lines=(root/"SHA256SUMS").read_text(encoding="utf-8").splitlines()
    seen=set()
    if not lines:raise ValueError("Empty inventory")
    for row in lines:
        expected,name=row.split("  ",1)
        file=(root/PurePosixPath(name)).resolve(strict=True)
        if not file.is_relative_to(root) or file in seen:raise ValueError("Unsafe or duplicate inventory path")
        with file.open('rb') as f:
            h=hashlib.sha256()
            for piece in iter(lambda:f.read(1024*1024),b''):h.update(piece)
        if h.hexdigest()!=expected:raise ValueError("Changed file "+name)
        seen.add(file)
    print("PASS",len(seen),"files match the supplied inventory. Extra local files are ignored.")


if __name__=="__main__":verify(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parent)

