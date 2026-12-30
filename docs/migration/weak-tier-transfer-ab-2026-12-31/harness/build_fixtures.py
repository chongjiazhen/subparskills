"""Build fixtures/{s2,c1,m1} under <work-dir> from the two 2026-09-08 builders.

Usage: build_fixtures.py <work-dir>
Each builder's output directory assignment is replaced before it runs; the rest
is executed as committed.
"""
import pathlib
import re
import shutil
import sys

work = pathlib.Path(sys.argv[1]).resolve()
migration = pathlib.Path(__file__).resolve().parents[2]
if (work / "fixtures").exists():
    sys.exit(f"fixtures exist: {work / 'fixtures'}")
STUDIES = (("forward-progress-ab-2026-09-08", ("s2", "c1")), ("implement-dispatch-ab-2026-09-08", ("m1",)))
for study, wanted in STUDIES:
    source = (migration / study / "harness" / "build_fixtures.py").read_text(encoding="utf-8")
    stage = work / "stage" / study
    stage.mkdir(parents=True)
    source, n = re.subn(r"(?m)^S = .*$", lambda _: f"S = {stage.as_posix()!r}", source, count=1)
    assert n == 1, study
    exec(compile(source, study, "exec"), {"__name__": "__main__", "__file__": str(stage / "build.py")})
    for name in wanted:
        shutil.copytree(stage / "fixtures" / name, work / "fixtures" / name)
print("fixtures:", sorted(p.name for p in (work / "fixtures").iterdir()))
