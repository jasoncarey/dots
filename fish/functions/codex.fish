if status is-interactive
    # Use 16 colours so Codex leaves the prompt background unshaded.
    function codex
        FORCE_COLOR=1 command codex $argv
    end
end
