"""Keeps one patched test image up to date without copying 4 GB every time.

test_disc.update(source, image, {disc path: bytes}) puts the original bytes back wherever the last run changed
something, then writes the new changes. The list of changes is kept in <image>.changes.json."""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "worlds", "gtavcs_ps2", "patching"))
import iso_patcher  # noqa: E402


def update(source: str, image: str, files: dict) -> int:
    note = image + ".changes.json"
    if os.path.normcase(os.path.abspath(source)) == os.path.normcase(os.path.abspath(image)):
        raise SystemExit("the test image must not be the original")
    if not os.path.exists(image) or os.path.getsize(image) != os.path.getsize(source) or not os.path.exists(note):
        shutil.copyfile(source, image)
        with open(note, "w") as f:
            json.dump([], f)
    with open(source, "rb") as original, open(image, "r+b") as test:
        disc = iso_patcher.Disc(original, os.path.getsize(source))
        iso_patcher.quick_check(disc, iso_patcher.GTAVCS_USA)
        edits, _ = iso_patcher.plan(disc, files)
        with open(note) as f:
            old = json.load(f)
        for at, size in old:
            original.seek(at)
            test.seek(at)
            test.write(original.read(size))
        with open(note, "w") as f:
            json.dump(old + [[at, len(data)] for at, data in edits], f)
        for at, data in edits:
            test.seek(at)
            test.write(data)
        with open(note, "w") as f:
            json.dump([[at, len(data)] for at, data in edits], f)
    return len(edits)
