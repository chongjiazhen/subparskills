"""Build <work-dir>/fixture-<arm>: a small repo whose .claude/skills holds the catalog.

Usage: build_fixture.py <work-dir> <arm> <skills-dir>
"""
import pathlib
import shutil
import subprocess
import sys

work, arm, skills = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
root = work / f"fixture-{arm}"
FILES = {
    "AGENTS.md": """# orderfeed

Python service that turns broker CSV drops into normalized order events.

- Tests: `python -m pytest -q`.
- `src/ingest.py` reads drops, `src/publish.py` writes events.
- Money is integer cents everywhere.
""",
    "CLAUDE.md": """# orderfeed

Read AGENTS.md first.

- Fixtures under `tests/fixtures/` are real drops with ids scrambled; never regenerate them.
""",
    "README.md": "# orderfeed\n\nTurns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.\n",
    "src/__init__.py": "",
    "src/ingest.py": """import csv


def read_drop(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return [dict(r, cents=int(r["cents"])) for r in csv.DictReader(fh)]
""",
    "src/publish.py": """import json


def publish(events, out):
    seen = set()
    for e in events:
        if e["id"] in seen:
            continue
        seen.add(e["id"])
        out.write(json.dumps(e, sort_keys=True) + "\\n")
""",
}
for rel, body in FILES.items():
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8", newline="\n")
shutil.copytree(skills, root / ".claude" / "skills")
for args in (["init", "-q", "-b", "main"], ["config", "user.email", "fixture@example.com"],
             ["config", "user.name", "fixture"], ["add", "-A"], ["commit", "-q", "-m", "fixture baseline"]):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
