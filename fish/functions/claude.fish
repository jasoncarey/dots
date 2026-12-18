if status is-interactive
    function claude
        if set -q TMUX_PANE; and not set -q FLEET_RUN; and not contains -- -p $argv; and not contains -- --print $argv
            "$HOME/dev/dots/tmux/bin/fleet" run claude $argv
        else
            command claude $argv
        end
    end
end
