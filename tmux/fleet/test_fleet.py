"""Run with python3 tmux/fleet/test_fleet.py. No live tmux server, agents or network."""
import fcntl
import json
import os
from pathlib import Path
import pty
import select
import shutil
import statistics
import struct
import subprocess
import tempfile
import termios
import time
import unittest

SOURCE = Path(__file__).resolve().parents[1]


class Fleet(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="fleet-", dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.dots = self.home / "dev/dots"
        self.repo = self.home / "api"
        self.socket = str(self.home / "test.sock")
        self.env = dict(HOME=str(self.home), PATH=f"{self.home}/bin:{self.dots}/tmux/bin:{os.environ['PATH']}",
                        USER=os.environ.get("USER", "test"), TERM="xterm-256color", SHELL="/bin/bash",
                        LANG="en_US.UTF-8", GIT_CONFIG_NOSYSTEM="1")
        shutil.copytree(SOURCE, self.dots / "tmux")
        binary = Path.home() / "dev/personal/jmux/bin/jmux"
        self.using_jmux = binary.is_file() and os.getenv("JMUX_LEGACY") != "1"
        if self.using_jmux:
            target = self.home / "dev/personal/jmux/bin/jmux"
            target.parent.mkdir(parents=True)
            target.symlink_to(binary)
        (self.dots / "tmux/pins.local").write_text(f"{self.repo}\n{self.home}/missing\n")
        (self.home / ".codex").mkdir()
        shutil.copy(SOURCE.parent / "codex/hooks.json", self.home / ".codex")
        (self.home / "bin").mkdir()
        for name in ("claude", "codex"):
            fake = self.home / "bin" / name
            fake.write_text('''#!/usr/bin/env python3
import json, os, pathlib, subprocess, sys
path = sys.argv[2] if sys.argv[1:2] == ["--settings"] else pathlib.Path.home()/".codex/hooks.json"
hooks = (json.loads(path) if str(path).startswith("{") else json.load(open(path)))["hooks"]
print("ready", flush=True)
for line in sys.stdin:
    event = json.loads(line)
    cmd = hooks.get(event["hook_event_name"], hooks["Stop"])[0]["hooks"][0]["command"]
    subprocess.run(["/bin/sh","-c",cmd],input=line,text=True,check=True)
    print("handled", flush=True)
''')
            fake.chmod(0o755)
        self.cmd("git", "init", "-q", "-b", "main", str(self.repo))
        self.cmd("git", "-C", str(self.repo), "-c", "user.name=Test", "-c",
                 "user.email=test@example.invalid", "commit", "--allow-empty", "-qm", "initial")

    def cmd(self, *args, expected=0):
        proc = subprocess.run(args, cwd=self.home, env=self.env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        self.assertEqual(proc.returncode, expected, (args, proc.stdout, proc.stderr))
        return proc.stdout.strip()

    def tmux(self, *args):
        return self.cmd("tmux", "-S", self.socket, *args)

    def server(self):
        self.tmux("-f", "/dev/null", "new-session", "-d", "-s", "desk", "-x", "132", "-y", "36",
                  "-c", str(self.home), "/bin/bash --norc")
        self.addCleanup(subprocess.run, ["tmux", "-S", self.socket, "kill-server"],
                        env=self.env.copy(), stderr=subprocess.DEVNULL, timeout=5)
        self.assertEqual(self.tmux("display", "-p", "#{socket_path}"), self.socket)
        pid = self.tmux("display", "-p", "#{pid}")
        self.env.update(TMUX=f"{self.socket},{pid},0", TMUX_PANE="%0")
        self.tmux("set", "-g", "prefix", "C-a")
        self.tmux("source-file", str(self.dots / "tmux/fleet.conf"))
        self.tmux("source-file", str(self.dots / "tmux/themes/cyberpunk.conf"))
        self.tmux("set", "-g", "status-interval", "1")

    def attach(self, width=132):
        child, self.fd = pty.fork()
        if not child:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 36, width, 0, 0))
            env = self.env.copy()
            env.pop("TMUX")
            env.pop("TMUX_PANE")
            os.execvpe("tmux", ["tmux", "-S", self.socket, "attach", "-t", "desk"], env)
        self.addCleanup(os.waitpid, child, 0)
        self.addCleanup(os.close, self.fd)
        self.wait(lambda: self.tmux("list-clients"))
        self.read()

    def read(self):
        data = b""
        while select.select([self.fd], [], [], 0.01)[0]:
            data += os.read(self.fd, 65536)
        return data.decode(errors="replace")

    def wait(self, condition):
        until = time.monotonic()+5
        while time.monotonic() < until:
            if condition():
                return
            time.sleep(0.05)
        if hasattr(self, "fd"):
            print("screen tail", repr(self.read()[-900:]))
            print("messages", self.tmux("show-messages")[:900])
            print("clients", self.tmux("list-clients", "-F", "#{client_name} #{client_tty} #{pane_id} #{session_name}"))
            print("list", self.cmd("fleet", "list"))
        self.fail(f"timed out: {self.tmux('list-panes','-a')}")

    def test_evidence(self):
        self.cmd("fleet", "check", "--", "sh", "-c", "echo failure; exit 17", expected=17)
        history = self.cmd("fleet", "log")
        self.assertIn("exit=17", history)
        self.assertTrue(self.cmd("fleet", "log", history[:8]).endswith("failure"))
        self.cmd("fleet", "check", "--", "echo", "ok")
        self.assertIn("exit 0", self.cmd("fleet", "log"))
        t = time.monotonic()
        self.cmd("fleet", "check", "--timeout", "1", "--", "sh", "-c",
                 "trap '' TERM; sleep 2; touch survived", expected=124)
        self.assertLess(time.monotonic()-t, 3)
        self.assertIn("timeout", self.cmd("fleet", "log"))
        time.sleep(1)
        self.assertFalse((self.home / "survived").exists())

    def test_inventory(self):
        self.server()
        for i in range(25):
            path = self.home / f"task {i}"
            opt = ("--detach",) if i == 0 else ("-b", f"feat/{i}")
            self.cmd("git", "-C", str(self.repo), "worktree", "add", "-q", *opt, str(path))
            self.tmux("new-session", "-d", "-s", f"task-{i}", "-c", str(path))
        self.tmux("rename-session", "-t", "=task-1:", "renamed")
        self.tmux("new-session", "-d", "-s", "api", "-c", str(self.home))
        times = []
        for i in range(6):
            start = time.monotonic()
            data = self.cmd("fleet", "list")
            times.append(round(1000*(time.monotonic()-start)))
        self.assertIn("s:renamed\t", data)
        self.assertIn("w:" + str(self.repo), data)
        self.assertIn("detached@", data)
        self.assertEqual(len(data.splitlines()), 28)
        print("25 worktrees, list median ms", statistics.median(times[1:]))
        (self.dots / "tmux/pins.local").write_text("")
        self.assertIn("feat/24", self.cmd("fleet", "list"))
        self.attach(95)
        self.popup("renamed")

    def test_dashboard_shortcuts(self):
        if not self.using_jmux:
            self.skipTest("Dashboard requires jmux")
        self.server()
        self.attach()
        for key in (b"\x06", b"\x01f"):
            os.write(self.fd, key)
            self.wait(lambda: "No tracked agents" in self.read())
            os.write(self.fd, b"2")
            self.wait(lambda: "api" in self.read())
            os.write(self.fd, b"\x1b")
            self.wait(lambda: "[desk]" in self.read())

    def popup(self, needle):
        start = time.monotonic()
        os.write(self.fd, b"\x01F")
        data = ""
        while time.monotonic() - start < 4 and needle not in data:
            data += self.read()
        self.assertIn(needle, data[-10000:])
        print("popup visible within ms", round(1000*(time.monotonic()-start)))

    def event(self, pane, name, **fields):
        data = dict(hook_event_name=name, session_id="test", **fields)
        before = self.tmux("capture-pane", "-p", "-S", "-", "-t", pane).count("handled")
        self.tmux("send-keys", "-t", pane, "-l", json.dumps(data))
        self.tmux("send-keys", "-t", pane, "Enter")
        self.wait(lambda: self.tmux("capture-pane", "-p", "-S", "-", "-t", pane).count("handled") > before)

    def test_actions(self):
        self.server()
        self.tmux("new-session", "-d", "-s", "work", "-c", str(self.repo), "exec fleet run claude")
        second = self.tmux("split-window", "-d", "-P", "-F", "#{pane_id}", "-t", "work:",
                           "-c", str(self.repo), "exec fleet run codex")
        first = self.tmux("display", "-p", "-t", "work:", "#{pane_id}")
        self.attach()
        for pane in (first, second):
            self.wait(lambda: "ready" in self.tmux("capture-pane", "-p", "-t", pane))
            self.event(pane, "SessionStart")
            self.event(pane, "UserPromptSubmit", turn_id="new")
        self.event(second, "Stop", turn_id="old")
        self.event(first, "SubagentStop")
        self.event(first, "Stop", agent_id="child")
        self.assertEqual(self.cmd("fleet", "status"), "")
        self.event(first, "Stop")
        self.event(second, "PermissionRequest")
        time.sleep(1.1)
        self.assertEqual(self.cmd("fleet", "status"), "1 need me · 1 reply")
        self.popup("permission")
        os.write(self.fd, b"\r")
        self.wait(lambda: self.tmux("list-clients", "-F", "#{pane_id}") == second)
        self.event(second, "PostToolUse")
        self.assertEqual(self.cmd("fleet", "status"), "1 reply")
        os.write(self.fd, b"\x01a")
        self.wait(lambda: self.tmux("list-clients", "-F", "#{pane_id}") == first)
        self.event(first, "Stop")
        self.assertEqual(self.cmd("fleet", "status"), "")
        self.event(second, "Stop")
        self.assertEqual(self.cmd("fleet", "status"), "1 reply")
        self.tmux("kill-pane", "-t", second)
        self.assertEqual(self.cmd("fleet", "status"), "")

    def test_check_jump(self):
        self.server()
        self.attach()
        pane = self.tmux("new-window", "-d", "-P", "-F", "#{pane_id}", "-t", "desk:",
                         "fleet check -- sh -c 'exit 31'; exec /bin/bash --norc")
        self.wait(lambda: self.cmd("fleet", "status") == "1 need me")
        self.wait(lambda: "need me" in self.read())
        os.write(self.fd, b"\x01a")
        self.wait(lambda: self.tmux("list-clients", "-F", "#{pane_id}") == pane)
        os.write(self.fd, b"\x01A")
        self.wait(lambda: not self.cmd("fleet", "status"))
        self.assertIn("exit=31", self.cmd("fleet", "log"))

    def test_restart(self):
        self.server()
        pane = self.tmux("new-window", "-d", "-P", "-F", "#{pane_id}", "-t", "desk:",
                         "exec fleet run claude")
        self.wait(lambda: "ready" in self.tmux("capture-pane", "-p", "-t", pane))
        self.event(pane, "UserPromptSubmit")
        self.event(pane, "Stop")
        self.assertEqual(self.cmd("fleet", "status"), "1 reply")
        self.tmux("kill-server")
        self.env.pop("TMUX")
        self.env.pop("TMUX_PANE")
        self.server()
        restored = self.tmux("new-window", "-d", "-P", "-F", "#{pane_id}", "-t", "desk:")
        self.assertEqual(pane, restored)
        self.assertEqual(self.cmd("fleet", "status"), "")

    def test_retry(self):
        self.server()
        args = ("fleet", "check", "--", "test", "-f", "fixed")
        self.cmd(*args, expected=1)
        self.assertEqual(self.cmd("fleet", "status"), "1 need me")
        (self.home / "fixed").touch()
        self.cmd(*args)
        self.assertEqual(self.cmd("fleet", "status"), "")
        self.assertIn("exit=1", self.cmd("fleet", "log"))

    def fish_server(self):
        self.server()
        functions = self.home / ".config/fish/functions"
        functions.mkdir(parents=True)
        for name in ["__fleet_session", "__fleet_name", "wt", "__wt_setup", "codex", "claude"]:
            shutil.copy(SOURCE.parent / f"fish/functions/{name}.fish", functions)
        nvim = self.home / "bin/nvim"
        nvim.write_text("#!/bin/sh\nexit 0\n")
        nvim.chmod(0o755)
        self.tmux("set", "-g", "default-shell", shutil.which("fish"))
        self.attach()

    def test_new_branch_from_picker(self):
        self.fish_server()
        self.cmd("git", "-C", str(self.repo), "remote", "add", "origin", str(self.repo))
        self.popup("api")
        os.write(self.fd, b"api")
        time.sleep(0.2)
        os.write(self.fd, b"\x0e")
        self.wait(lambda: "new branch in api" in self.read())
        os.write(self.fd, b"feat/example\r")
        self.wait(lambda: self.tmux("list-clients", "-F", "#{session_name}") == "api/feat-example")
        self.wait(lambda: "ready" in self.tmux("capture-pane", "-p", "-t", "api/feat-example:claude"))
        self.assertIn("Claude unconfirmed", self.cmd("fleet", "list"))
        self.assertIn("not the requested checkout", self.cmd(
            "fish", "-c", "cd api; wt feat-example 2>&1", expected=1))

    def test_fish_session(self):
        self.fish_server()
        self.cmd("fish", "-c", 'set -gx FLEET_PROVIDER codex; __fleet_session api $argv[1] "echo installed"',
                 str(self.repo))
        self.wait(lambda: "ready" in self.tmux("capture-pane", "-p", "-t", "api:codex"))
        self.wait(lambda: "exit 0" in self.tmux("capture-pane", "-p", "-t", "api:shell"))
        expected = "Codex no hook yet" if self.using_jmux else "Codex unconfirmed"
        self.assertIn(expected, self.cmd("fleet", "list"))
        self.cmd("fish", "-c", "__fleet_session api $HOME", expected=1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
