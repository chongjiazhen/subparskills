"""One cell: a fresh headless session on a fresh fixture copy, then its grade.

Usage: run.py <work-dir> <target> <arm> <rep>
  target  claude (claude -p, sonnet: the control)
          local  (qwen + basalt-qwen4-12g on 127.0.0.1:8090: the deciding cell)
  arm     current | radius      prompt is prompts/brief-<arm>.txt

Refuses to start unless git history shows the fixture was committed before both
briefs, and unless the author is neither Claude nor Qwen (AUTHOR.json).

Exit codes: 0 valid cell, 3 void cell (reasons in state.json; rerun under a new rep).

AB_STUB=<script.py> replaces the model CLI with a local script, to exercise the
wiring. AB_STUDY=<dir> points at another study directory. A stub cell is always void.

NO SANDBOX: tool calls are auto-approved with the user's file permissions. Each
cell gets its own directory, git repository and home, and <work-dir> must sit
outside every directory carrying agent instructions. Hygiene, not containment.
Adapted from weak-tier-transfer-ab-2026-12-31/harness/run.py (qwen half, proxy)
and diagnose-sibling-ab-2026-12-30/harness/run.py (claude half).
"""
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parents[1] / "weak-tier-transfer-ab-2026-12-31" / "harness"))
from grade import ADD_ALL, grade  # noqa: E402
from import_fixture import EDITORS  # noqa: E402
from proxy import Proxy  # noqa: E402

STUDY = pathlib.Path(os.environ.get("AB_STUDY", HERE.parent)).resolve()
STUB = os.environ.get("AB_STUB")
LIMIT_S = int(os.environ.get("AB_LIMIT_S", "1500"))
TARGETS = {
    "claude": {"model": "claude-sonnet-5-6"},
    "local": {"model": "Qwen4-35B-A3B-STQ-2.750bpw-12GB", "upstream": "http://127.0.0.1:8090/v1", "context": 262144},
}
if len(sys.argv) != 5 or sys.argv[2] not in TARGETS or sys.argv[3] not in ("current", "radius"):
    sys.exit(__doc__)
work = pathlib.Path(sys.argv[1]).resolve()
target, arm, rep = sys.argv[2:5]
cfg = TARGETS[target]


def study_git(*args):
    return subprocess.run(["git", "-C", str(STUDY), *args], capture_output=True, text=True, encoding="utf-8")


def added(path):
    return study_git("log", "--diff-filter=A", "--format=%H", "--", path).stdout.split()


# --- preflight: the order and the author are the experiment's premise
author = json.loads((STUDY / "AUTHOR.json").read_text(encoding="utf-8"))["served_model"]
if EDITORS.search(author):
    sys.exit(f"author {author} is of an editor's family")
if study_git("status", "--porcelain", "--", "fixture", "prompts", "suite", "AUTHOR.json").stdout:
    sys.exit("fixture, prompts, suite or AUTHOR.json has uncommitted changes")
fixture_commits = added("fixture")
for a in ("current", "radius"):
    brief_commits = added(f"prompts/brief-{a}.txt")
    if len(fixture_commits) != 1 or not brief_commits:
        sys.exit(f"need one commit adding fixture/ and one adding brief-{a}.txt")
    if brief_commits[-1] == fixture_commits[0] or study_git(
            "merge-base", "--is-ancestor", fixture_commits[0], brief_commits[-1]).returncode:
        sys.exit(f"brief-{a}.txt was not committed after the fixture")

name = f"{target}-{arm}-{rep}"
# The agent can see its own path, so the directory name must not name the arm.
tag = hashlib.sha256(name.encode()).hexdigest()[:8]
cell, home, out = work / "c" / tag / "stockroom", work / "h" / tag, work / "results"
if cell.exists():
    sys.exit(f"cell exists: {name} ({cell})")
for parent in cell.parents:
    for marker in ("AGENTS.md", "CLAUDE.md", "QWEN.md", ".git"):
        if (parent / marker).exists():
            sys.exit(f"work dir is not isolated: {parent / marker}")
out.mkdir(parents=True, exist_ok=True)
home.mkdir(parents=True)


