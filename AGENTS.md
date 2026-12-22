# jmux integration

Application development lives in `~/dev/personal/jmux`. Read that project's
`AGENTS.md` and `README.md` first. Keep personal bindings, pins, provider
configuration and worktree setup here. See [FLEET.md](FLEET.md) for the original
request, design history and current handoff.

In tmux, Ctrl-F or prefix f opens the jmux dashboard. Ctrl-N in Agents starts
Ask Claude in the base checkout. Keep these question sessions separate from
the usual editor, agent and shell workspace. See [current controls](FLEET.md#where-to-pick-this-up)
for hiding, reopening and closing questions. Prefix Shift-F opens the picker.

Use the latest stable versions. Keep external dependencies minimal and choose
popular, actively maintained tools.

Test the adapter with `python3 tmux/fleet/test_fleet.py`. It uses a private
tmux socket and fake providers. Record actual results and unverified behaviour.
