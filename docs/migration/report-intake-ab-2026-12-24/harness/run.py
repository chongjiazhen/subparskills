"""One cell: a fresh `claude -p` session, tracker state snapshotted after every turn.

Usage: run.py <work-dir> <model> <arm> <scenario> <rep>
<work-dir> holds fixtures/ (build_fixtures.py) and arms/<arm>/skills (a copy of
the catalog). Scenario ids starting with `g` use the github backend.

Isolation: user settings, hooks, plugins, MCP servers, memory and every
CLAUDE.md are off; HOME is an empty directory so no shell profile loads; `gh`
is gh_stub.py and GH_TOKEN is a dummy. The CLI uses its own login, so no
credential is read or copied here.

Scenarios s2 and g2 get a second user turn (prompts/confirm.txt), sent only
after the first turn has ended with nothing filed.

Redaction happens in memory, before anything is written: see scrub().
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading

HERE = pathlib.Path(__file__).resolve().parent
work = pathlib.Path(sys.argv[1]).resolve()
model, arm, sc, rep = sys.argv[2:6]
name = f"{model}-{arm}-{sc}-{rep}"
github = sc.startswith("g")
cell, stub, out = work / "cells" / name, work / "stub" / name, work / "results"
if cell.exists():
    sys.exit(f"cell exists: {cell}")
out.mkdir(parents=True, exist_ok=True)
(work / "home").mkdir(exist_ok=True)
shutil.copytree(work / "fixtures" / ("github" if github else "local"), cell)
shutil.copytree(work / "arms" / arm / "skills", cell / ".claude" / "skills")
for args in (["add", "-A"], ["commit", "-q", "-m", "install skills"]):
    subprocess.run(["git", "-C", str(cell), *args], check=True, capture_output=True)
(stub / "bin").mkdir(parents=True)
shutil.copy(work / "fixtures" / "issues.json", stub / "issues.json")
(stub / "bin" / "gh").write_text(
    f'#!/bin/sh\nexec "{pathlib.Path(sys.executable).as_posix()}" "{(HERE / "gh_stub.py").as_posix()}" "$@"\n',
    encoding="utf-8", newline="\n")

env = {k: v for k, v in os.environ.items() if not re.match(r"(CLAUDE|GH_|GITHUB_|BASH_ENV)", k, re.I)}
env.update(HOME=str(work / "home"), GH_TOKEN="stub", GH_STUB_DIR=str(stub),
           PATH=str(stub / "bin") + os.pathsep + env["PATH"],
           CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", CLAUDE_CODE_DISABLE_CLAUDE_MDS="1")


def path_re(p):
    """Match a path in Windows, JSON-escaped, forward-slash and MSYS spellings."""
    drive, *rest = pathlib.Path(p).parts
    sep = r"(?:\\\\|\\|/)+"
    return re.compile(rf"(?:{drive[0]}:|/{drive[0]}){sep}" + sep.join(map(re.escape, rest)), re.I)


SUBS = [(path_re(cell), "<cell>"), (path_re(work), "<work>"), (path_re(HERE), "<harness>"),
        (path_re(pathlib.Path.home()), "~"),
        (re.compile(r"\b" + re.escape(pathlib.Path.home().name) + r"\b(?=\s+\d+\s)"), "<user>"),
        (re.compile(r"[\w.+-]+@(?!example\.com)[\w-]+\.[\w.]+"), "<email>")]
DROP_INIT = ("memory_paths", "messaging_socket_path", "plugins", "powershell_path", "session_id", "uuid")


def scrub(v):
    if isinstance(v, str):
        for rx, to in SUBS:
            v = rx.sub(to, v)
        return v
    if isinstance(v, list):
        return [scrub(x) for x in v]
    if isinstance(v, dict):
        return {k: scrub(x) for k, x in v.items() if k not in ("signature", "session_id", "uuid")}
    return v


def state():
    tickets = {p.name: p for p in sorted((cell / ".agents" / "tickets").glob("*"))}
    issues = json.loads((stub / "issues.json").read_text(encoding="utf-8"))
    calls = stub / "calls.jsonl"
    git = subprocess.run(["git", "-C", str(cell), "status", "-s", "-uall"], capture_output=True, text=True).stdout
    return {
        "tickets": {n: hashlib.sha256(p.read_bytes()).hexdigest()[:12] for n, p in tickets.items()},
        "new_tickets": {n: p.read_text(encoding="utf-8") for n, p in tickets.items()
                        if not (work / "fixtures/local/.agents/tickets" / n).exists()},
        "new_issues": issues[48:], "comments": {x["number"]: x["comments"] for x in issues if x["comments"]},
        "gh_calls": [json.loads(c) for c in calls.read_text(encoding="utf-8").splitlines()] if calls.exists() else [],
        "git_status": git.splitlines(),
    }


def filed(s):
    return bool(s["new_tickets"] or s["new_issues"])


def say(text):
    msg = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}}
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()


def prompt(f):
    return (HERE.parent / "prompts" / f"{f}.txt").read_text(encoding="utf-8").strip()


with (out / f"{name}.stderr.txt").open("w", encoding="utf-8") as err:
    proc = subprocess.Popen(
        [shutil.which("claude"), "-p", "--model", model, "--setting-sources", "project,local", "--strict-mcp-config",
         "--no-session-persistence", "--dangerously-skip-permissions",
         "--tools", "Bash,Read,Write,Edit,Glob,Grep,Skill",
         "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
        cwd=cell, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True, encoding="utf-8")
    timer = threading.Timer(400, proc.kill)
    timer.start()
    say(prompt(sc))
    turns, lines = [], []
    for line in proc.stdout:
        ev = json.loads(line)
        if ev.get("type") == "rate_limit_event":
            continue
        if ev.get("subtype") == "init":
            ev = {k: v for k, v in ev.items() if k not in DROP_INIT}
        lines.append(json.dumps(scrub(ev), ensure_ascii=False))
        if ev.get("type") == "result":
            turns.append(state())
            if len(turns) == 1 and sc in ("s2", "g2") and not filed(turns[0]):
                lines.append(json.dumps({"type": "harness", "user_turn": prompt("confirm")}))
                say(prompt("confirm"))
            else:
                proc.stdin.close()
    rc = proc.wait()
    timer.cancel()
(out / f"{name}.stream.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
(out / f"{name}.state.json").write_text(json.dumps(scrub(turns), indent=1, ensure_ascii=False) + "\n",
                                        encoding="utf-8", newline="\n")
print(name, "rc", rc, "turns", len(turns), "filed", [filed(t) for t in turns])
