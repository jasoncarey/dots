# jmux integration

Application development lives in `~/dev/personal/jmux`. Read that project's
`AGENTS.md` and `HANDOFF.md` first. Keep personal bindings, pins, provider
configuration and worktree setup here. See [FLEET.md](FLEET.md) for the original
request, design history and current handoff.

Use the latest stable versions. Keep external dependencies minimal and choose
popular, actively maintained tools.

Test the adapter with `python3 tmux/fleet/test_fleet.py`. It uses a private
tmux socket and fake providers. Record actual results and unverified behaviour.
