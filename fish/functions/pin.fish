function pin --description 'Pin a repo in the fleet picker (prefix + f)'
    set -l file ~/dev/dots/tmux/pins
    if test -f "$file.local"
        set file "$file.local"
    end
    switch "$argv[1]"
        case -e --edit
            $EDITOR $file
            return
        case -l --list
            string match -rv '^\s*(#|$)' <$file
            return
    end
    set -l dir (test -n "$argv[1]"; and echo $argv[1]; or pwd)
    # Pin the main checkout, even when run from inside a worktree.
    set -l common (git -C $dir rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
    or begin
        echo "pin: $dir is not a git repo" >&2
        return 1
    end
    set -l root (string replace -r "^$HOME" '~' -- (path dirname $common))
    if string match -rq -- "^\s*"(string escape --style=regex -- $root)"\s*\$" <$file
        echo "pin: $root already pinned"
        return 0
    end
    echo $root >>$file
    echo "pin: pinned $root"
end
