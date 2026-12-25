# The project's commands: https://just.systems/man/en/
# `fix`, `check` and `test` take paths: `just check README.md` checks that file alone.

set default-list
set positional-arguments
set quiet
set shell := ["bash", "-euo", "pipefail", "-c"]
set script-interpreter := ["bash", "-euo", "pipefail"]

# Installs the dependencies and the git hooks, after `mise install`
setup:
    just quiet uv sync --all-packages ${CI:+--locked}
    just quiet prek install --scope repo # In a worktree too: git keeps one set of hooks for all.

# Rewrites what a tool can fix, then checks
fix *paths:
    -git ls-files -z --cached --others --exclude-standard --error-unmatch -- "$@" | prek run -qq --stage manual --files0-from /dev/stdin
    just check "$@"

# Every check in prek.toml, on what git does not ignore: prints those that fail, and the notes that people left
check *paths:
    git ls-files -z --cached --others --exclude-standard --error-unmatch -- "$@" | prek run $([ -n "${JUST_VERBOSE:-}" ] && echo --verbose || echo --quiet) --files0-from /dev/stdin
    git grep --untracked -nE '(^|[^`])NOTE:' -- "$@" ':!*justfile' || true

# The tests, and how much they cover. With arguments, only the tests they pick, without the coverage
test *args:
    just quiet uv run --locked pytest --junit-xml=dist/tests/py.xml "${@:---cov}"

# What a release publishes, in dist/
build:
    just quiet uv build --out-dir dist/py

# Whether the tests catch enough planted mistakes.
[script]
mutate:
    rm -rf mutants # A second run would trust results that a changed constant made wrong.
    just quiet uv run --locked mutmut run
    just quiet uv run --locked mutmut export-cicd-stats
    uv run --locked mutmut results # Those the tests missed: `uv run mutmut show <name>` shows one.
    jq --exit-status '.killed + .timeout >= 0.8 * .total or error("below 80%")' mutants/mutmut-cicd-stats.json > /dev/null

# docs/architecture.md with its end written anew: what each file is for, from its first comment, and what uses what
[private]
[script]
architecture:
    export LC_ALL=C # The same order everywhere.
    shopt -s globstar inherit_errexit nullglob
    printf '%s\n\n' "$(sed '/^<!-- generated/,$d' docs/architecture.md)"
    echo '<!-- generated: `just fix` writes all from here on -->'
    printf '\n## Files\n\n| File | Responsible for |\n| --- | --- |\n'
    # Of each file, the first line with a letter in it, if that is a comment.
    awk '
        FNR == 1 { found = 0 }
        found || !/[[:alpha:]]/ { next }
        {
            found = 1
            name = FILENAME
            text = ""
            if (match($0, /^ *("""|\/\*\*|\/\/!|\/\/|\*) */)) text = substr($0, RLENGTH + 1)
            sub(/ *("""|\*\/)$/, "", text)
            gsub(/\|/, "\\|", text)
            print "| `" name "` | " text " |"
        }
    ' src/**/*.py /dev/null
    uses=$(
        uv run --quiet --locked tach map | jq -r 'to_entries[] | .key as $from | .value[] | "\($from) --> \(.)"'
    )
    # Mermaid cannot read a path with brackets in it.
    if [ -n "$uses" ]; then
        printf '\nWhat uses what:\n\n```mermaid\ngraph TD\n%s\n```\n' "$(sed "s|$PWD/||g; s|^|    |" <<< "$uses" | sort --unique)"
    fi

# Runs a command, and shows what it printed only if it fails, or with `JUST_VERBOSE=1`
[no-cd]
[no-exit-message]
[private]
[script]
quiet *command:
    [ -z "${JUST_VERBOSE:-}" ] || exec "$@"
    said=$(mktemp)
    trap 'cat "$said"; rm "$said"' EXIT
    trap 'exit 143' INT TERM # Shows what it has when someone stops it, such as a test that hangs.
    "$@" > "$said" 2>&1
    : > "$said"

# What CI runs on every change: `check`, `test` and `build`, and that each commit has no secret and a place in the changelog
ci: check && test build
    just quiet betterleaks git --redact --no-banner --log-level=warn .
    just quiet git-cliff --unreleased

# No dependency with a known vulnerability. CI runs it every day
audit:
    just quiet uv audit --locked --preview-features audit-command

# Whether tests show all that was agreed, by the results of the last `just test`. A release needs it
[private]
[script]
covered:
    ! compgen -G "docs/qms/*.md" > /dev/null || just quiet qms check --strict dist/tests/*.xml

# Writes the next version, read from the commits, into the changelog and the packages. `just release major` picks it
[script]
release bump="auto": test covered
    just quiet git-cliff --bump "$1" --output CHANGELOG.md
    version=$(RUST_LOG=warn git-cliff --bump "$1" --bumped-version | tr -d v)
    just quiet uv version "$version"
    echo "Next: commit this and merge it. Then, on the merged commit: git tag -m v$version v$version && git push origin v$version"
