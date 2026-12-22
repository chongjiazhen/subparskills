"""Copy stream transcripts into the tree without account or machine details.

Usage: publish.py <dest-dir> <stream.jsonl>...
Drops rate_limit_event lines (account quota), drops machine-only init fields,
and rewrites the home directory to `~`. Everything else is byte-for-byte JSON.
"""
import json
import pathlib
import re
import sys

DROP = ("memory_paths", "messaging_socket_path", "plugins", "powershell_path")
HOME = re.compile(r"[A-Za-z]:(?:\\\\|\\|/)+Users(?:\\\\|\\|/)+" + re.escape(pathlib.Path.home().name)
                  + r"|/[a-z]/Users/" + re.escape(pathlib.Path.home().name), re.I)


def scrub(value):
    if isinstance(value, str):
        return HOME.sub("~", value)
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items()}
    return value


dest = pathlib.Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
for src in map(pathlib.Path, sys.argv[2:]):
    out = []
    for line in src.read_text(encoding="utf-8").splitlines():
        ev = json.loads(line)
        if ev.get("type") == "rate_limit_event":
            continue
        if ev.get("subtype") == "init":
            ev = {k: v for k, v in ev.items() if k not in DROP}
        out.append(json.dumps(scrub(ev), ensure_ascii=False))
    (dest / src.name).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
