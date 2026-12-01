function e2e --description 'Manage the e2e containers of the current repo (shufflecom-api or shufflecom-paytech), from anywhere'
    #   e2e up | down | restart | ps | logs [service]
    # Always runs against the MAIN checkout, never a worktree: the containers are
    # shared by every worktree, and compose keys the project on the directory.
    set -l api "$HOME/dev/shuffle/shufflecom-api"
    set -l root $api
    set -l common (git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
    if test -n "$common"
        set -l main (dirname $common)
        if test -f $main/docker-compose.e2e.yml; or test (basename $main) = shufflecom-paytech
            set root $main
        end
    end

    # Docker runs on colima (DOCKER_HOST in conf.d/colima.fish); boot it if it's down.
    if contains -- "$argv[1]" up restart; and type -q colima; and not colima status >/dev/null 2>&1
        colima start; or return 1
    end

    if test (basename $root) = shufflecom-paytech
        __e2e_paytech $root $api $argv
        return
    end

    if not test -f $root/docker-compose.e2e.yml
        echo "e2e: no docker-compose.e2e.yml in $root" >&2
        return 1
    end

    # One shared set, always from the base checkout, under a fixed project name.
    # Not the dir name: the main docker-compose.yml already uses `shufflecom-api`
    # (-> "orphan containers" warnings). Don't start e2e via a worktree's
    # `yarn test:e2e:up` — that makes a second project that collides on the
    # services' fixed container_names.
    set -l dc docker compose -p shufflecom-api-e2e --project-directory $root -f $root/docker-compose.e2e.yml
    switch "$argv[1]"
        case up
            $dc up -d $argv[2..]
        case down
            # -v drops their (throwaway) volumes, same as `yarn test:e2e:down`.
            $dc down -v $argv[2..]
        case restart
            $dc down -v; and $dc up -d
        case ps ''
            $dc ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}' $argv[2..]
        case logs
            $dc logs --tail 100 -f $argv[2..]
        case '*'
            echo "usage: e2e [up|down|restart|ps|logs [service]]   (main checkout: $root)" >&2
            return 1
    end
end

function __e2e_paytech --argument-names root api
    # Paytech's .env.test hardcodes localhost:5432 (pg), :6380 (redis db 8/9) and
    # :8080 (kms) — the same host ports as shufflecom-api's DEV docker-compose.yml,
    # with the same images and postgres/postgres login. So paytech e2e runs against
    # api's dev postgres/redis/kms instead of paytech's own compose (which would
    # fight api for those ports). Its test setup only rebuilds the `test_paytech`
    # schema and flushes redis dbs 8/9, so api's dev data is left alone.
    set -e argv[1..2]
    set -l svcs shuffle-postgres redis kms
    set -l dc docker compose -p shufflecom-api --project-directory $api -f $api/docker-compose.yml
    switch "$argv[1]"
        case up
            # Refuse if a port is held by something else (e.g. paytech's own compose,
            # or one started from a worktree).
            set -l clash
            for port in 5432 6380 8080
                for row in (docker ps --filter publish=$port --format '{{.Names}}|{{.Label "com.docker.compose.project"}}')
                    set -l f (string split '|' -- $row)
                    test "$f[2]" = shufflecom-api; or set -a clash "  :$port held by $f[1] (project: $f[2])"
                end
            end
            if set -q clash[1]
                printf 'e2e: paytech needs shufflecom-api dev containers on these ports:\n' >&2
                printf '%s\n' $clash >&2
                printf 'stop them first (docker rm -f <name>)\n' >&2
                return 1
            end
            $dc up -d $svcs; or return 1
            # Wait for postgres, then make sure paytech's databases exist
            # (same DBs as `yarn create-databases`, without needing node_modules).
            for i in (seq 30)
                docker exec shuffle-postgres pg_isready -U postgres -q; and break
                sleep 1
            end
            for db in shuffle_paytech test_paytech
                if not docker exec shuffle-postgres psql -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$db'" | string match -q 1
                    docker exec shuffle-postgres createdb -U postgres $db; and echo "created database $db"
                end
            end
        case down
            # These are api's dev containers too — stop (not remove), and ask first.
            read -l -P "stop api dev containers ($svcs)? also used by shufflecom-api dev [y/N] " ok
            string match -qi y -- $ok; or return 0
            $dc stop $svcs
        case restart
            $dc stop $svcs; and __e2e_paytech $root $api up
        case ps ''
            $dc ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}' $svcs
        case logs
            if set -q argv[2]
                $dc logs --tail 100 -f $argv[2..]
            else
                $dc logs --tail 100 -f $svcs
            end
        case '*'
            echo "usage: e2e [up|down|restart|ps|logs [service]]   (paytech -> api dev $svcs)" >&2
            return 1
    end
end
