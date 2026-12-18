function jmux --description 'Open the Ghostty controller or run a jmux command'
    set -l root "$HOME/dev/personal/jmux"
    set -l binary "$root/bin/controller/jmux"

    # Sessions on other tmux servers keep their original launcher and database.
    if test -n "$TMUX"; and test "$JMUX_SIDEBAR_BIN" != "$binary"
        command jmux $argv
        return $status
    end

    if not set -q argv[1]
        if test -n "$TMUX"
            "$root/integrations/controller" --focus (tmux display-message -p '#{client_pid}')
        else
            "$root/integrations/controller"
        end
        return $status
    end

    if test -z "$TMUX"
        set -l state "$XDG_STATE_HOME"
        test -n "$state"; or set state "$HOME/.local/state"
        set -fx JMUX_STATE_DIR "$state/jmux-controller"
        # Don't let commands like 'jmux list' fall back to the old default socket.
        switch $argv[1]
            case list status next ack picker new open preview
                set -l socket "$JMUX_STATE_DIR/controller.sock"
                set -l pid (tmux -S "$socket" display-message -p '#{pid}')
                or return 1
                set -fx TMUX "$socket,$pid,0"
        end
    end
    "$binary" $argv
end
