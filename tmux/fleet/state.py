"""Local provider state. The launcher owns the lifetime, hooks only change state."""
import os
from pathlib import Path
import sqlite3
import subprocess
import time

ROOT = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "dots-fleet"
TMUX = Path(__file__).resolve().parents[1]
FAILURES = ("failed", "timeout")
ACTION = ("permission",) + FAILURES


def database():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(ROOT / "fleet.db", timeout=1)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS runs (
        id TEXT PRIMARY KEY, server TEXT, pane TEXT, pid INTEGER,
        provider TEXT, path TEXT, state TEXT, changed REAL, seen REAL DEFAULT 0,
        conversation TEXT, turn TEXT, tool TEXT, command TEXT, revision TEXT,
        started REAL, exit_code INTEGER, dismissed INTEGER DEFAULT 0
    )""")
    return db


def tmux(*args):
    return subprocess.check_output(["tmux", *args], text=True, timeout=3).rstrip("\n")


def launch(provider, args):
    # exec preserves job control, Ctrl-C and the PID. Never pass hook data as
    # command-line arguments. A new nonce prevents callbacks reviving old runs.
    if os.getenv("TMUX_PANE") and os.getenv("TMUX"):
        import uuid
        run = uuid.uuid4().hex
        db = database()
        with db:
            server = os.environ["TMUX"].rsplit(",", 2)[1]
            pane = os.environ["TMUX_PANE"]
            db.execute("DELETE FROM runs WHERE server=? AND pane=? AND command IS NULL",
                       (server, pane))
            db.execute("""INSERT INTO runs
                (id,server,pane,pid,provider,path,state,changed)
                VALUES (?,?,?,?,?,?, 'unconfirmed',?)""",
                       (run, server, pane, os.getpid(), provider, os.getcwd(), time.time()))
        os.environ["FLEET_RUN"] = run
        if provider == "claude":
            args = ["--settings", str(TMUX / "fleet/claude.json"), *args]
    os.execvp(provider, [provider, *args])


def event(db, run, data):
    name = data.get("hook_event_name")
    session = data.get("session_id")
    if not session or data.get("agent_id") or name in ("SubagentStart", "SubagentStop"):
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM runs WHERE id=? AND command IS NULL", (run,)).fetchone()
        if not row:
            return
        state = row["state"]
        turn = data.get("turn_id")
        tool = data.get("tool_use_id")
        if row["conversation"] and session != row["conversation"]:
            if name != "SessionStart" or data.get("source") != "clear":
                return
        if name == "SessionStart":
            if state != "unconfirmed" and data.get("source") != "clear":
                return
            state = "idle"
        elif name == "UserPromptSubmit":
            if turn and turn == row["turn"]:
                return
            state = "working"
        else:
            if turn and row["turn"] and turn != row["turn"]:
                return
            turn = turn or row["turn"]
            if name == "SessionEnd":
                if data.get("reason") == "clear":
                    db.execute("""UPDATE runs SET state='unconfirmed', conversation=NULL,
                               turn=NULL, tool=NULL WHERE id=?""", (run,))
                else:
                    db.execute("DELETE FROM runs WHERE id=?", (run,))
                return
            if state not in ("working", "permission"):
                return
            if name == "PermissionRequest":
                state = "permission"
            elif name in ("PostToolUse", "PostToolUseFailure"):
                if state != "permission" or (tool and row["tool"] and tool != row["tool"]):
                    return
                state = "working"
            elif name == "Stop":
                state = "reply"
            elif name in ("Interrupt", "StopFailure"):
                state = "interrupted"
            else:
                return
        db.execute("""UPDATE runs SET state=?, changed=?, seen=0, conversation=?,
                   turn=?, tool=?, dismissed=0 WHERE id=?""",
                   (state, time.time(), session, turn, tool, run))


def snapshot(db):
    # One tmux query per render, regardless of how many agents are running.
    panes = {}
    fmt = "\t".join("#{" + key + "}" for key in (
        "pid", "pane_id", "pane_dead", "session_attached", "window_active",
        "pane_active", "session_name", "session_path"))
    for line in tmux("list-panes", "-a", "-F", fmt).splitlines():
        server, pane, dead, clients, window, active, name, path = line.split("\t", 7)
        if dead == "0":
            panes[pane] = (name, path, clients != "0" and window == active == "1")
    sessions = {name: path for name, path, _ in panes.values()}
    rows = []
    now = time.time()
    with db:
        for item in db.execute("SELECT * FROM runs WHERE server=? AND dismissed=0", (server,)):
            row = dict(item)
            pane = row["pane"]
            if not row["command"] and (pane not in panes or not alive(row["pid"])):
                db.execute("DELETE FROM runs WHERE id=?", (row["id"],))
                continue
            if row["state"] == "running" and not alive(row["pid"]):
                db.execute("UPDATE runs SET state='interrupted', changed=? WHERE id=? AND state='running'",
                           (now, row["id"]))
                row["state"] = "interrupted"
            if pane not in panes:
                continue
            row["session"], _, focused = panes[pane]
            if focused and row["state"] == "reply":
                update(db, row, "state='idle'")
                row["state"] = "idle"
            # Some permission requests are auto-resolved before the UI appears.
            if row["state"] == "permission" and now - row["changed"] < 1:
                row["state"] = "working"
            rows.append(row)
    return sessions, sorted(rows, key=priority)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def priority(row):
    state = row["state"]
    rank = 0 if state in ACTION else 1 if state == "reply" else 2
    return (bool(row["seen"]), rank, row["seen"] or row["changed"])


def update(db, row, assignment):
    # A concurrent hook may already have superseded what the user saw.
    db.execute(f"UPDATE runs SET {assignment} WHERE id=? AND changed=?",
               (row["id"], row["changed"]))


def queue(rows):
    return [r for r in rows if r["state"] in ACTION + ("reply",)]


def summary(rows):
    actions = sum(r["state"] in ACTION for r in rows)
    replies = sum(r["state"] == "reply" for r in rows)
    parts = []
    if actions:
        parts.append(f"{actions} need me")
    if replies:
        parts.append(f"{replies} {'reply' if replies == 1 else 'replies'}")
    return " · ".join(parts)


def navigate(db, rows, client, session=None):
    targets = [r for r in queue(rows) if not session or r["session"] == session]
    if not targets:
        if session:
            tmux("switch-client", "-c", client, "-t", f"={session}:")
        else:
            tmux("display-message", "-c", client, "Fleet · nothing pending")
        return
    row = targets[0]
    tmux("switch-client", "-c", client, "-t", row["pane"])
    tmux("select-pane", "-t", row["pane"])
    with db:
        if row["state"] == "reply":
            update(db, row, "state='idle'")
        else:
            update(db, row, f"seen={time.time()}")
    if row["state"] in FAILURES:
        tmux("display-message", "-c", client,
             f"Check {row['state']} · fleet log {row['id'][:8]} · prefix A dismiss")


def dismiss(db, rows, pane):
    with db:
        for row in queue(rows):
            if row["pane"] == pane:
                if row["command"]:
                    update(db, row, "dismissed=1")
                else:
                    update(db, row, "state='idle'" if row["state"] == "reply" else "state='working'")
                return