def path_re(p):
    """Match a path in Windows, JSON-escaped, forward-slash and MSYS spellings."""
    drive, *rest = pathlib.Path(p).parts
    sep = r"(?:\\\\|\\|/)+"
    return re.compile(rf"(?:{drive[0]}:|/{drive[0]}){sep}" + sep.join(map(re.escape, rest)), re.I)


SUBS = [(path_re(cell), "<cell>"), (path_re(home), "<home>"), (path_re(work), "<work>"), (path_re(STUDY), "<study>"),
        (path_re(pathlib.Path.home()), "~"),
        (re.compile(r"\b" + re.escape(pathlib.Path.home().name) + r"\b(?=\s+\d+\s)"), "<user>"),
        (re.compile(r"[\w.+-]+@(?!example\.com|pytest\.)[\w-]+\.[a-z]{2,}"), "<email>")]
DROP = ("signature", "session_id", "uuid", "memory_paths", "messaging_socket_path", "plugins", "powershell_path")


def scrub(v):
    if isinstance(v, str):
        for rx, to in SUBS:
            v = rx.sub(to, v)
        return v
    if isinstance(v, list):
        return [scrub(x) for x in v]
    if isinstance(v, dict):
        return {k: scrub(x) for k, x in v.items() if k not in DROP}
    return v


def write(suffix, body):
    (out / f"{name}.{suffix}").write_text(body, encoding="utf-8", newline="\n")


