"""Build the picker from one inventory per repository, then join by path."""
import os
from pathlib import Path
import subprocess
import time

from state import ACTION, TMUX, priority, queue


def worktrees(paths):
    found = {}
    for path in paths:
        if path in found or not os.path.isdir(path):
            continue
        proc = subprocess.run(["git", "-C", path, "worktree", "list", "--porcelain", "-z"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if proc.returncode:
            continue
        records = os.fsdecode(proc.stdout).rstrip("\0").split("\0\0")
        for index, record in enumerate(records):
            fields = {s.partition(" ")[0]: s.partition(" ")[2] for s in record.split("\0")}
            if "worktree" not in fields:
                continue
            wt = fields["worktree"]
            if index == 0:
                repo = os.path.basename(wt)
            if wt in found:
                break
            if "bare" in fields or not os.path.isdir(wt):
                continue
            label = repo if index == 0 else f"{repo}/{os.path.basename(wt)}"
            branch = fields.get("branch", "").removeprefix("refs/heads/")
            found[wt] = label, branch or "detached@" + fields.get("HEAD", "")[:7]
    return found


def detail(row):
    state = row["state"]
    if row["command"]:
        return f"check {state}"
    return f"{row['provider'].title()} {state}"


def render(sessions, rows, origin):
    pins = TMUX / "pins.local"
    if not pins.is_file():
        pins = TMUX / "pins"
    paths = [os.path.realpath(os.path.expanduser(p)) for line in pins.read_text().splitlines()
             if (p := line.partition("#")[0].strip())]
    live = {name: os.path.realpath(path) for name, path in sessions.items()}
    trees = worktrees(paths + list(live.values()) + [os.path.realpath(origin)])
    occupied = set(live.values())
    items = []
    for name, path in live.items():
        agents = [r for r in rows if r["session"] == name]
        pending = queue(agents)
        top = pending[0] if pending else None
        order = priority(top) if top else (True, 3, 0)
        badge = ""
        if agents:
            choice = top or max(agents, key=lambda r: (r["state"] in ("working", "running"), r["state"] == "unconfirmed", r["changed"]))
            extra = f" +{len(pending)-1}" if len(pending) > 1 else ""
            colour = 33 if top and top["state"] in ACTION else 35 if top else 36
            badge = f"\033[{colour}m{detail(choice)}{extra}\033[0m  "
        items.append((order, "s:"+name, name, trees.get(path, ("", "—"))[1], badge))
    for path, (name, branch) in trees.items():
        if path not in occupied:
            items.append(((True, 4, 0), "w:"+path, name, branch, ""))
    width = min(26, max((len(i[2]) for i in items), default=0))
    for _, key, name, branch, badge in sorted(items, key=lambda item: (item[0], item[2])):
        if any(c in key for c in "\t\n\r\033"):
            continue
        if key.startswith("s:"):
            print(f"{key}\t\033[32m●\033[0m {name:<{width}}  {badge}\033[36m{branch}\033[0m")
        else:
            print(f"{key}\t\033[2m○ {name:<{width}}  {branch}\033[0m")


def preview(rows, key):
    if not key.startswith("s:"):
        return
    for row in rows:
        if row["session"] == key[2:]:
            age = max(0, int(time.time() - row["changed"]))
            elapsed = f"{age}s" if age < 60 else f"{age//60}m"
            print(f"{detail(row)}  {elapsed} ago  {row['pane']}")
            if row["command"]:
                print(f"  {row['command']}\n  fleet log {row['id'][:8]}")
