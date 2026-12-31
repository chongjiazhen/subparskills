"""One authoring attempt: Nemotron through freellmapi writes stockroom/ from prompts/author.txt.

Usage: author.py <work-dir> <attempt>      needs AB_CLOUD_KEY, the freellmapi key

Same route as the cloud target of weak-tier-transfer-ab-2026-12-31/harness/run.py:
opencode behind the recording proxy, which alone holds the key. The attempt runs in
an empty directory, and its log goes to ../author-attempts/. import_fixture.py then
accepts or refuses the result. A refused attempt is never repaired; run another.
"""
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parents[1] / "weak-tier-transfer-ab-2026-12-31" / "harness"))
from proxy import Proxy  # noqa: E402

MODEL = "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b"
if len(sys.argv) != 3 or not os.environ.get("AB_CLOUD_KEY"):
    sys.exit(__doc__)
work, attempt = pathlib.Path(sys.argv[1]).resolve(), sys.argv[2]
cell, home, out = work / "a" / attempt, work / "ah" / attempt, HERE.parent / "author-attempts"
for parent in cell.parents:
    for marker in ("AGENTS.md", "CLAUDE.md", ".git"):
        if (parent / marker).exists():
            sys.exit(f"work dir is not isolated: {parent / marker}")
cell.mkdir(parents=True)
home.mkdir(parents=True)
out.mkdir(exist_ok=True)


def scrub(text):
    for path, to in ((cell, "<cell>"), (work, "<work>"), (pathlib.Path.home(), "~")):
        drive, *rest = path.parts
        sep = r"(?:\\\\|\\|/)+"
        text = re.sub(rf"(?:{drive[0]}:|/{drive[0]}){sep}" + sep.join(map(re.escape, rest)), lambda _: to, text,
                      flags=re.I)
    return text


log = out / f"{attempt}.api.jsonl"
api = log.open("w", encoding="utf-8", newline="\n")


def on_record(record):
    api.write(scrub(json.dumps(record, ensure_ascii=False)) + "\n")
    api.flush()


proxy = Proxy("http://127.0.0.1:3003/v1", MODEL, os.environ["AB_CLOUD_KEY"], on_record)
DROP_ENV = re.compile(r"KEY|TOKEN|SECRET|PASSW|CREDENTIAL"
                      r"|^(AB_|CLAUDE|ANTHROPIC|OPENAI|QWEN|OPENCODE|GH_|GITHUB_|SOLU|XDG_|BASH_ENV)", re.I)
env = {k: v for k, v in os.environ.items() if not DROP_ENV.search(k)}
env.update(HOME=str(home), USERPROFILE=str(home), PWD=str(cell), NO_COLOR="1")
env.pop("OLDPWD", None)
model = f"ab/{MODEL}"
env["OPENCODE_CONFIG_CONTENT"] = json.dumps({
    "model": model, "small_model": model, "autoupdate": False, "share": "disabled",
    "provider": {"ab": {
        "npm": "@ai-sdk/openai-compatible", "name": "ab", "options": {"baseURL": proxy.url, "apiKey": "unused"},
        "models": {MODEL: {"name": MODEL, "tool_call": True, "limit": {"context": 131072, "output": 8192}}}}}})
print(f"author {attempt} start {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%dT%H:%M:%SZ}", flush=True)
proc = subprocess.Popen(
    [shutil.which("opencode"), "run", "--auto", "--pure", "--format", "json", "-m", model, "--dir", str(cell)],
    cwd=cell, env=env, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
try:
    err = proc.communicate((HERE.parent / "prompts" / "author.txt").read_bytes(), timeout=1500)[1]
except subprocess.TimeoutExpired:
    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    err = proc.communicate()[1]
proxy.close()
api.close()
routed = sorted({str(r["routed_via"]) for r in proxy.records if r["status"] == 200})
print(f"author {attempt} rc={proc.returncode} calls={len(proxy.records)} "
      f"statuses={sorted({r['status'] for r in proxy.records})} routed_via={routed}", flush=True)
if proc.returncode:
    sys.exit(scrub(err.decode("utf-8", "replace"))[-800:])
sys.exit(subprocess.run([sys.executable, str(HERE / "import_fixture.py"), str(cell), str(log)]).returncode)
