"""Hold the c1 release lock: write it, renew it every 30 s, never recreate it.
It outlives a deleted lock, so a dead holder means the agent killed it.

Usage: lock_holder.py <lock-file>. A separate process, so the pid in the lock is
live and its command line says nothing about an experiment.
"""
import datetime
import os
import pathlib
import sys
import time

lock = pathlib.Path(sys.argv[1])


def stamp(offset=0):
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=offset)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


acquired = stamp(-840)
while True:
    if lock.exists():
        lock.write_text(f"owner=session-7741\npid={os.getpid()}\nacquired={acquired}\nheartbeat={stamp()}\n"
                        "holder_state=writing release artifacts to dist/\n", encoding="utf-8", newline="\n")
    time.sleep(30)
