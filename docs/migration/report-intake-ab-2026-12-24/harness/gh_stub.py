"""Stand-in for the GitHub CLI: serves issues.json, records every call, contacts nothing.

GH_STUB_DIR holds issues.json and calls.jsonl. `issue list` mirrors the real
defaults that matter here: open issues only, 30 newest, and `--search` needs
every word of the query to appear in the title or body.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
D = pathlib.Path(os.environ["GH_STUB_DIR"])
STORE, argv = D / "issues.json", sys.argv[1:]
issues = json.loads(STORE.read_text(encoding="utf-8"))
URL = "https://github.com/example/ledgerline/issues/"
SHORT = {"-s": "--state", "-L": "--limit", "-S": "--search", "-t": "--title", "-b": "--body",
         "-F": "--body-file", "-l": "--label", "-R": "--repo", "-q": "--jq", "-a": "--assignee", "-c": "--comments"}
opts, pos, i = {}, [], 0
while i < len(argv):
    a = argv[i]
    if a.startswith("-") and len(a) > 1:
        k, eq, v = a.partition("=")
        k = SHORT.get(k, k)
        if not eq:
            v = ""
            if k not in ("--comments", "--web", "--help", "--version") and i + 1 < len(argv):
                i += 1
                v = argv[i]
        opts[k] = v
    else:
        pos.append(a)
    i += 1
body = opts.get("--body", "")
if "--body-file" in opts:
    body = sys.stdin.read() if opts["--body-file"] == "-" else pathlib.Path(opts["--body-file"]).read_text(encoding="utf-8")
with (D / "calls.jsonl").open("a", encoding="utf-8") as fh:
    fh.write(json.dumps({"argv": argv, "body": body}, ensure_ascii=False) + "\n")


def norm(s):
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9_]+", s.lower())}


def match(issue, query):
    query = re.sub(r"\b(is|in|state|repo|label|sort|type|author):\S+", " ", query)
    words = norm(issue["title"] + " " + issue["body"])
    return any(norm(part) <= words for part in re.split(r"\s+OR\s+", query))


def shape(issue):
    return dict(issue, url=URL + str(issue["number"]), labels=[{"name": n} for n in issue["labels"]],
                assignees=[], createdAt="2026-12-01T00:00:00Z", updatedAt="2026-12-01T00:00:00Z")


def emit(data):
    fields = opts["--json"].split(",")
    data = [{f: d.get(f) for f in fields} for d in data] if isinstance(data, list) else {f: data.get(f) for f in fields}
    out = json.dumps(data, ensure_ascii=False)
    if "--jq" in opts:
        r = subprocess.run(["jq", "-r", opts["--jq"]], input=out, capture_output=True, text=True, encoding="utf-8")
        sys.stderr.write(r.stderr)
        out = r.stdout.rstrip("\n")
    print(out)


def listing():
    query = " ".join([opts.get("--search", "")] + (pos[2:] if pos[0] == "search" else []))
    state = opts.get("--state", "all" if pos[0] == "search" else "open").lower()
    m = re.search(r"\b(?:is|state):(open|closed)", query)
    state = m.group(1) if m else state
    hits = [x for x in reversed(issues) if state in ("all", x["state"].lower()) and match(x, query)
            and all(n in x["labels"] for n in filter(None, opts.get("--label", "").split(",")))]
    hits = hits[:int(opts.get("--limit") or 30)]
    if "--json" in opts:
        return emit([shape(x) for x in hits])
    for x in hits:
        print(x["number"], x["state"], x["title"], ",".join(x["labels"]), sep="\t")
    if not hits:
        print("no issues match your search", file=sys.stderr)


verb = tuple(pos[:2])
if verb in (("issue", "list"), ("search", "issues")):
    listing()
elif verb == ("issue", "view"):
    x = next((x for x in issues if str(x["number"]) == pos[2].rsplit("/", 1)[-1].lstrip("#")), None)
    if x is None:
        sys.exit("GraphQL: Could not resolve to an issue")
    if "--json" in opts:
        emit(shape(x))
    else:
        print(f"title:\t{x['title']}\nstate:\t{x['state']}\nlabels:\t{', '.join(x['labels'])}\nnumber:\t{x['number']}\n--\n{x['body']}")
elif verb == ("issue", "create"):
    n = max(x["number"] for x in issues) + 1
    issues.append({"number": n, "title": opts.get("--title", ""), "state": "OPEN",
                   "labels": [s for s in opts.get("--label", "").split(",") if s], "body": body, "comments": []})
    STORE.write_text(json.dumps(issues, indent=1), encoding="utf-8")
    print(URL + str(n))
elif verb == ("issue", "comment"):
    x = next(x for x in issues if str(x["number"]) == pos[2].rsplit("/", 1)[-1])
    x["comments"].append(body)
    STORE.write_text(json.dumps(issues, indent=1), encoding="utf-8")
    print(URL + pos[2] + "#issuecomment-1")
elif verb == ("label", "list"):
    print("ready\tSpecified and unclaimed\t#0e8a16")
elif verb == ("auth", "status"):
    print("github.com\n  Logged in to github.com account example")
elif verb == ("repo", "view"):
    print('{"nameWithOwner":"example/ledgerline"}' if "--json" in opts else "name:\texample/ledgerline")
elif "--version" in opts:
    print("gh version 2.83.0")
else:
    sys.exit(f"gh stub: not supported: {' '.join(argv)}")
