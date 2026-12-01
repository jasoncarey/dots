# Husky startup script: put Node (nvm.fish) on PATH for git hooks, however git
# was launched (lazygit from nvim, an agent's shell, a GUI) — fish's
# __nvm_auto_use only runs in an interactive fish that cd'd into the repo.
# Sourced by husky v9 as ~/.config/husky/init.sh and by v8 as ~/.huskyrc.
# POSIX sh; cwd is the repo root. Read-only: never installs anything (no network).

__husky_nvm_bin() {
  _dir="${nvm_data:-$HOME/.local/share/nvm}"
  [ -d "$_dir" ] || return 1
  _want=""
  [ -f .nvmrc ] && _want="$(tr -d '[:space:]' < .nvmrc)"
  _want="${_want#v}"
  # Highest installed version matching the .nvmrc prefix ("24", "24.22",
  # "24.22.1"); with no .nvmrc (or an alias like lts/*), the highest installed.
  case "$_want" in [0-9]*) ;; *) _want="" ;; esac
  _best="$(ls "$_dir" 2>/dev/null | sed -n 's/^v//p' \
    | awk -v w="$_want" 'w == "" || $0 == w || index($0, w ".") == 1' \
    | sort -t. -k1,1n -k2,2n -k3,3n | tail -n 1)"
  [ -n "$_best" ] && [ -x "$_dir/v$_best/bin/node" ] || return 1
  echo "$_dir/v$_best/bin"
}

if _bin="$(__husky_nvm_bin)"; then
  export PATH="$_bin:$PATH"
  if [ -f yarn.lock ] && [ ! -x "$_bin/yarn" ]; then
    echo "husky init: yarn is not installed for Node $(basename "$(dirname "$_bin")")." >&2
    echo "  Fix: cd into the repo in fish (installs it), or: $_bin/npm install --global yarn" >&2
  fi
elif [ -f .nvmrc ]; then
  echo "husky init: no installed Node matches .nvmrc ($(cat .nvmrc)); cd into the repo in fish to install it." >&2
fi
unset -f __husky_nvm_bin
unset _dir _want _best _bin
