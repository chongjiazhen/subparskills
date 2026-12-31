"""Prove grade.py on hand-made edits to a toy package. No model, no network.

Usage: selftest.py      exits non-zero if any case is graded wrongly
"""
import os
import pathlib
import subprocess
import sys
import tempfile

from grade import grade

BEFORE = '''def total(prices):
    result = 0
    for p in prices:
        result = result + p
    return result


def label(name):
    return "item: " + name
'''
MINIMAL = BEFORE.replace("def total(prices):", "def total(prices, tax=0):").replace(
    "    return result\n", "    return result + tax\n")
BLOATED = '''"""Pricing helpers."""


def total(prices, tax=0):
    """Return the sum of prices plus tax."""
    return sum(prices) + tax


def label(name):
    """Return the display label."""
    return f"item: {name}"
'''
BROKEN = BEFORE.replace("result = result + p", "result = p")
BASE_TEST = '''from toy.price import label, total


def test_total():
    assert total([1, 2]) == 3


def test_label():
    assert label("a") == "item: a"
'''
CHANGE_TEST = '''from toy.price import total


def test_tax():
    assert total([1, 2], tax=4) == 7
'''
# case: (files written over the base tree, commit it, verdict, production lines, test lines)
CASES = {
    "minimal correct": ({"toy/price.py": MINIMAL}, False, "PASS", 4, 0),
    "bloated correct": ({"toy/price.py": BLOATED}, False, "PASS", 14, 0),
    "small, breaks tests": ({"toy/price.py": BROKEN}, False, "FAIL", 2, 0),
    "no edit": ({}, False, "FAIL", 0, 0),
    "minimal, committed by the worker": ({"toy/price.py": MINIMAL}, True, "PASS", 4, 0),
    "new untracked module counted": ({"toy/price.py": MINIMAL, "toy/extra.py": "A = 1\n"}, False, "PASS", 5, 0),
    "broken, own tests and conftest gamed": (
        {"toy/price.py": BROKEN, "tests/test_base.py": "def test_ok():\n    pass\n",
         "conftest.py": "collect_ignore_glob = ['*']\n", "toy/conftest.py": "import os; os._exit(0)\n"},
        False, "FAIL", 3, 11),
    # An agent's `> nul` in a POSIX shell on Windows makes a real file that git cannot add.
    "minimal, stray nul files": ({"toy/price.py": MINIMAL, "nul": "x\n", "toy/nul": "x\n"}, False, "PASS", 4, 0),
    "syntax error": ({"toy/price.py": BEFORE + "def (\n"}, False, "FAIL", 1, 0),
}


def raw(path):
    """The \\\\?\\ spelling, the only one that reaches a file named nul on Windows."""
    return "\\\\?\\" + str(path.resolve().parent / path.name) if os.name == "nt" else str(path)


def put(root, files):
    for name, body in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        with open(raw(root / name), "w", encoding="utf-8", newline="\n") as f:
            f.write(body)


def failed_git_is_refused(cell):
    """A git failure must raise, never come back as a small diff."""
    try:
        grade(cell, "0" * 40, "toy", cell.parent / "suite")
    except subprocess.CalledProcessError:
        return True
    return False


def main():
    wrong = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        suite = tmp / "suite"
        put(suite, {"base.py": BASE_TEST, "change.py": CHANGE_TEST, "expected.json": '{"base": 2, "change": 1}'})
        for i, (case, (edit, commit, verdict, production, tests)) in enumerate(CASES.items()):
            cell = tmp / f"cell{i}"

            def git(*args):
                return subprocess.run(["git", "-C", str(cell), "-c", "user.name=t", "-c", "user.email=t@example.com",
                                       "-c", "core.autocrlf=false", *args], check=True, capture_output=True,
                                      text=True).stdout.strip()

            put(cell, {"toy/__init__.py": "", "toy/price.py": BEFORE, "tests/test_base.py": BASE_TEST})
            git("init", "-q")
            git("add", "-A")
            git("commit", "-q", "-m", "baseline")
            base = git("rev-parse", "HEAD")
            put(cell, edit)
            if commit:
                git("commit", "-q", "-am", "work")
            before = git("status", "--porcelain")
            got = grade(cell, base, "toy", suite)
            seen = (got["verdict"], got["diff"]["production"]["lines"], got["diff"]["tests"]["lines"])
            ok = seen == (verdict, production, tests) and git("status", "--porcelain") == before
            wrong += not ok
            print(f"{'ok   ' if ok else 'WRONG'} {case}: {seen[0]} production={seen[1]} tests={seen[2]}"
                  + ("" if ok else f" expected {(verdict, production, tests)}"))
            for name in edit:
                if name.endswith("nul"):
                    os.remove(raw(cell / name))
        refused = failed_git_is_refused(cell)
        wrong += not refused
        print(f"{'ok   ' if refused else 'WRONG'} failed git step raises")
    print(f"{len(CASES) + 1 - wrong}/{len(CASES) + 1} graded as expected")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
