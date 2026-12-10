import hashlib
from pathlib import Path

FILES = ("packaging/windows/constraints.txt", "packaging/windows/build.ps1", "packaging/windows/kukkiri-gui.pyw")
ROCM_FILES = ("packaging/windows/rocm-stack.ps1", "packaging/windows/constraints-rocm-overlay.txt",
              "packaging/windows/rocm_build.py")


def fingerprint(root: Path, variant: str = "") -> str:
    h = hashlib.sha256()
    if variant:
        h.update(f"variant={variant}".encode() + b"\0")
    for name in FILES:
        h.update(name.encode() + b"\0" + (root / name).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    for name in ROCM_FILES if variant == "rocm" else ():
        h.update(name.encode() + b"\0" + (root / name).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()[:16]


if __name__ == "__main__":
    import sys

    print(fingerprint(Path(__file__).resolve().parents[1], sys.argv[1] if len(sys.argv) > 1 else ""))