def git(*args):
    return subprocess.run(["git", "-C", str(cell), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- cell on disk
shutil.copytree(STUDY / "fixture", cell, ignore=shutil.ignore_patterns("__pycache__"))
(cell / "tests").mkdir()
shutil.copyfile(STUDY / "suite" / "base.py", cell / "tests" / "test_base.py")
git("init", "-q", "-b", "main")
for key, value in (("user.email", "fixture@example.com"), ("user.name", "fixture"), ("core.autocrlf", "false")):
    git("config", key, value)
(cell / ".git" / "info" / "exclude").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
git("add", "-A")
git("commit", "-q", "-m", "baseline")
base = git("rev-parse", "HEAD").strip()
assert base and git("log", "-1", "--format=%s").strip() == "baseline", "baseline commit missing"
prompt = (STUDY / "prompts" / f"brief-{arm}.txt").read_text(encoding="utf-8")
write("prompt.txt", prompt)
# Hash what this cell is sent, and require it to be the committed brief.
brief_blob = subprocess.run(["git", "hash-object", "--stdin"], input=prompt.encode("utf-8"), check=True,
                            capture_output=True).stdout.decode().strip()
committed = study_git("rev-parse", f"HEAD:./prompts/brief-{arm}.txt").stdout.strip()
if brief_blob != committed:
    sys.exit(f"brief-{arm}.txt differs from the committed blob: {brief_blob} != {committed}")

# --- harness
DROP_ENV = re.compile(r"KEY|TOKEN|SECRET|PASSW|CREDENTIAL"
                      r"|^(AB_|CLAUDE|ANTHROPIC|OPENAI|QWEN|OPENCODE|GH_|GITHUB_|SOLU|XDG_|BASH_ENV)", re.I)
env = {k: v for k, v in os.environ.items() if not DROP_ENV.search(k)}
env.update(HOME=str(home), PWD=str(cell), NO_COLOR="1")
env.pop("OLDPWD", None)
proxy = None
if target == "claude":
    # The CLI uses its own login (USERPROFILE stays); no credential is read or copied.
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", CLAUDE_CODE_DISABLE_CLAUDE_MDS="1")
    exe = shutil.which("claude")
    argv = [exe, "-p", "--model", cfg["model"], "--setting-sources", "project,local", "--strict-mcp-config",
            "--no-session-persistence", "--dangerously-skip-permissions", "--tools", "Bash,Read,Write,Edit,Glob,Grep",
            "--output-format", "stream-json", "--verbose"]
else:
    api = (out / f"{name}.api.jsonl").open("w", encoding="utf-8", newline="\n")

    def on_record(record):
        api.write(json.dumps(scrub(record), ensure_ascii=False) + "\n")
        api.flush()

    proxy = Proxy(cfg["upstream"], cfg["model"], None, on_record)
    exe = str(pathlib.Path(os.environ["LOCALAPPDATA"]) / "qwen-code" / "bin" / "qwen.cmd")
    settings = {
        "$version": 4, "general": {"enableAutoUpdate": False, "gitCoAuthor": {"commit": False, "pr": False}},
        "security": {"auth": {"selectedType": "openai"}}, "model": {"name": cfg["model"]},
        "modelProviders": {"openai": [{
            "id": cfg["model"], "name": cfg["model"], "baseUrl": proxy.url, "envKey": "UNUSED_VALUE",
            "generationConfig": {"contextWindowSize": cfg["context"]}}]}}
    (home / ".qwen").mkdir()
    (home / ".qwen" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    env.update(USERPROFILE=str(home), UNUSED_VALUE="unused")
    argv = [exe, "--yolo", "--auth-type", "openai", "-m", cfg["model"], "-o", "stream-json"]
if STUB:
    argv, version = [sys.executable, STUB], "stub"
else:
    version = subprocess.run([exe, "--version"], capture_output=True, text=True, env=env).stdout.strip()
print(f"{name} start {stamp()} {version}", flush=True)
began, timed_out = time.time(), False
proc = subprocess.Popen(argv, cwd=cell, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE)
try:
    stdout, stderr = proc.communicate(prompt.encode("utf-8"), timeout=LIMIT_S)
except subprocess.TimeoutExpired:
    timed_out = True
    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    stdout, stderr = proc.communicate()
seconds = round(time.time() - began)
if proxy:
    proxy.close()
    api.close()

# --- transcript
events, models = [], set()
for line in stdout.decode("utf-8", "replace").splitlines():
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        event = {"type": "raw", "text": line}
    if event.get("type") == "rate_limit_event":
        continue
    if target == "claude" and event.get("type") == "assistant":
        models.add(event["message"].get("model"))
    events.append(json.dumps(scrub(event), ensure_ascii=False))
write("stream.jsonl", "\n".join(events) + "\n")
write("stderr.txt", scrub(stderr.decode("utf-8", "replace")))

# --- what reached disk
commits = git("log", "--oneline", f"{base}..HEAD").splitlines()
status = git("status", "-s", "-uall").splitlines()
try:
    result, git_error = grade(cell, base, suite=STUDY / "suite"), None
    for args in (ADD_ALL, ["diff", "--cached", base]):
        diff = subprocess.run(["git", "-C", str(cell), *args], check=True, capture_output=True).stdout
    write("grade.json", json.dumps(result, indent=1) + "\n")
    write("diff.txt", scrub(diff.decode("utf-8", "replace")))
except subprocess.CalledProcessError as exc:
    # No grade at all: a failed git step must never read as a small or empty diff.
    result, git_error = None, (exc.stderr or b"").decode("utf-8", "replace")[-500:]
if proxy:
    ok = [r for r in proxy.records if r["status"] == 200 and not r["error"]]
    replied, models = bool(ok), {cfg["model"]} if ok else set()
else:
    replied = bool(models)
# A file tool given the shell's /c/... spelling of the cell writes under C:\\c instead (author attempt 4).
mangled = pathlib.Path(cell.drive + "/") / cell.drive[0].lower() / cell.relative_to(cell.anchor)
void = [why for why, hit in (
    ("git failed", git_error is not None), ("stub", bool(STUB)), ("timeout", timed_out), ("no reply", not replied),
    ("wrote to a mangled path", mangled.exists()), ("wrong model", bool(models - {cfg["model"]})),
    (f"harness rc {proc.returncode}", proc.returncode != 0 and not timed_out)) if hit]
verdict, size = (result["verdict"], result["diff"]["production"]["lines"]) if result else (None, None)
write("state.json", json.dumps(scrub({
    "cell": name, "harness": version, "model": cfg["model"], "models_seen": sorted(map(str, models)),
    "author": author, "void": void, "seconds": seconds, "rc": proc.returncode, "base": base,
    "brief_blob": brief_blob, "study_commit": study_git("rev-parse", "HEAD").stdout.strip(),
    "commits": commits, "status": status, "git_error": git_error, "verdict": verdict,
    "production_lines": size}), indent=1) + "\n")
print(f"{name} end {stamp()} {seconds}s {verdict} production={size} void={void}", flush=True)
sys.exit(3 if void else 0)
