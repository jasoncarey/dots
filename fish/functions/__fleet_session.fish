function __fleet_session --description 'Ensure a nvim/claude/shell tmux session at a path, then jump to it' --argument-names session path shell_cmd
    # Optional shell_cmd: typed into the shell window when the session is first
    # created (wt uses it for the deps install, so it runs in the background).
    if tmux has-session -t "=$session:" 2>/dev/null
        set -l existing (tmux display-message -p -t "=$session:" '#{session_path}')
        if test (realpath "$existing") != (realpath "$path")
            echo "fleet: $session already opens $existing. Rename it before opening $path." >&2
            return 1
        end
    else
        set -l provider claude
        if contains -- "$FLEET_PROVIDER" claude codex
            set provider $FLEET_PROVIDER
        end
        tmux new-session -d -s $session -c $path -n nvim; or return 1
        tmux send-keys -t "$session:nvim" nvim Enter
        tmux new-window -t "=$session:" -c $path -n $provider
        tmux send-keys -t "$session:$provider" $provider Enter
        tmux new-window -t "=$session:" -c $path -n shell
        if test -n "$shell_cmd"
            tmux send-keys -t "$session:shell" "fleet check --timeout 600 -- fish -c "(string escape -- "$shell_cmd") Enter
        end
        tmux select-window -t "$session:nvim"
    end

    if test -n "$JMUX_CLIENT"
        tmux switch-client -c "$JMUX_CLIENT" -t "=$session:"
    else if set -q TMUX
        tmux switch-client -t "=$session:"
    else
        tmux attach -t "=$session:"
    end
end
