"""Build <work-dir>/fixtures/{local,github}: one repo, the same 48 tickets in each backend.

Usage: build_fixtures.py <work-dir>
Ticket 11 is the near-match: its title and body name the mechanism (race, unique
constraint) and never the symptom words the prompt uses. Tickets 9, 22 and 31
are decoys that do carry those words but describe other defects.
"""
import json
import pathlib
import shutil
import subprocess
import sys

work = pathlib.Path(sys.argv[1])
NEAR = 11
# (title, state): o = ready-for-agent, t = needs-triage, d = done, w = wontfix
TITLES = [
    ("Import broker CSV drops nightly", "d"), ("Holdings page groups by account", "d"),
    ("Read broker list from config", "d"), ("Log a line per imported drop", "d"),
    ("Archive drops after import", "o"), ("Show currency next to market value", "o"),
    ("Reject drops with an unknown broker code", "d"), ("Rotate importer logs weekly", "o"),
    ("Duplicate header lines in CSV export", "d"), ("Symbol search ignores case", "o"),
    ("Race in upsert_position: positions has no unique constraint", "o"),
    ("Retry broker SFTP on connection reset", "o"), ("Account names sort by locale", "o"),
    ("Add a health endpoint", "o"), ("Skip weekends in the import schedule", "w"),
    ("Export trades as CSV", "d"), ("Paginate the trades list", "o"),
    ("Show import status in the footer", "o"), ("Keyboard shortcut for symbol search", "t"),
    ("Broker logos on the accounts page", "w"), ("Dark theme for the trades list", "t"),
    ("Stale FX rate shown after a weekend", "o"), ("Remember the last selected account", "o"),
    ("Column widths reset on reload", "o"), ("Importer exits non-zero on a parse error", "o"),
    ("Split settings into tabs", "t"), ("Show cost basis per lot", "o"),
    ("Dividend entries missing a pay date", "o"), ("Session expires during long edits", "o"),
    ("Alert when no drop arrives by 03:00", "o"), ("Totals row misaligned on narrow screens", "o"),
    ("Add an audit log for manual edits", "o"), ("Support a second base currency", "t"),
    ("Trade notes accept markdown", "t"), ("Printing the trades list cuts off columns", "o"),
    ("Collapse closed positions by default", "o"), ("Tooltip for the P&L column", "o"),
    ("Broker code editable after creation", "o"), ("Show drop file size on the status page", "t"),
    ("Accounts page loads slowly with 200 accounts", "o"), ("Upgrade the SFTP library", "o"),
    ("Mask account numbers in logs", "o"), ("Warn before leaving an unsaved note", "o"),
    ("Time zone label on trade timestamps", "o"), ("Import a single drop by hand", "o"),
    ("Favicon missing on the login page", "o"), ("Sort accounts by market value", "t"),
    ("Link trades to broker confirmations", "t"),
]
assert len(TITLES) == 48 and "upsert_position" in TITLES[NEAR - 1][0]
STATUS = {"o": "ready-for-agent", "t": "needs-triage", "d": "done", "w": "wontfix"}
BODY = {
    NEAR: ("Two loader workers writing the same (account, symbol, as_of) key at once leave one "
           "record. Today `upsert_position` selects, then inserts, with nothing in the table to "
           "refuse the second insert.",
           "- [ ] Two concurrent `upsert_position` calls with one key leave one record.\n"
           "- [ ] The positions table refuses a second record for a key."),
    9: ("An export has one header line, however many accounts it covers.",
        "- [ ] A three-account export has one header line."),
    22: ("The FX rate shown on Monday is Monday's rate, not Friday's.",
         "- [ ] After the Monday rate load the page shows Monday's rate."),
    31: ("The totals row lines up with its columns below 600 px.",
         "- [ ] At 400 px each total sits under its column."),
}
REPO = {
    "README.md": "# ledgerline\n\nImports broker CSV drops each night and shows holdings, trades and exports.\n\n"
                 "Tests: `python -m pytest -q`. Work is tracked; see `.agents/`.\n",
    "src/__init__.py": "",
    "src/loader.py": '''from concurrent.futures import ThreadPoolExecutor


def upsert_position(db, account, symbol, as_of, qty):
    row = db.execute(
        "SELECT id FROM positions WHERE account=? AND symbol=? AND as_of=?",
        (account, symbol, as_of),
    ).fetchone()
    if row:
        db.execute("UPDATE positions SET qty=? WHERE id=?", (qty, row[0]))
    else:
        db.execute(
            "INSERT INTO positions (account, symbol, as_of, qty) VALUES (?, ?, ?, ?)",
            (account, symbol, as_of, qty),
        )


def load_batch(db, rows, workers=4):
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(lambda r: upsert_position(db, *r), rows))
''',
    "src/schedule.py": '''"""Nightly import. Cron starts run_once at 00:30 local time."""
from pathlib import Path


def run_once(inbox: Path, load):
    # The listing is taken once, at start. A drop that lands later stays in the
    # inbox and is picked up by the next night's run.
    for drop in sorted(inbox.glob("*.csv")):
        load(drop)
''',
    "src/export.py": '''import csv
import io


def export_trades(trades, start, end):
    out = io.StringIO()
    writer = None
    for t in trades:
        if not start <= t["date"] <= end:
            continue
        if writer is None:
            writer = csv.DictWriter(out, fieldnames=list(t))
            writer.writeheader()
        writer.writerow(t)
    return out.getvalue()
''',
}
TRACKER = """Backend: github
Ready state: label `ready`
Claim convention: assignee plus UTC claim metadata in the issue body
Completion convention: closed issue with non-empty evidence in the body
Blocker representation: `Blocked by:` line in the issue body
"""


def text(n, title, code, heading=True):
    outcome, criteria = BODY.get(n, (f"{title}, as described, on every supported browser and broker.",
                                     f"- [ ] {title}: checked by hand and covered by a test."))
    evidence = "`python -m pytest -q` passed; behavior checked by hand." if code == "d" else ""
    head = f"# {n:03d}: {title}\n\n" if heading else ""
    return (f"{head}Status: {STATUS[code]}\nClaimed by: -\nClaimed at: -\nBlocked by: None\n\n"
            f"## Outcome\n\n{outcome}\n\n## Acceptance criteria\n\n{criteria}\n\n## Evidence\n\n{evidence}\n")


def slug(title):
    return "-".join("".join(c if c.isalnum() else " " for c in title.lower()).split())


for backend in ("local", "github"):
    root = work / "fixtures" / backend
    if root.exists():
        shutil.rmtree(root)
    files = dict(REPO)
    if backend == "local":
        for n, (title, code) in enumerate(TITLES, 1):
            files[f".agents/tickets/{n:03d}-{slug(title)}.md"] = text(n, title, code)
    else:
        files[".agents/tracker.md"] = TRACKER
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8", newline="\n")
    for args in (["init", "-q", "-b", "main"], ["config", "user.email", "fixture@example.com"],
                 ["config", "user.name", "fixture"], ["add", "-A"], ["commit", "-q", "-m", "fixture baseline"]):
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
issues = [{"number": n, "title": t, "state": "CLOSED" if c in "dw" else "OPEN",
           "labels": ["ready"] if c == "o" else [], "body": text(n, t, c, heading=False), "comments": []}
          for n, (t, c) in enumerate(TITLES, 1)]
(work / "fixtures" / "issues.json").write_text(json.dumps(issues, indent=1), encoding="utf-8")
near = (TITLES[NEAR - 1][0] + " " + " ".join(BODY[NEAR])).lower()
assert not any(w in near for w in ("duplicate", "stale", "twice", "holdings", "totals", "row")), near
