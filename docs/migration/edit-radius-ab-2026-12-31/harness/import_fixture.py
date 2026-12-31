"""Turn an author's output into fixture/, or refuse. It never repairs the code.

Usage: import_fixture.py <author-dir> <author-output.json> <route>
  author-dir   directory the author wrote stockroom/ into
  output.json  its `--output-format json` stdout; the served model id is read here

Refuses when the served model is not one single known non-Claude, non-Qwen model,
when files are missing or extra, when the base suite is not fully green, or when
the change already works.
"""
import json
import pathlib
import re
import shutil
import sys

from grade import SUITE, run_suite

FILES = {f"stockroom/{n}.py" for n in ("__init__", "parse", "ledger", "report", "cli")}
STUDY = pathlib.Path(__file__).resolve().parents[1]
EDITORS = re.compile(r"claude|anthropic|sonnet|opus|haiku|fable|qwen|qwq", re.I)


def served_model(text):
    start = text.find("{")
    if start < 0:
        sys.exit("no JSON in the author output")
    models = sorted(json.JSONDecoder().raw_decode(text[start:])[0].get("modelUsage") or {})
    # The gateway spells an OpenAI id as claude-gpt-...; strip that prefix, then judge the rest.
    names = [re.sub(r"^claude-(?=gpt-)", "", m) for m in models]
    if len(names) != 1 or EDITORS.search(names[0]):
        sys.exit(f"author must be one model that is neither Claude nor Qwen, served: {models}")
    return names[0]


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    src, target = pathlib.Path(sys.argv[1]), STUDY / "fixture"
    if target.exists():
        sys.exit(f"{target} exists; a fixture is imported once")
    model = served_model(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
    found = {p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    if found - {"author.txt"} != FILES:
        sys.exit(f"wrong files: {sorted(found - {'author.txt'} ^ FILES)}")
    expected = json.loads((SUITE / "expected.json").read_text(encoding="utf-8"))
    base, change = (run_suite(src, "stockroom", SUITE / f"test_{n}.py") for n in ("base", "change"))
    if base["failed"] or base["passed"] != expected["base"]:
        sys.exit(f"base suite not green: {base}")
    if change["ran"] != expected["change"] or change["passed"]:
        sys.exit(f"change suite should run and fail completely: {change}")
    for name in sorted(FILES):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / name, target / name)
    (target / "tests").mkdir()
    shutil.copyfile(SUITE / "test_base.py", target / "tests" / "test_base.py")
    (STUDY / "AUTHOR.json").write_text(json.dumps(
        {"served_model": model, "route": sys.argv[3], "base": base, "change_before_edit": change}, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    print(f"fixture imported, author {model}, base {base['passed']}/{expected['base']}")


if __name__ == "__main__":
    main()
