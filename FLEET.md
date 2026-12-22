# Fleet workflow

[What I want](#what-i-want) · [Resume here](#where-to-pick-this-up) · [Example picker](#example-picker) · [Notification experiment](#first-experiment-with-notifications) · [Build order](#build-order-and-acceptance-tests)

<details>
<summary>Original request, 16 December 2026 (verbatim)</summary>

we're going to be improving my multi-agent orchestration system and workflow. the main goal is to make it easier for me to manage many agents across different worktrees and ship code faster. Currently, im using my tmux scripts in this repo to achieve this. we can definitely improve this significantly. We want it faster, more intuitive, easier to navigate and more informative. I think its going to be highly important that you are able to see the work that you are doing to improve it without constant input from me. This task will likely span multiples of your full context window so we need to account for that. I need my orchestration system to be able to handle mulitple agents from different providers (eg: claude codex, codex). Right now my workflow is that i have pinned my main repos which i access through <leader>+f in tmux. I create a new worktree with the script by doing ctrl+n which creates a new branch, worktree and tmux session. inside the session it has nvim window, claude and empty terminal across 3 tabs in tmux. I think use <leader>+f to jump between different session in this manner. Right now i have no way to tell when work is complete. The process is manual and im always moving between tabs and session which requires many inputs from me. Additionally, automation stops here. I'm manually pasting in tickets from notion and providing direction. I'm manually reviewing the code then i will also <leader>+n and spin up a claude and codex review agents before pushing a pr. I also push pr manually, i create migrations manually, i name commits manually. I dont want the agent attributed to my commits. When i review pr, i use <leader>gp in nvim, which pulls and opens codediff for me to review myself, then i manually spin up review agents. Again, this could be better. Theres likely many more areas we can improve that i havent thought of or forgot. I want you to record this prompt in some md file we can both share in this repo, then i want you to tell me what i want in my own words, and record that too. Lets work out the key issues, how to improve them and how best to build them. After that, we will think about how else we can improve this. Dont limit yourself to what ive said or the tools i currently use. We can change anything, add anything, remove anything. The goal is to optimise my processes so i can spend my time more productively

</details>

## What I want

_First-person paraphrase for discussion._

I want to start a piece of work, give it direction once and get on with something else. When I look up, I want to know who's waiting on me, what's gone wrong and what's ready for me to review. One shortcut should take me straight to the question, failed check or diff. If everyone’s still working, I want to stay where I am.

I want to be able to pick a Notion ticket and have the right repo, branch, worktree and agent ready to go. I might have Claude writing code on one task, Codex on another and both reviewing a third. I want to read the diff myself while they review the same changes, whether it's my work or someone else's PR. Show me what they found together and what’s changed since I last looked.

I want to spend my time making decisions and shipping good code. Take the repetitive work out of setting up, checking, naming commits, dealing with migrations and getting a PR up. Keep my commits in my name, with no agent credit. I like how quickly I can get around with the keyboard today. Keep what works and change anything that gets in the way.

I also want you to be able to run this setup, see what I’d see and prove it works without me being your test loop. We should be able to pick this back up in a fresh conversation without having to explain it all again.

## Where to pick this up

**17 December 2026 · jmux cutover**. Future application work belongs in `~/dev/personal/jmux` (GitHub `jasoncarey/jmux`). Read that repo's `AGENTS.md` and `README.md` first. The original brief below remains the product history. This repo owns personal pins, tmux bindings, provider configuration and worktree setup. Never copy real pins, local state, transcripts or logs into the application repo.

The standalone application uses Go, Bubble Tea v2 and SQLite. Use the latest stable versions, prefer the standard library and choose popular, maintained dependencies. Run `make verify` from jmux, then `python3 tmux/fleet/test_fleet.py` from dots. Rebuild with `make build` after changing Go code. The Go binary is local and ignored by Git.

**Verified** — `jmux log 42d52be8` captured the new repo's Go vet, tests, build, eight isolated integration tests and module verification. The 25-worktree listing took 75 ms median and the popup appeared within 98 ms in that fixture. Eight separate dots integration tests passed using the installed binary with the fish adapter. In that run the same inventory fixture measured 69 ms and 139 ms. These are synthetic timings. Live provider handoffs still need confirmation.

**Compatibility** — [jmux](tmux/bin/jmux) selects the existing pins and local database. [fleet](tmux/bin/fleet) remains a compatibility entry point for tmux, fish and trusted Codex hook commands. Both the command and the picker fall back to Python/fzf if the Go build is absent. To try the old picker in a shell run `JMUX_LEGACY=1 ~/dev/dots/tmux/wt-switch.sh`. [The worktree adapter](tmux/jmux-worktree.fish) reuses the existing repo environment and install logic. The Go picker asks for confirmation before closing a session and never force-removes dirty worktrees.

**Current controls**

| Input | Result |
| --- | --- |
| `Ctrl-F` or `C-a f` | Open the jmux dashboard. |
| `Ctrl-N` in Agents | Choose a repo and press Enter for a fresh Claude question in its base checkout. Esc hides the chat. Enter on its row reopens it. Ctrl-X closes only that question and leaves saved history available. |
| `Ctrl-N` in Projects | Pin a repo. |
| `C-a Shift-F` | Open the picker. Actions appear first. Enter goes to the relevant pane if there's a pending item, otherwise it opens the session as usual. The preview lists individual providers, state age, check commands and log IDs. `Ctrl-g` refreshes. |
| `C-a a` | Jump to the next unvisited request or check failure, then unread replies. Cycle back through unresolved actions. Empty queue leaves focus alone. |
| `C-a A` | Dismiss one pending item in this pane. This only changes Fleet's view. It never approves a request or marks a test successful. |
| `Ctrl-n` in the picker | Same branch flow. Default agent is Claude. For a single Codex worktree from fish use `FLEET_PROVIDER=codex wt my-branch`. |
| `C-a c`, then `claude` or `codex` | Add a tracked interactive agent in that directory. `C-a n` still cycles windows. `command claude` and `command codex` bypass tracking in fish. |
| `fleet check --timeout 120 -- pnpm test` | Example of a noninteractive check. Default timeout is 300 seconds. New worktree dependency installs use 600 seconds. |
| `fleet log` or `fleet log <id>` | Recent results for this directory or the recorded command, revision, return status, duration and output for a specific run. Logs remain after dismissal. |

**Provider setup** — in fresh fish shells use `jmux` or the old `fleet` alias. Older shells may need `~/dev/dots/tmux/bin/jmux`. Claude receives inline hooks at launch. The existing Codex [user hook definitions](codex/hooks.json) stay linked at `~/.codex/hooks.json`. Review and trust them with `/hooks`. Do not install a duplicate set from the standalone project. Existing agents have to be relaunched to start reporting. A normal reply clears on observing the focused pane. A permission request has a one-second grace period and clears on matching tool progress, turn completion or dismissal.

### Trust and check evidence

Jason's follow-up, paraphrased in first person — I want to give less guidance and trust that my agents followed the conventions of the repo, avoided unnecessary code, got independent review and ran the right tests successfully. I want to see evidence. A hung test should surface without my having to discover it and run it myself.

**Implemented now** — the jmux check runner records process results independently of agent messages. It closes stdin, writes output to a local log, prints the tail at completion and terminates the process group at the deadline. Timeout returns 124. A failed check or timeout creates an action in its pane. Rerunning the same command in the same directory supersedes the old alert. Agent replies never imply tested or review-ready.

**Limits** — only commands run through `fleet check` are observed. Plain agent shell commands can still hang. A zero exit proves only that command's return code. HEAD plus a dirty flag cannot identify the exact uncommitted diff. State and raw command output live in the private `~/.local/state/dots-fleet` directory (or under `XDG_STATE_HOME`). Keep secrets out of arguments and output. Logs are retained locally and writable by the same account. Sandboxed agents may lack access. Avoid treating these logs as tamper-proof attestations.

**Next trust work** — build per-repo check recipes from existing scripts and CI, with a reason for each chosen check. Include lint, type checks, relevant tests and evidence that tests actually ran. Bind results and independent Claude and Codex reviews to the same exact snapshot, expire them on edits, flag missing checks and distinguish environment failures from code failures. Review against nearby patterns and local instructions, including unnecessary abstractions and unrelated churn. Make the outstanding gaps visible before suggesting a PR. Consider a separate local runner for sandboxed agents and log retention limits before scaling up.

**Fresh conversation** — “Open ~/dev/personal/jmux, read AGENTS.md and README.md, then check the working tree. See the Ask Claude section for quick questions and BACKLOG.md for planned dashboard work.”

At the end of each work session, update this section with the last working revision, what changed, how to reproduce it, what failed, decisions Jason made and the next concrete test. Keep the original request intact. Keep live task data out of Git.

## Why start with attention

Jason tried a status indicator before. It was nearly always on because finished background agents left flags behind, and there was no good way to act on it. The removed implementation used one tmux option per session (see `git show f42ca76`). [Both themes](tmux/themes) now display the time. The lesson is to build the action and its cleanup together. Try a small count in the bar only after the queue earns trust.

The current system answers “where can I go?” The missing question is “where am I needed, and what do I do when I get there?” Adding more unattended agents first would give Jason more places to check.

## A day with the proposed workflow

1. In `C-a Shift-F`, pick a repo. Keep `Ctrl-n` for quick branch creation. A separate **Start from ticket** action accepts a Notion link or search result. Preview the task, acceptance criteria, repo, branch and preferred agent together. Add direction once. Keep manual entry available.
2. Start the worktree and continue elsewhere. Setup, implementation, checks and reviews show separate progress. If installation fails, jump to the install log and retry that step without starting a second worktree.
3. Use one shortcut for **Next action** from anywhere in tmux. Jump to the exact pane, failing check or diff. With nothing pending, stay put. No automatic focus changes. Keep `C-a n` for next window.
4. On your branch or from Neovim’s `<leader>gp`, choose **Review with both**. Open CodeDiff immediately. Claude and Codex review the same snapshot independently. Read combined findings next to the relevant lines, resolve them, and see which findings need rechecking after edits.
5. **Prepare PR** shows the exact changes, check results, migration reminder, proposed commit subject and PR title. Approve the intended actions from that screen. Once published, surface failed CI or requested changes against the right revision. Offer cleanup when merged.

### Example picker

```text
worktree>                                      2 need me
! api/refund     Codex    permission needed     3m
! web/login      checks   test failed           1m
  api/export     Claude   implementing         12m
  web/pr-482     review   1 of 2 returned       4m
  admin                   pinned
```

Show one row per task with its most useful next action. Preview the specific question or failure, other agents, checks, changed files and last update. Keep Git history available on demand. Offer a filter for just the queue. Keep Enter's existing open/switch behaviour for ordinary rows. Hold row order steady while typing. Prioritise blocked work and failures, then reviews, oldest first within each group. Use text so colour is optional.

## First experiment with notifications

Jason wants to try a design and adjust it from experience. Start with two levels. A quiet **reply** means there's something new to read. **Needs me** means there's an action I can take. No sounds, popups or automatic switches. Once the next-action shortcut works, try a compact `2 need me · 1 reply` count in both themes. Hide empty counts. The picker works without the bar.

| What happened | What I see | What clears it |
| --- | --- | --- |
| A background agent finished or one reviewer returned | Progress in the task preview only | The parent collects the result |
| A main agent finished a turn while I was away | One unread reply per run, even after several updates | Viewing that reply or sending the next prompt |
| An agent explicitly needs a decision | A question or permission request linked to its pane | Answer, cancellation or evidence work resumed |
| Setup or a required check failed | One failure with log and retry action | Successful retry, superseded result or explicit dismissal |
| Work is handed back for review | One review action for this revision with checks and reviewer status | Review acknowledged or revision replaced |
| A pane disappeared or the agent lost contact | Remove obsolete live alerts. Show an interrupted run with resume options in the task | Reconnect, restart or archive |

**Next action** goes to the highest priority unvisited item, then unread replies. Visiting the wrong tab clears nothing. Visiting a blocked pane won't resolve the question. Skip already visited items on the next jump so one stubborn blocker can't trap me. Keep unresolved items visible and offer snooze. Preserve a durable review or failure even when the original pane is gone. When a reply also creates an action, count it once under **Needs me**.

**Example** — Claude is implementing a refund. A helper finishes in the background. Nothing lights up. Codex asks for approval in another worktree. The bar shows `1 need me`. Jump there, answer, and the bar clears. Claude finishes with a question in ordinary prose. It appears as `1 reply`. Later, two reviewers finish on the refund diff. The picker offers one action to review their findings together.

Test for a few working days. Record whether jumps landed correctly, how often Jason still visited sessions just to check, and any missed questions or stale alerts. If ordinary replies are noise, move their count into the picker alone. If questions arrive as plain replies and get missed, improve the agent handoff format before adding more notifications.

## What the repo tells us

| Today | Change to test |
| --- | --- |
| [Picker](tmux/wt-switch.sh) joins pins, session paths and Git worktrees. It launches Git per path and per branch, and repeatedly scans sessions. | Read tmux once, parse branches and detached heads from one Git worktree listing per known repo, and join by canonical path in memory. Resolve unfamiliar paths separately. Keep status, logs and all network calls off the list path. |
| [Session creation](fish/functions/__fleet_session.fish) always launches Claude and selects Neovim. [Worktree setup](fish/functions/__wt_setup.fish) returns an install command to run in the shell window. | Keep the three windows as a preset. Let a repo default to Claude, Codex or no agent, with a per-task override. Record setup exit status so dependent steps wait for it. |
| [Branch creation](fish/functions/wt.fish) flattens slashes. [Branch reuse](fish/functions/nb.fish) can put a new task in an old directory. Sessions can be renamed or restored as shells. | Verify the actual branch and worktree before dispatch. Detect collisions like `feat/x` and `feat-x`. Require a fresh run identity after restart. Never send work based on a tab name alone. |
| [PR picker](nvim/lua/plugins/octo.lua) waits synchronously for GitHub and opens `CodeDiff pr` without checking out the PR. [Local diff](nvim/lua/plugins/codediff.lua) has a shortcut against `main`. | Fetch asynchronously. Reuse the selected PR and its actual base and head for review. Avoid disturbing the current checkout. Derive the local base from the task. |
| [E2E services](fish/functions/e2e.fish) share infrastructure, and some local environment files are symlinked. | Queue checks that mutate the same database or service. Show what they're waiting on. Never restart shared services or edit shared environment files as an automatic retry. |

### Evidence from the first experiments

- **Can the agent see the UI?** Yes. A private tmux server ran a copy of the real picker with temporary pins, three linked worktrees and a renamed session containing windows labelled nvim, claude and codex. `capture-pane` showed a single `renamed  feat/1` row and no indication of the two agent windows. At 120 columns the help text already clipped. These were shell stand-ins. The popup binding and real provider events remain untested.
- **Where does time go?** In a separate synthetic test, the current `--list` took 251 / 581 / 1,250 / 2,439 ms at 3 / 10 / 25 / 50 linked worktrees. A temporary Python implementation produced byte-identical output for the 51 rows in the largest case in 76 ms. That prototype handled a single known pinned repo. It skipped discovery of unknown repos and other production edge cases.
- **Method** — one empty repo plus one simulated open tmux session per linked worktree, one warmup, median of five process runs, macOS Bash 3.2 vs system Python 3.9. Excludes popup, fzf and preview latency. Both probes ran in temporary storage. Reproduce them in the test suite before claiming a user-visible speedup.

## How to build it

Keep tmux as the place to work and try a small local `fleet` CLI behind the picker, fish and Neovim. Start with Python's standard library and SQLite for atomic updates from concurrent processes. Keep the existing scripts as a fallback. Test a dedicated terminal UI only if fzf can't preserve selection, refresh smoothly or show enough context. A web view can use the same data later if remote access becomes useful.

- **Task** — stable ID, optional ticket or PR, goal, acceptance criteria, repo and worktree links, base revision and next step. Start with one writer per worktree. A ticket can later group work across repos.
- **Run** — unique launch ID, task, role, provider, provider session ID when available, current turn, tmux server and pane, and last observed state. A launcher binds the run to its pane. Offer explicit adoption for manually started agents. Check the binding again before jumping.
- **Events** — map provider signals to the small set of states above. Deduplicate repeated events, ignore late events from superseded turns and reconcile on picker open or restart. Keep state in a private per-user directory. Store only the fields needed for routing and recovery. Avoid raw prompts, environment values and terminal histories.
- **Provider support** — [Claude Code hooks](https://code.claude.com/docs/en/hooks) and [Codex hooks](https://developers.openai.com/codex/hooks/) document separate turn, permission and subagent events. Test delivery, trust settings, IDs and cancellation with the installed CLIs. A permission event can be handled automatically, so confirm it's still waiting before alerting. Treat `Stop` as a turn boundary. Require an explicit handoff or a completed review job to claim review readiness. If signals are missing, show unknown and provide a manual handoff. Never infer success from silence.
- **Recovery** — save a short task handoff with decisions, remaining work, verified revision, check results and links to artifacts. After compaction or reboot, compare it with Git and live runs. Offer resume by specific conversation ID or a fresh agent with the handoff. Never replay a push or start a duplicate writer.

## Build order and acceptance tests

1. **Make the UI observable and fast.** Add a single test command that creates disposable repos, temporary HOME and pins, a dedicated tmux socket with `-f /dev/null`, and fake providers. Drive real fzf with keys, capture panes, assert focus and clean up only the test server. Use a PTY client for the actual popup and client switching. Save before/after captures at narrow and wide sizes. Cover renames, closed pins, missing paths, name collisions, detached heads and unpinned repos. Target a usable picker within 200 ms at 25 worktrees on this Mac. Measure end to end as well as list time.
2. **Prove the attention loop.** Replay two providers in one session, out-of-order events, a background finish, a killed pane and a server restart. One shortcut reaches the right pane. Answering clears only that request. A replay or restore produces zero phantom alerts. Confirm on real CLIs before enabling by default.
3. **Make review one action.** Share a review command between the fleet and the Neovim PR picker. Pin the base and head for PRs. For local work include staged, unstaged and intended new files. Give reviewers read-only access to the same snapshot. Group duplicate findings by location and issue, retain disagreement and show partial results if one fails. Link to CodeDiff or quickfix. If the diff changes, mark old findings stale. Posting comments stays a separate choice.
4. **Remove repeated setup.** Read a chosen Notion ticket into an editable brief. Save repo-specific setup and check recipes. Reopening the same ticket should offer to resume. A failed fetch, missing ticket access or setup failure should leave a clear next action. No ticket text runs as shell commands.
5. **Prepare and ship.** Suggest a subject from the selected diff. Verify Git author and committer against Jason's configured identity and reject agent attribution, including generated co-author trailers. Preserve legitimate human credit and run normal hooks. Follow the [existing migration rule](claude/CLAUDE.md) by suggesting a name and target database only. Start with explicit approval for committing, pushing and creating a PR. Recheck the revision and existing PR before retrying. Keep destructive cleanup separate.

After these work in daily use, revisit the biggest remaining delays. Candidates include grouping dependent PRs across repos, reviewing only changes since the last pass, and limiting parallel jobs when checks compete for the same machine. Compare time from ticket to review, manual switches per task and missed requests before expanding the system.
