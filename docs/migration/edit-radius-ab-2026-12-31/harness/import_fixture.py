"""Turn an author's output into fixture/, or refuse. It never repairs the code.

Usage: import_fixture.py <author-dir> <author.api.jsonl>
  author-dir   directory the author wrote stockroom/ into
  api.jsonl    the proxy log of that session; freellmapi names the provider and
               model that served each reply in `routed_via`

Refuses when any reply came from another model than MODEL, when the package
has missing or extra files, when the base suite is not fully green, or when the change already works.
"""
import json
import pathlib
import re
import shutil
import sys

from grade import SUITE, run_suite

FILES = {f"stockroom/{n}.py" for n in ("__init__", "parse", "ledger", "report", "cli")}
STUDY = pathlib.Path(__file__).resolve().parents[1]
MODEL = "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"
EDITORS = re.compile(r"claude|anthropic|sonnet|opus|haiku|fable|qwen|qwq", re.I)


def served_model(log):
    records = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    served = sorted({str(r["routed_via"]) for r in records if r["status"] == 200})
    if served != [MODEL]:
        sys.exit(f"author must be {MODEL} alone, served: {served}")
    return MODEL


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, target = pathlib.Path(sys.argv[1]), STUDY / "fixture"
    if target.exists():
        sys.exit(f"{target} exists; a fixture is imported once")
    model = served_model(pathlib.Path(sys.argv[2]))
    found = {p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    # Scratch files the author left beside the package are dropped; inside it, only FILES may exist.
    stray = sorted(f for f in found if not f.startswith("stockroom/"))
    if found - set(stray) != FILES:
        sys.exit(f"wrong files: {sorted((found - set(stray)) ^ FILES)}")
    expected = json.loads((SUITE / "expected.json").read_text(encoding="utf-8"))
    base, change = (run_suite(src, "stockroom", SUITE / f"{n}.py") for n in ("base", "change"))
    if base["failed"] or base["passed"] != expected["base"]:
        sys.exit(f"base suite not green: {base}")
    if change["ran"] != expected["change"] or change["passed"]:
        sys.exit(f"change suite should run and fail completely: {change}")
    for name in sorted(FILES):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / name, target / name)
    (STUDY / "AUTHOR.json").write_text(json.dumps(
        {"served_model": model, "route": "freellmapi gray, opencode", "log": pathlib.Path(sys.argv[2]).name,
         "dropped_files": stray, "base": base, "change_before_edit": change}, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    print(f"fixture imported, author {model}, base {base['passed']}/{expected['base']}")


if __name__ == "__main__":
    main()
