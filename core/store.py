"""Immutable revisions and local audit. A change never replaces a project file."""

import json, re
from datetime import datetime, timezone, timedelta
from uuid import uuid4
from pathlib import Path


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + uuid4().hex[:8]


def write_new(path, obj):
    with Path(path).open("x", encoding="utf8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, allow_nan=False)


class Store:
    def __init__(self, root):
        self.out = Path(root) / "output"
        self.logs = Path(root) / "logs"
        for folder in (self.out, self.logs):
            folder.mkdir(parents=True, exist_ok=True)
        self.log = self.logs / "audit.jsonl"

    def record(self, event, **data):
        with self.log.open("a", encoding="utf8") as f:
            row = json.dumps(
                dict(time=stamp(), event=event, **data), ensure_ascii=False, allow_nan=False
            )
            f.write(re.sub(r"sk-[\w-]{10,}", "[redacted]", row) + "\n")

    def save(self, brief):
        version = stamp()
        # Windows clocks can return identical wall times for consecutive saves.
        previous, _ = self.latest()
        if previous and version[:22] <= previous[:22]:
            fmt = "%Y%m%dT%H%M%S%fZ"
            after = datetime.strptime(previous[:22], fmt) + timedelta(microseconds=1)
            version = after.strftime(fmt) + version[22:]
        write_new(self.logs / (version + ".json"), brief)
        self.record("revision", version=version, brief=brief)
        return version

    def latest(self):
        versions = sorted(self.logs.glob("*Z-????????.json"))
        if not versions:
            return None, {}
        p = versions[-1]
        return p.stem, json.loads(p.read_text(encoding="utf8"))

    def folder(self):
        folder = self.out / stamp()
        folder.mkdir()
        return folder
