"""
Purpose: Verify the frontend-build staleness check: dist is considered stale
         when the build output is missing, the stamp is missing or unreadable,
         or a watched source file changed; and fresh right after write_build_stamp.
Inputs:  a synthetic frontend tree built under tmp_path.
Outputs: pytest assertions.
"""
import json
import os
import time

import pytest

from app.core.frontend_build import (
    dist_is_stale,
    source_fingerprint,
    write_build_stamp,
)


def _make_frontend(tmp_path, *, with_dist=True):
    fe = tmp_path / "frontend"
    (fe / "src").mkdir(parents=True)
    (fe / "src" / "main.tsx").write_text("export const x = 1\n", encoding="utf-8")
    (fe / "package.json").write_text('{"name":"f"}', encoding="utf-8")
    (fe / "index.html").write_text("<!doctype html>", encoding="utf-8")
    if with_dist:
        (fe / "dist").mkdir()
        (fe / "dist" / "index.html").write_text("<!doctype html>", encoding="utf-8")
    return fe


def test_stale_when_dist_index_missing(tmp_path):
    fe = _make_frontend(tmp_path, with_dist=False)
    assert dist_is_stale(fe) is True


def test_stale_when_stamp_missing(tmp_path):
    fe = _make_frontend(tmp_path)
    assert dist_is_stale(fe) is True


def test_fresh_after_write_build_stamp(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    assert dist_is_stale(fe) is False


def test_stale_after_source_file_changes(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    src = fe / "src" / "main.tsx"
    src.write_text("export const x = 2\n", encoding="utf-8")
    future = src.stat().st_mtime + 1000
    os.utime(src, (future, future))
    assert dist_is_stale(fe) is True


def test_stale_when_stamp_unreadable(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    (fe / "dist" / ".build-stamp").write_text("not json", encoding="utf-8")
    assert dist_is_stale(fe) is True


def test_stale_when_stamp_is_json_array(tmp_path):
    # Valid JSON but not an object: ["fingerprint"] raises TypeError, not KeyError.
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    (fe / "dist" / ".build-stamp").write_text("[1, 2]", encoding="utf-8")
    assert dist_is_stale(fe) is True


def test_fresh_after_mtime_bump_without_content_change(tmp_path):
    # Clean-clone scenario: git restores file content but not mtimes. Bumping
    # every watched file's mtime into the future with no content change must
    # NOT look stale. Fails on the old st_mtime_ns fingerprint; passes on the
    # content-hash one.
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    future = time.time() + 1_000_000
    for rel in ("src/main.tsx", "package.json", "index.html"):
        os.utime(fe / rel, (future, future))
    assert dist_is_stale(fe) is False


def test_stale_when_a_single_byte_changes(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    src = fe / "src" / "main.tsx"
    # Same byte length as "export const x = 1\n"; only one byte differs.
    src.write_text("export const x = 2\n", encoding="utf-8")
    assert dist_is_stale(fe) is True


def test_write_build_stamp_is_idempotent(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    first = (fe / "dist" / ".build-stamp").read_text(encoding="utf-8")
    write_build_stamp(fe)
    assert (fe / "dist" / ".build-stamp").read_text(encoding="utf-8") == first
    assert json.loads(first)["fingerprint"] == source_fingerprint(fe)
