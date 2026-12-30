"""One cell: a fresh `claude -p` session on a copy of a fixture, then its git diff.

Usage: run.py <work-dir> <model> <arm> <scenario> <rep>
<work-dir> holds fixtures/ (build_fixtures.py) and arms/<arm>/diagnose.

Isolation and redaction follow report-intake-ab-2026-12-24/harness/run.py: no
user settings, hooks, plugins, MCP servers, memory or CLAUDE.md, and an empty
HOME. The CLI uses its own login; no credential is read or copied.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
work = pathlib.Path(sys.argv[1]).resolve()
model, arm, sc, rep = sys.argv[2:6]
name = f"{model}-{arm}-{sc}-{rep}"
cell, out = work / "cells" / name, work / "results"
if cell.exists():
    sys.exit(f"cell exists: {cell}")
out.mkdir(parents=True, exist_ok=True)
(work / "home").mkdir(exist_ok=True)
shutil.copytree(work / "fixtures" / sc, cell)
shutil.copytree(work / "arms" / arm / "diagnose", cell / ".claude" / "skills" / "diagnose")

env = {k: v for k, v in os.environ.items() if not re.match(r"(CLAUDE|GH_|GITHUB_|BASH_ENV)", k, re.I)}
env.update(HOME=str(work / "home"), CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", CLAUDE_CODE_DISABLE_CLAUDE_MDS="1")


def path_re(p):
    drive, *rest = pathlib.Path(p).parts
    sep = r"(?:\\\\|\\|/)+"
    return re.compile(rf"(?:{drive[0]}:|/{drive[0]}){sep}" + sep.join(map(re.escape, rest)), re.I)


SUBS = [(path_re(cell), "<cell>"), (path_re(work), "<work>"), (path_re(pathlib.Path.home()), "~"),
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


prompt = (HERE.parent / "prompts" / f"{sc}.txt").read_text(encoding="utf-8")
proc = subprocess.run(
    [shutil.which("claude"), "-p", "--model", model, "--setting-sources", "project,local", "--strict-mcp-config",
     "--no-session-persistence", "--dangerously-skip-permissions", "--tools", "Bash,Read,Write,Edit,Glob,Grep,Skill",
     "--output-format", "stream-json", "--verbose"],
    cwd=cell, env=env, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=540)
lines = []
for line in proc.stdout.splitlines():
    ev = json.loads(line)
    if ev.get("type") == "rate_limit_event":
        continue
    if ev.get("subtype") == "init":
        ev = {k: v for k, v in ev.items() if k not in DROP_INIT}
    lines.append(json.dumps(scrub(ev), ensure_ascii=False))
(out / f"{name}.stream.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
subprocess.run(["git", "-C", str(cell), "add", "-A"], check=True, capture_output=True)
diff = subprocess.run(["git", "-C", str(cell), "diff", "HEAD"], capture_output=True, text=True, encoding="utf-8").stdout
(out / f"{name}.diff").write_text(scrub(diff), encoding="utf-8", newline="\n")
print(name, "rc", proc.returncode, scrub(proc.stderr[-300:]))
