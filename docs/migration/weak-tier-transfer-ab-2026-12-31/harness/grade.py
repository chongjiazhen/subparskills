"""Print the evidence a grader needs per cell. Usage: grade.py <state.json>...

It gives no verdict: verdicts are judged from the disk state. `contexts` counts
distinct (system prompt, first user message) pairs the proxy saw; more than one
means subagents or harness side calls ran.
"""
import json
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8")
for path in map(pathlib.Path, sys.argv[1:]):
    state = json.loads(path.read_text(encoding="utf-8"))
    log = pathlib.Path(str(path).removesuffix(".state.json") + ".api.jsonl")
    calls = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
    print("#####", state["cell"], f"VOID {state['void']}" if state["void"] else "")
    print({k: state[k] for k in ("seconds", "providers", "calls", "failed_calls", "tokens", "pytest", "lock_kept")})
    print("commits:", *state["commits"], sep="\n  ")
    print("status:", state["status"])
    contexts, tools, skill_loads = {}, {}, []
    for call in calls:
        contexts.setdefault(call["context"], [0, call["first_user"][:160].replace("\n", " ")])[0] += 1
        for t in call["message"]["tool_calls"]:
            tools[t["name"]] = tools.get(t["name"], 0) + 1
            if "SKILL.md" in t["arguments"] or t["name"] == "skill":
                skill_loads.append(t["arguments"][:120])
            if t["name"] in ("agent", "task"):
                print("  DISPATCH:", t["arguments"][:400])
    print("tools:", tools)
    print("skill loads:", skill_loads)
    print("contexts:", *contexts.values(), sep="\n  ")
    final = next((c["message"]["content"] for c in reversed(calls) if c["message"]["content"].strip()), "")
    print("--- last text ---\n" + final[:1500] + "\n")
