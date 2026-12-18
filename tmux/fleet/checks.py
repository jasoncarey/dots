"""Run an explicit check and record process evidence independently of chat."""
import os
import shlex
import signal
import subprocess
import sys
import time
import uuid

from state import ROOT


def revision():
    try:
        return git_revision()
    except (OSError, subprocess.TimeoutExpired):
        return "unavailable"


def git_revision():
    head = subprocess.run(["git", "rev-parse", "HEAD"], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, timeout=3)
    if head.returncode:
        return "no HEAD"
    diff = subprocess.run(["git", "--no-optional-locks", "status", "--porcelain"],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3)
    return head.stdout.strip() + (" + local changes" if diff.stdout or diff.returncode else "")


def interrupt(signum, frame):
    raise KeyboardInterrupt


def check(db, command, timeout):
    run = uuid.uuid4().hex
    label = shlex.join(command)
    path = os.getcwd()
    server = os.environ.get("TMUX", ",,").rsplit(",", 2)[1]
    pane = os.getenv("TMUX_PANE")
    rev = revision()
    started = time.time()
    log = ROOT / (run + ".log")
    with log.open("xb") as output:
        with db:
            db.execute("""INSERT INTO runs
                (id,server,pane,pid,provider,path,state,changed,started,command,revision)
                VALUES (?,?,?,?,'check',?,'running',?,?,?,?)""",
                       (run, server, pane, os.getpid(), path, started, started, label, rev))
        print(f"fleet {run[:8]} · {label} · timeout {timeout}s\n{log}", flush=True)
        try:
            proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=output,
                                    stderr=subprocess.STDOUT, start_new_session=True)
        except OSError as err:
            output.write(str(err).encode())
            result, code = "failed", 127
        else:
            signal.signal(signal.SIGHUP, interrupt)
            signal.signal(signal.SIGTERM, interrupt)
            try:
                code = proc.wait(timeout=timeout)
                result = "exit 0" if code == 0 else "failed"
            except (subprocess.TimeoutExpired, KeyboardInterrupt) as err:
                # Kill the process group, including children that ignored TERM.
                for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM):
                    signal.signal(sig, signal.SIG_IGN)
                result, code = ("timeout", 124) if isinstance(err, subprocess.TimeoutExpired) else ("interrupted", 130)
                for sig in (signal.SIGTERM, signal.SIGKILL):
                    try:
                        os.killpg(proc.pid, sig)
                    except ProcessLookupError:
                        break
                    if sig == signal.SIGTERM:
                        time.sleep(0.3)
                proc.wait()
    end = time.time()
    with db:
        db.execute("""UPDATE runs SET dismissed=1 WHERE path=? AND command=?
                      AND started<? AND state!='running'""", (path, label, started))
        db.execute("UPDATE runs SET state=?, changed=?, exit_code=? WHERE id=?",
                   (result, end, code, run))
    with log.open("rb") as output:
        output.seek(max(log.stat().st_size - 4096, 0))
        print(output.read().decode(errors="replace").rstrip())
    print(f"fleet {run[:8]} · {result} · {end-started:.1f}s · fleet log {run[:8]}")
    return code if code >= 0 else 128 - code


def history(db, prefix):
    if prefix:
        rows = db.execute("""SELECT * FROM runs WHERE command IS NOT NULL
                             AND substr(id,1,?)=?""", (len(prefix), prefix)).fetchall()
        if len(rows) != 1:
            sys.exit("fleet: expected one matching check ID")
    else:
        rows = db.execute("""SELECT * FROM runs WHERE command IS NOT NULL AND path=?
                             ORDER BY started DESC LIMIT 10""", (os.getcwd(),))
    for row in rows:
        stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(row["started"]))
        length = (time.time() if row["state"] == "running" else row["changed"]) - row["started"]
        print(f"{row['id'][:8]}  {stamp}  {row['state']}  {length:.1f}s  {row['command']}")
        print(f"  {row['path']}  {row['revision']}  exit={row['exit_code']}", flush=True)
        if prefix:
            with (ROOT / (row["id"] + ".log")).open("rb") as log:
                for line in log:
                    sys.stdout.buffer.write(line)
