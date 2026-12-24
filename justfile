# The project's commands: https://just.systems/man/en/
# `fix`, `check` and `test` take paths: `just check README.md` checks that file alone.

set default-list
set positional-arguments
set shell := ["bash", "-euo", "pipefail", "-c"]
set script-interpreter := ["bash", "-euo", "pipefail"]

# Installs the dependencies and the git hooks, after `mise install`
setup:
    uv sync --all-packages ${CI:+--locked}
    prek install --scope repo # In a worktree too: git keeps one set of hooks for all.

# Rewrites what a tool can fix, then checks
fix *paths:
    -@git ls-files -z --cached --others --exclude-standard --error-unmatch -- "$@" | prek run -qq --stage manual --files0-from /dev/stdin
    @just check "$@"

# Every check in prek.toml, on what git does not ignore: prints those that fail, and the notes that people left
check *paths:
    @git ls-files -z --cached --others --exclude-standard --error-unmatch -- "$@" | prek run --quiet --files0-from /dev/stdin
    @git grep --untracked -nE '(^|[^`])NOTE:' -- "$@" ':!justfile' || true

# The tests, and how much they cover. With arguments, only the tests they pick, without the coverage
test *args:
    uv run --locked pytest "${@:---cov}"
# What a release publishes, in dist/
build:
    uv build --out-dir dist/py

# Whether the tests catch enough planted mistakes. Slow: CI runs it after a merge
[script]
mutate:
    rm -rf mutants # A second run would trust results that a changed constant made wrong.
    uv run --locked mutmut run
    uv run --locked mutmut export-cicd-stats
    uv run --locked mutmut results # Those the tests missed: `uv run mutmut show <name>` shows one.
    jq --exit-status '.killed + .timeout >= 0.8 * .total or error("below 80%")' mutants/mutmut-cicd-stats.json > /dev/null

# What CI runs on every change: `check`, `test`, `build` and `qms`, and that each commit has no secret and a place in the changelog
ci: check && test build qms
    betterleaks git --redact --no-banner --log-level=warn .
    git-cliff --unreleased > /dev/null

# This project's own documents, checked against the tests as they are
qms:
    uv run --locked pytest --quiet --junit-xml=dist/tests.xml
    uv run --locked qms check --results dist/tests.xml

# No dependency with a known vulnerability. CI runs it every day
audit:
    uv audit --locked --preview-features audit-command

# Writes the next version, read from the commits, into the changelog and the packages. `just release major` picks it
[script]
release bump="auto":
    git-cliff --bump "$1" --output CHANGELOG.md
    version=$(git-cliff --bump "$1" --bumped-version | tr -d v)
    uv version "$version"
    echo "Commit and merge this, then tag that commit v$version and push the tag: that releases it."
