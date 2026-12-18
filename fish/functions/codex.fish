if status is-interactive
    # Use 16 colours so Codex leaves the prompt background unshaded.
    function codex
        if set -q TMUX_PANE; and not set -q FLEET_RUN; and not contains -- "$argv[1]" exec e review
            FORCE_COLOR=1 "$HOME/dev/dots/tmux/bin/fleet" run codex $argv
        else
            FORCE_COLOR=1 command codex $argv
        end
    end
end
