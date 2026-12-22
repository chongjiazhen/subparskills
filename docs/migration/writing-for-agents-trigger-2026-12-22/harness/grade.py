"""Per cell: which skills fired, whether that was before the first edit, and the answering model."""
import json
import pathlib
import sys

for path in map(pathlib.Path, sys.argv[1:]):
    skills, edits, models, first, available = [], 0, set(), None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        ev = json.loads(line)
        if ev.get("subtype") == "init":
            available = "writing-for-agents" in ev.get("skills", [])
        if ev.get("type") != "assistant":
            continue
        models.add(ev["message"].get("model"))
        for b in ev["message"].get("content", []):
            if b.get("type") != "tool_use":
                continue
            inp = b.get("input", {})
            if b["name"] == "Skill":
                skills.append(inp.get("skill"))
            elif "writing-for-agents" in json.dumps(inp) and b["name"] in ("Read", "Bash"):
                skills.append("read:writing-for-agents")
            elif b["name"] in ("Edit", "Write"):
                edits += 1
                if first is None:
                    first = len(skills)
    fired = any("writing-for-agents" in (s or "") for s in skills)
    before = any("writing-for-agents" in (s or "") for s in (skills if first is None else skills[:first]))
    print(f"{path.name.removesuffix('.stream.jsonl'):28} available={available} fired={fired} "
          f"before_first_edit={before} edits={edits} skills={skills} model={sorted(m for m in models if m)}")
