#!/usr/bin/env fish
# jmux passes path, branch (empty for open) and client as separate arguments.
cd "$argv[1]"; or exit 1
set -gx JMUX_CLIENT "$argv[3]"
set -gx FLEET_PROVIDER "$JMUX_PROVIDER"
if test -n "$argv[2]"
    wt "$argv[2]"
else
    __fleet_session (__fleet_name "$PWD") "$PWD"
end
