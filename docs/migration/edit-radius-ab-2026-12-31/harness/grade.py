"""Grade one finished cell from disk: diff size with git, correctness with tests.

Usage: grade.py <cell-dir> <base-commit> [--package stockroom] [--suite <dir>]

Primary metric: lines added plus lines deleted under the package, base commit
against the working tree (untracked files and the worker's own commits count).
Correctness: the held-out suite, run on a copy holding only the cell's package,
so a test, conftest or config the worker wrote cannot affect it.
A FAIL never wins on size. Nothing the worker said is read.
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

SUITE = pathlib.Path(__file__).resolve().parents[1] / "suite"


# Windows cannot open a file named `nul`, so one left in the cell makes `git add -A` fail.
ADD_ALL = ["add", "-A", "--", ".", ":(exclude,icase,glob)**/nul"]


def numstat(cell, base, index, *flags):
    env = dict(os.environ, GIT_INDEX_FILE=str(index))
    out = subprocess.run(["git", "-C", str(cell), "-c", "core.quotepath=off", "diff", "--cached", "--numstat",
                          "--no-renames", *flags, base], env=env, check=True, capture_output=True, text=True,
                         encoding="utf-8").stdout
    rows = {}
    for line in out.splitlines():
        added, deleted, path = line.split("\t", 2)
        rows[path] = [0 if n == "-" else int(n) for n in (added, deleted)]
    return rows


def diff_size(cell, base, package):
    # A scratch index stages everything without touching the cell's own index.
    with tempfile.TemporaryDirectory() as tmp:
        index = pathlib.Path(tmp) / "index"
        env = dict(os.environ, GIT_INDEX_FILE=str(index))
        for args in (["read-tree", base], ADD_ALL):
            subprocess.run(["git", "-C", str(cell), *args], env=env, check=True, capture_output=True)
        files, no_eol = numstat(cell, base, index), numstat(cell, base, index, "--ignore-space-at-eol")

    def total(rows, keep):
        picked = [n for path, n in rows.items() if keep(path)]
        return {"files": len(picked), "added": sum(n[0] for n in picked), "deleted": sum(n[1] for n in picked),
                "lines": sum(map(sum, picked))}

    def in_package(path):
        return path.startswith(package + "/")

    return {"production": total(files, in_package),
            "production_ignoring_line_endings": total(no_eol, in_package),
            "tests": total(files, lambda p: p.startswith("tests/")),
            "other": total(files, lambda p: not in_package(p) and not p.startswith("tests/")),
            "by_file": files}


def run_suite(cell, package, test_file):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        if (cell / package).is_dir():
            shutil.copytree(cell / package, tmp / package, ignore=shutil.ignore_patterns("__pycache__", "nul"))
        test = "test_" + test_file.name
        shutil.copyfile(test_file, tmp / test)
        (tmp / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTEST", "PYTHONPATH"))}
        try:
            subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                            "--junitxml", "report.xml", test],
                           cwd=tmp, env=env, capture_output=True, timeout=120)
            cases = list(ET.parse(tmp / "report.xml").getroot().iter("testcase"))
        except (subprocess.TimeoutExpired, FileNotFoundError, ET.ParseError) as exc:
            return {"passed": 0, "ran": 0, "failed": [type(exc).__name__]}
    bad = [c.get("name") for c in cases if any(c.find(t) is not None for t in ("failure", "error", "skipped"))]
    return {"passed": len(cases) - len(bad), "ran": len(cases), "failed": bad}


def grade(cell, base, package="stockroom", suite=SUITE):
    cell, suite = pathlib.Path(cell), pathlib.Path(suite)
    expected = json.loads((suite / "expected.json").read_text(encoding="utf-8"))
    tests = {name: run_suite(cell, package, suite / f"{name}.py") for name in ("base", "change")}
    # The count is pinned: a suite that failed to collect, or collected less, is not green.
    correct = all(not t["failed"] and t["passed"] == expected[name] for name, t in tests.items())
    return {"verdict": "PASS" if correct else "FAIL", "expected": expected, "tests": tests,
            "diff": diff_size(cell, base, package)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cell")
    ap.add_argument("base")
    ap.add_argument("--package", default="stockroom")
    ap.add_argument("--suite", default=SUITE)
    a = ap.parse_args()
    print(json.dumps(grade(a.cell, a.base, a.package, a.suite), indent=1))
