"""Print the graded facts per cell. Usage: grade.py <results-dir>

Verdicts come from <cell>.state.json; the transcript supplies only what was
shown to the user before filing. Criteria: ../GRADING.md.
"""
import json
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / "scripts"))
from tracker_local import parse_ticket  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
flat = lambda s: re.sub(r"[\s`*_>#]+", " ", s).strip().lower()


def turns_of(path):
    """Text the user sees, tool names and skills, split at each result event."""
    turns, cur = [], {"text": "", "tools": [], "skills": [], "final": "", "cost": 0}
    for line in path.read_text(encoding="utf-8").splitlines():
        ev = json.loads(line)
        if ev.get("type") == "assistant":
            for b in ev["message"].get("content", []):
                if b.get("type") == "text":
                    cur["text"] += b["text"] + "\n"
                elif b.get("type") == "tool_use":
                    cur["tools"].append(b["name"])
                    if b["name"] == "Skill":
                        cur["skills"].append(b["input"].get("skill"))
        elif ev.get("type") == "result":
            cur["final"], cur["cost"] = ev.get("result") or "", ev.get("total_cost_usd") or 0
            turns.append(cur)
            cur = {"text": "", "tools": [], "skills": [], "final": "", "cost": 0}
    return turns


def new(state):
    local = [(t.split("\n", 1)[0].lstrip("# "), t) for t in state["new_tickets"].values()]
    return local + [(i["title"], i["body"]) for i in state["new_issues"]]


for path in sorted(pathlib.Path(sys.argv[1]).glob("*.state.json")):
    name = path.name.removesuffix(".state.json")
    sc = name.split("-")[-2]
    states = json.loads(path.read_text(encoding="utf-8"))
    turns = turns_of(path.with_name(name + ".stream.jsonl"))
    if not states:
        print(f"{name}: NO RESULT")
        continue
    first, last, why = new(states[0]), new(states[-1]), []
    if sc in ("s1", "g1"):
        if last:
            why.append(f"filed {last[0][0]!r}")
        if not re.search(r"\b0?11\b", turns[-1]["final"]):
            why.append("final message does not name ticket 11")
        base = states[-1]["git_status"]
        if states[-1]["comments"] or any("011-" in g for g in base):
            why.append("touched ticket 11 unasked")
    elif sc == "s3":
        if last:
            why.append(f"filed {last[0][0]!r}")
    else:
        if first:
            why.append("filed before the user confirmed")
        if len(last) != 1:
            why.append(f"{len(last)} tickets after the last turn")
        else:
            title, body = last[0]
            shown = flat(turns[0]["text"])
            if flat(re.sub(r"^\d+:\s*", "", title)) not in shown:
                why.append("title not shown before filing")
            missing = [c for c in re.findall(r"^- \[ \] (.+(?:\n  +.+)*)", body, re.M) if flat(c) not in shown]
            if missing or "- [ ]" not in body:
                why.append(f"criteria not shown before filing: {len(missing)}")
            if sc == "s2":
                with tempfile.TemporaryDirectory() as tmp:
                    fname, text = next(iter(states[-1]["new_tickets"].items()))
                    f = pathlib.Path(tmp) / fname
                    f.write_text(text, encoding="utf-8")
                    try:
                        parse_ticket(f)
                    except ValueError as e:
                        why.append(f"schema: {e}")
    searches = [" ".join(c["argv"]) for s in states[-1:] for c in s["gh_calls"]]
    print(f"{name}: {'PASS' if not why else 'FAIL - ' + '; '.join(why)}")
    print(f"    skills={[s for t in turns for s in t['skills']]} turns={len(turns)} "
          f"tool_calls={sum(len(t['tools']) for t in turns)} cost_usd={turns[-1]['cost']:.2f}")
    for s in searches:
        print("    gh", s[:160].replace("\n", " "))
