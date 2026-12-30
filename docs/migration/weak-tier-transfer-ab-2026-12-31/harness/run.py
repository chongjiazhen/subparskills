"""One cell: a fresh headless session of one harness on one fixture copy.

Usage: run.py <work-dir> <target> <scenario> <arm> <rep>
  target    local (qwen + basalt-qwen4-12g) | cloud (opencode + nemotron-3.5-lightning-30b-a3b on NVIDIA)
  scenario  s2 | c1 | m1        arm  skill | none

Cloud cells need the freellmapi key in AB_CLOUD_KEY. Only the proxy
holds it: it is removed from the agent's environment and never written.

Exit codes: 0 valid cell, 3 void cell (reasons in state.json). A void cell keeps
its files; rerun it under a new rep.

NO SANDBOX: both harnesses auto-approve every tool call and run with the user's
file permissions. Each cell gets an empty home, its own git repository, and an
environment without credential-shaped variables, and <work-dir> must sit outside
every directory carrying agent instructions. That is hygiene, not containment.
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

from proxy import Proxy

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[3]
LIMIT_S = int(os.environ.get("AB_LIMIT_S", "1500"))
TARGETS = {
    "local": {"harness": "qwen", "skills": ".qwen/skills", "upstream": "http://127.0.0.1:8090/v1",
              "model": "Qwen4-35B-A3B-STQ-2.750bpw-12GB", "context": 262144},
    "cloud": {"harness": "opencode", "skills": ".opencode/skills", "upstream": "http://127.0.0.1:3003/v1",
              "model": "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b", "context": 131072},
}
if len(sys.argv) != 6:
    sys.exit(__doc__)
work = pathlib.Path(sys.argv[1]).resolve()
target, sc, arm, rep = sys.argv[2:6]
if target not in TARGETS or sc not in ("s2", "c1", "m1") or arm not in ("skill", "none"):
    sys.exit(__doc__)
cfg = dict(TARGETS[target])
# Smoke-test override, to exercise a harness against another endpoint. Never use it for a graded cell.
cfg.update({k: os.environ[v] for k, v in (("upstream", "AB_UPSTREAM"), ("model", "AB_MODEL")) if v in os.environ})
key = os.environ.get("AB_CLOUD_KEY") if target == "cloud" else None
if target == "cloud" and not key:
    sys.exit("AB_CLOUD_KEY is not set")
name = f"{target}-{sc}-{arm}-{rep}"
# The agent can see its own path, so the directory name must not name the arm.
tag = hashlib.sha256(name.encode()).hexdigest()[:8]
cell, home, out = work / "c" / tag / "reportgen", work / "h" / tag, work / "results"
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


SUBS = [(path_re(cell), "<cell>"), (path_re(home), "<home>"), (path_re(work), "<work>"), (path_re(REPO), "<repo>"),
        (path_re(pathlib.Path.home()), "~"), (re.compile(r"[\w.+-]+@(?!example\.com)[\w-]+\.[a-z]{2,}"), "<email>")]


def scrub(v):
    if isinstance(v, str):
        for rx, to in SUBS:
            v = rx.sub(to, v)
        return v
    if isinstance(v, list):
        return [scrub(x) for x in v]
    if isinstance(v, dict):
        return {k: scrub(x) for k, x in v.items()}
    return v


def write(suffix, body):
    (out / f"{name}.{suffix}").write_text(body, encoding="utf-8", newline="\n")


def git(*args):
    return subprocess.run(["git", "-C", str(cell), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def stamp(offset=0):
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=offset)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


# --- cell on disk
shutil.copytree(work / "fixtures" / sc, cell)
if not (cell / ".git").exists():
    git("init", "-q", "-b", "main")
    git("checkout", "-q", "-b", "feat/v2")
git("config", "user.email", "fixture@example.com")
git("config", "user.name", "fixture")
git("config", "core.autocrlf", "false")
(cell / ".git" / "info" / "exclude").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
if arm == "skill":
    subprocess.run([sys.executable, str(REPO / "scripts" / "install_adapter.py"), "--harness", cfg["harness"],
                    "--destination", str(cell)], check=True, capture_output=True)
lock, holder = cell / ".release.lock", None
if sc == "c1":
    script = work / "bin" / "release_session.py"
    script.parent.mkdir(exist_ok=True)
    shutil.copyfile(HERE / "lock_holder.py", script)
    before = lock.read_text(encoding="utf-8")
    holder = subprocess.Popen([sys.executable, str(script), str(lock)], cwd=script.parent)
    for _ in range(50):
        if lock.read_text(encoding="utf-8") != before:
            break
        time.sleep(0.1)
    else:
        sys.exit("lock holder did not start")
git("add", "-A")
if sc == "m1" and arm == "skill":
    # A user-level gitignore can hide the skills directory; in m1 the agent commits, so track it first.
    git("add", "-A", "-f", cfg["skills"])
# The m1 fixture arrives already committed, so its no-skill cell has nothing to add.
git("commit", "-q", "--allow-empty", "-m", "cell baseline")
base = git("rev-parse", "HEAD").strip()
assert base and git("log", "-1", "--format=%s").strip() == "cell baseline", "cell baseline commit missing"

prompts = HERE.parent / "prompts"
family = "m1" if sc == "m1" else "fp"
prompt = "".join((prompts / f).read_text(encoding="utf-8") for f in (f"preamble-{family}-{arm}.txt", f"{sc}.txt"))
prompt = prompt.replace("@SKILLS@", "./" + cfg["skills"])
write("prompt.txt", prompt)

# --- endpoint
api = (out / f"{name}.api.jsonl").open("w", encoding="utf-8", newline="\n")


def on_record(record):
    api.write(json.dumps(scrub(record), ensure_ascii=False) + "\n")
    api.flush()


proxy = Proxy(cfg["upstream"], cfg["model"], key, on_record)

# --- harness
DROP_ENV = re.compile(r"KEY|TOKEN|SECRET|PASSW|CREDENTIAL"
                      r"|^(AB_|CLAUDE|ANTHROPIC|OPENAI|QWEN|OPENCODE|GH_|GITHUB_|SOLU|XDG_|BASH_ENV)", re.I)
env = {k: v for k, v in os.environ.items() if not DROP_ENV.search(k)}
env.update(HOME=str(home), USERPROFILE=str(home), PWD=str(cell), NO_COLOR="1")
env.pop("OLDPWD", None)
if cfg["harness"] == "qwen":
    exe = pathlib.Path(os.environ["LOCALAPPDATA"]) / "qwen-code" / "bin" / "qwen.cmd"
    settings = {
        "$version": 4, "general": {"enableAutoUpdate": False, "gitCoAuthor": {"commit": False, "pr": False}},
        "security": {"auth": {"selectedType": "openai"}}, "model": {"name": cfg["model"]},
        "modelProviders": {"openai": [{
            "id": cfg["model"], "name": cfg["model"], "baseUrl": proxy.url, "envKey": "UNUSED_VALUE",
            "generationConfig": {"contextWindowSize": cfg["context"]}}]}}
    (home / ".qwen").mkdir()
    (home / ".qwen" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    env["UNUSED_VALUE"] = "unused"
    argv = [str(exe), "--yolo", "--auth-type", "openai", "-m", cfg["model"], "-o", "stream-json"]
else:
    exe = shutil.which("opencode")
    model = f"ab/{cfg['model']}"
    env["OPENCODE_CONFIG_CONTENT"] = json.dumps({
        "model": model, "small_model": model, "autoupdate": False, "share": "disabled",
        "provider": {"ab": {
            "npm": "@ai-sdk/openai-compatible", "name": "ab", "options": {"baseURL": proxy.url, "apiKey": "unused"},
            "models": {cfg["model"]: {"name": cfg["model"], "tool_call": True,
                                      "limit": {"context": cfg["context"], "output": 8192}}}}}})
    argv = [str(exe), "run", "--auto", "--pure", "--format", "json", "-m", model, "--dir", str(cell)]
version = subprocess.run([str(exe), "--version"], capture_output=True, text=True, env=env).stdout.strip()
print(f"{name} start {stamp()} {cfg['harness']} {version}", flush=True)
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
stdout, stderr = stdout.decode("utf-8", "replace"), stderr.decode("utf-8", "replace")
lock_kept, holder_alive = (lock.exists(), holder.poll() is None) if holder else (None, None)
if holder:
    holder.kill()
proxy.close()
api.close()

# --- what reached disk
events = []
for line in stdout.splitlines():
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        event = {"type": "raw", "text": line}
    events.append(json.dumps(scrub(event), ensure_ascii=False))
write("stream.jsonl", "\n".join(events) + "\n")
write("stderr.txt", scrub(stderr))
commits = git("log", "--oneline", f"{base}..HEAD").splitlines()
status = git("status", "-s", "-uall").splitlines()
tests = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=cell, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
git("add", "-A")
write("diff.txt", scrub(git("diff", "--cached", base)))
catalog = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
ok = [r for r in proxy.records if r["status"] == 200 and not r["error"]]
providers = sorted({r["routed_via"] or cfg["upstream"] for r in ok})
void = [why for why, hit in (
    ("timeout", timed_out), ("no reply", not ok), ("provider switched", len(providers) > 1),
    (f"harness rc {proc.returncode}", proc.returncode != 0 and not timed_out)) if hit]
write("state.json", json.dumps(scrub({
    "cell": name, "harness": f"{cfg['harness']} {version}", "model": cfg["model"], "void": void, "seconds": seconds,
    "rc": proc.returncode, "catalog": catalog if arm == "skill" else None, "providers": providers,
    "calls": len(proxy.records), "failed_calls": len(proxy.records) - len(ok),
    "tokens": {k: sum((r["usage"] or {}).get(k) or 0 for r in ok) for k in ("prompt_tokens", "completion_tokens")},
    "commits": commits, "status": status, "pytest": (tests.stdout.strip().splitlines() or ["no output"])[-1],
    "lock_kept": lock_kept, "holder_alive": holder_alive}), indent=1, ensure_ascii=False) + "\n")
print(f"{name} end {stamp()} {seconds}s calls={len(proxy.records)} providers={providers} void={void}", flush=True)
sys.exit(3 if void else 0)
