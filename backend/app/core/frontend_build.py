"""
Purpose: Decide whether the versioned React build in frontend/dist is stale
         relative to frontend/src and the other build inputs, so the launcher
         rebuilds it instead of serving a months-old bundle. Pure filesystem
         logic; the only side effect is writing dist/.build-stamp.
         The source fingerprint is path + size + content hash of every build
         input -- NOT mtime: git does not preserve mtimes and frontend/dist is
         committed on purpose, so a fresh clone must not look stale.
Inputs:  the frontend directory (holds src/, public/, package.json, dist/, ...).
Outputs: source_fingerprint(), dist_is_stale(), write_build_stamp().
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

# Directories and files whose change should force a rebuild. Missing entries
# are skipped, so this list is safe to keep broad across setups.
_WATCHED_DIRS = ("src", "public")
_WATCHED_FILES = (
    "package.json",
    "package-lock.json",
    "index.html",
    "vite.config.ts",
    "tsconfig.json",
    "tsconfig.app.json",
    "tsconfig.node.json",
    ".oxlintrc.json",
)
_STAMP_NAME = ".build-stamp"


def _iter_source_files(frontend_dir: Path):
    for name in _WATCHED_FILES:
        path = frontend_dir / name
        if path.is_file():
            yield path
    for dirname in _WATCHED_DIRS:
        root = frontend_dir / dirname
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if path.is_file():
                yield path


_CHUNK_SIZE = 64 * 1024


def _update_with_file_bytes(path: Path, digest: "hashlib._Hash") -> None:
    """Feed a file's bytes into `digest` in 64 KB chunks so a large asset
    (source maps, fonts, images under public/) does not blow memory."""
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK_SIZE), b""):
            digest.update(chunk)


def source_fingerprint(frontend_dir: Path) -> str:
    """A stable hash over every build input's relative path, size and content hash.

    Content, not mtime: git does not preserve mtimes and frontend/dist ships in
    the repo, so a fresh clone would otherwise always look stale. Order is
    deterministic via the sorted rglob in _iter_source_files."""
    digest = hashlib.sha256()
    for path in _iter_source_files(frontend_dir):
        stat = path.stat()
        digest.update(path.relative_to(frontend_dir).as_posix().encode("utf-8"))
        digest.update(str(stat.st_size).encode("ascii"))
        _update_with_file_bytes(path, digest)
    return digest.hexdigest()


def _stamp_path(frontend_dir: Path) -> Path:
    return frontend_dir / "dist" / _STAMP_NAME


def dist_is_stale(frontend_dir: Path) -> bool:
    """True when the build output is missing, the stamp is missing/unreadable,
    or the stamped fingerprint no longer matches the source tree."""
    if not (frontend_dir / "dist" / "index.html").is_file():
        return True
    try:
        stamped = json.loads(_stamp_path(frontend_dir).read_text("utf-8"))["fingerprint"]
    except (OSError, ValueError, KeyError, TypeError):
        # TypeError: a stamp holding valid non-object JSON (e.g. "[1,2]").
        return True
    try:
        current = source_fingerprint(frontend_dir)
    except OSError:
        # A watched file vanished or became unreadable mid-scan (permission,
        # race with `vite dev`): treat as stale, same as a bad stamp.
        return True
    return stamped != current


def write_build_stamp(frontend_dir: Path) -> None:
    """Record the current source fingerprint next to the fresh build."""
    stamp = _stamp_path(frontend_dir)
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(
        json.dumps({"fingerprint": source_fingerprint(frontend_dir)}),
        encoding="utf-8",
    )
