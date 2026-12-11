# Adoption, policy and lifecycle

The payload is a static set of regular files. [Copier](https://copier.readthedocs.io/)
9.19.1 is the consumer installation and update mechanism. Reading and applying
the guidance never needs Copier, Python, network access or another kit. Copier is
not a runtime dependency.

The template owns only `.ai-engineering/**` and
`.copier-answers.ai-engineering.yml`. It does not render, merge or overwrite a
consumer's root `AGENTS.md`, `README.md`, project policy, source, tests,
documentation, CI configuration, native tool settings or another kit namespace.

## Supported operational preconditions

The procedure supports an ordinary Git repository when all of these hold:

- At least one commit exists and Git is 2.40 or newer.
- The tracked index and working tree are clean at the initial checkpoint.
  Untracked and ignored consumer files may exist and are preserved.
- You have exclusive consumer write access during capture, review and promotion.
- The source revision is reviewed and immutable: a full commit or a tag that
  never moves.
- The managed paths and any coordinated consumer changes are explicitly
  authorized by the project owner.
- No merge, rebase, cherry-pick or other Git operation is unresolved.
- No namespace or ownership conflict exists for `.ai-engineering/` or its
  answers file.

Unsupported or uncertain states cause a safe refusal. The procedure does not
repair an arbitrary consumer repository. Paths may contain spaces or colons.
File names containing newlines are outside the supported scope. Authorized
consumer paths are supplied as whitespace-free relative paths.

The `python3` on `PATH` must be the interpreter that can `import yaml`. Installing
Copier with `uv tool install` or `pipx` does not necessarily install PyYAML into
an unrelated system `python3`; use the interpreter from the Copier environment or
install PyYAML into the interpreter you invoke. PyYAML is used only to parse
answers files. It is not a consumer runtime.

## One authoritative lifecycle

Install, update and rollback share setup, preflight, checkpoint capture, staging,
candidate review and verification, commit, promotion, live verification and
disposal. The staged operation is `copier copy`, `copier update` or
`git revert --no-commit` respectively.

The shell blocks on this page are the single authoritative procedure. The
maintainer regression extracts and executes these blocks directly against
disposable Git fixtures. From the consumer repository, start `/bin/sh -eu`. Set
the inputs and run setup once, then load the blocks marked `# kit-step: helpers`
or `# kit-step: helpers-*` in page order. Run each operation block directly in
that same shell. Calling an operation as a condition for `if`, `!`, `&&` or
`||` can suppress fail-fast behaviour. If a command fails or the shell exits,
stop and follow [the failure procedure](#conflict-and-failure-recovery) before
starting a new attempt.

For install, run the source review, install preflight, checkpoint, staging,
install preview and install blocks in that order. Make any explicitly authorised
routing and policy edits in staging. Run the review and verification blocks,
inspect the pinned diff, and approve the tree before running the install commit
block. Then run promotion, live verification and disposal in order. Follow the
[update](#update) and [rollback](#rollback) sequences for those operations.

A refusal before promotion leaves the live consumer at its checkpoint or at the
detected changed state. This procedure never runs `git clean`, `git reset
--hard`, an automatic stash, a forced branch move or a broad filesystem cleanup
on the live consumer.

## Ownership

The export owns only the files listed in `MANIFEST.sha256` under `.ai-engineering/`
and its own answers file. The consumer keeps ownership of source code, tests, CI,
root instructions, project policy, native tool configuration and every other kit
namespace. Routing lines in the consumer's `AGENTS.md`, the policy page and any
example copied from this file are explicit consumer changes, reviewed with the
export but not owned by it.

Standalone destination: `.ai-engineering/`.
Reserved future Python-controlled copy: `.ai-python/kit/engineering/`.
Both hold identical bytes; a project activates exactly one route.

## Pinned source and expected identity

A consumer authorizes one source identity and one immutable revision. Keep these
values separate:

| Value | Meaning |
| --- | --- |
| `KIT_SOURCE` | The identity Copier records in the answers file: the canonical hosted URL or the prepared local path. |
| `KIT_CHECKOUT` | A clean local Git checkout of the same source, used to inspect Git objects and `approved-export.json`. |
| `REF` | A full commit or an immutable tag in `KIT_CHECKOUT`. Never a moving branch. |
| `FULL_COMMIT` | The full commit that `REF` resolves to. |
| `EXPECTED` | The approved digest of `MANIFEST.sha256` at `FULL_COMMIT`. |
| `ADOPTED_SOURCE`, `ADOPTED_COMMIT`, `ADOPTED_DIGEST` | The currently installed identity, full commit and manifest digest, verified before an update or rollback. |
| `RESTORE_SOURCE`, `RESTORE_COMMIT`, `RESTORE_DIGEST` | The earlier adopted Engineering Kit source identity, full source commit and manifest digest. |
| `ROLLBACK_COMMIT` | The reviewed update commit in the consumer repository that staging will revert. |
| `TARGET_SOURCE`, `TARGET_COMMIT`, `TARGET_DIGEST` | The candidate identity, full commit and manifest digest. |
| `CHECKPOINT` | The captured live consumer commit and state. |
| `REVIEWED_TREE` | The native Git tree containing the complete staged content to review and approve. |
| `CANDIDATE` | The exact committed staging candidate approved for promotion. |

For a local source, `KIT_SOURCE` and `KIT_CHECKOUT` are the same absolute path.
Set them with quoted assignments.

```sh
KIT_SOURCE='/path/to/reviewed source'
KIT_CHECKOUT=$KIT_SOURCE
REF='full-commit-or-immutable-tag'
```

## Setup

Run the setup block once in the shell that will execute the procedure. It defines
every required variable and temporary path before use. `SCRATCH`, `STAGE_PARENT`
and `STAGE_BRANCH` may be pre-set when resuming a reviewed session; otherwise
private temporary locations are created.

```sh
# kit-step: setup
set -eu
: "${KIT_SOURCE:?set KIT_SOURCE to the reviewed source identity}"
: "${KIT_CHECKOUT:?set KIT_CHECKOUT to a clean local checkout of that source}"
: "${REF:?set REF to the reviewed full commit or immutable tag}"

CONSUMER=${CONSUMER:-$(git rev-parse --show-toplevel)}
SCRATCH=${SCRATCH:-$(mktemp -d "${TMPDIR:-/tmp}/kit-lifecycle.XXXXXX")}
STAGE_PARENT=${STAGE_PARENT:-$(mktemp -d "${TMPDIR:-/tmp}/kit-stage.XXXXXX")}
STAGE=$STAGE_PARENT/worktree
STAGE_BRANCH=${STAGE_BRANCH:-kit-stage-$$}
CHECKPOINT=$SCRATCH/checkpoint
BRANCH=$SCRATCH/branch
STATUS=$SCRATCH/status
INDEX=$SCRATCH/index
RESERVED=$SCRATCH/reserved
DELTA=$SCRATCH/delta
ADDED=$SCRATCH/added
AUTHORISED_PATHS=${AUTHORISED_PATHS:-}
mkdir -p "$SCRATCH" "$STAGE_PARENT"
cd "$CONSUMER"

for tool in git copier python3 sha256sum find awk sed sort diff grep mktemp; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "missing required tool: $tool" >&2
        exit 1
    fi
done
python3 - <<'PY'
import subprocess
import sys

try:
    import yaml  # noqa: F401
except ImportError:
    raise SystemExit("python3 cannot import PyYAML; use the interpreter installed with Copier")

version = subprocess.run(
    ["git", "--version"], capture_output=True, text=True, check=True
).stdout.split()[2]
if tuple(int(part) for part in version.split(".")[:2]) < (2, 40):
    raise SystemExit(f"Git 2.40 or newer is required, found {version}")
if sys.version_info < (3, 11):
    raise SystemExit(f"Python 3.11 or newer is required, found {sys.version.split()[0]}")
PY
if ! copier --version | grep -qF '9.19.1'; then
    echo "Copier 9.19.1 is required" >&2
    exit 1
fi

if [ -n "$(git -C "$KIT_CHECKOUT" status --porcelain)" ]; then
    echo "reviewed source checkout is dirty" >&2
    exit 1
fi
FULL_COMMIT=$(git -C "$KIT_CHECKOUT" rev-parse --verify "$REF^{commit}")
EXPECTED=$(git -C "$KIT_CHECKOUT" show "$FULL_COMMIT:approved-export.json" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["manifest_sha256"])')
test -n "$EXPECTED"
ADOPTED_SOURCE=${ADOPTED_SOURCE:-$KIT_SOURCE}
RESTORE_SOURCE=${RESTORE_SOURCE:-$KIT_SOURCE}
TARGET_SOURCE=${TARGET_SOURCE:-$KIT_SOURCE}
TARGET_COMMIT=${TARGET_COMMIT:-$FULL_COMMIT}
TARGET_DIGEST=${TARGET_DIGEST:-$EXPECTED}
OPERATION=${OPERATION:-}
```

## Shared native checks

These small functions wrap native Git, SHA-256 and Python commands. They are the
checks referenced by the lifecycle below.

```sh
# kit-step: helpers
reserved_state() {
    for path in .ai-engineering .copier-answers.ai-engineering.yml; do
        if [ -L "$path" ]; then
            printf '%s symlink\n' "$path"
        elif [ -d "$path" ]; then
            printf '%s directory\n' "$path"
        elif [ -e "$path" ]; then
            printf '%s file\n' "$path"
        else
            printf '%s absent\n' "$path"
        fi
    done
}

assert_reserved_expected() {
    case "$OPERATION" in
        install)
            grep -qx '.ai-engineering absent' "$1" || {
                echo "install requires .ai-engineering to be absent" >&2
                return 1
            }
            grep -qx '.copier-answers.ai-engineering.yml absent' "$1" || {
                echo "install requires the answers file to be absent" >&2
                return 1
            }
            ;;
        update|rollback)
            grep -qx '.ai-engineering directory' "$1" || {
                echo "$OPERATION requires an installed .ai-engineering directory" >&2
                return 1
            }
            grep -qx '.copier-answers.ai-engineering.yml file' "$1" || {
                echo "$OPERATION requires a tracked regular answers file" >&2
                return 1
            }
            ;;
        *)
            echo "set OPERATION to install, update or rollback first" >&2
            return 1
            ;;
    esac
}

capture_checkpoint() {
    cd "$CONSUMER"
    test "$(git rev-parse --show-toplevel)" = "$CONSUMER" || {
        echo "not at the consumer repository root: $CONSUMER" >&2
        return 1
    }
    test -z "$(git status --porcelain --untracked-files=no)" || {
        echo "consumer checkpoint is dirty" >&2
        return 1
    }
    git rev-parse HEAD > "$CHECKPOINT"
    { git symbolic-ref --quiet --short HEAD || echo detached; } > "$BRANCH"
    git status --porcelain --ignored --untracked-files=all > "$STATUS"
    git ls-files -s > "$INDEX"
    reserved_state > "$RESERVED"
    assert_reserved_expected "$RESERVED"
}

assert_checkpoint() {
    label=$1
    cd "$CONSUMER"
    test "$(git rev-parse --show-toplevel)" = "$CONSUMER" || {
        echo "$label: not at the consumer repository root" >&2
        return 1
    }
    test "$(git rev-parse HEAD)" = "$(cat "$CHECKPOINT")" || {
        echo "$label: live HEAD moved from the checkpoint" >&2
        return 1
    }
    if [ "$(git symbolic-ref --quiet --short HEAD || echo detached)" != "$(cat "$BRANCH")" ]; then
        echo "$label: live branch or detached state changed" >&2
        return 1
    fi
    test -z "$(git status --porcelain --untracked-files=no)" || {
        echo "$label: tracked index or worktree changed" >&2
        return 1
    }
    git status --porcelain --ignored --untracked-files=all | diff - "$STATUS" >/dev/null || {
        echo "$label: untracked or ignored path state changed" >&2
        return 1
    }
    git ls-files -s | diff - "$INDEX" >/dev/null || {
        echo "$label: index snapshot changed" >&2
        return 1
    }
    reserved_state | diff - "$RESERVED" >/dev/null || {
        echo "$label: reserved path state changed" >&2
        return 1
    }
    assert_reserved_expected "$RESERVED"
}

verify_payload() {
    payload=$1
    expected=$2
    test -d "$payload" || { echo "missing payload: $payload" >&2; return 1; }
    test -f "$payload/MANIFEST.sha256" || { echo "missing manifest: $payload" >&2; return 1; }
    test "$(cat "$payload/FORMAT")" = 1 || { echo "unsupported export format" >&2; return 1; }
    (cd "$payload" && sha256sum -c --strict --quiet MANIFEST.sha256) || {
        echo "payload bytes differ from MANIFEST.sha256" >&2
        return 1
    }
    test "$(sha256sum "$payload/MANIFEST.sha256" | cut -d' ' -f1)" = "$expected" || {
        echo "manifest digest is not the approved digest" >&2
        return 1
    }
    if [ -n "$(find "$payload" -mindepth 1 ! -type f ! -type d -print)" ]; then
        echo "payload contains a symlink or special file" >&2
        return 1
    fi
    if [ -n "$(find "$payload" -type f -perm /111 -print)" ]; then
        echo "payload contains an executable file" >&2
        return 1
    fi
    actual=$(cd "$payload" && find . -type f ! -name MANIFEST.sha256 \
        | sed 's|^\./||' | LC_ALL=C sort)
    listed=$(awk '{print substr($0,67)}' "$payload/MANIFEST.sha256" | LC_ALL=C sort)
    if [ "$actual" != "$listed" ]; then
        echo "payload inventory does not match MANIFEST.sha256" >&2
        return 1
    fi
    tracked=$(git ls-files -- "$payload" | LC_ALL=C sort)
    expected_tracked=$( { awk -v prefix="$payload/" '{print prefix substr($0,67)}' \
        "$payload/MANIFEST.sha256"; printf '%s\n' "$payload/MANIFEST.sha256"; } \
        | LC_ALL=C sort)
    if [ "$tracked" != "$expected_tracked" ]; then
        echo "payload tracked inventory differs from MANIFEST.sha256" >&2
        return 1
    fi
}

verify_answers() {
    expected_commit=$1
    expected_source=$2
    test -f .copier-answers.ai-engineering.yml || { echo "missing answers file" >&2; return 1; }
    test ! -L .copier-answers.ai-engineering.yml || { echo "answers file is a symlink" >&2; return 1; }
    python3 - "$KIT_CHECKOUT" "$expected_commit" "$expected_source" <<'PY'
import subprocess
import sys

import yaml

checkout, expected_commit, expected_source = sys.argv[1:4]
with open(".copier-answers.ai-engineering.yml", encoding="utf-8") as handle:
    data = yaml.safe_load(handle)
if not isinstance(data, dict):
    raise SystemExit("answers file is not a mapping")
recorded = str(data.get("_commit", ""))
if not recorded:
    raise SystemExit("answers file has no _commit")
resolved = subprocess.run(
    ["git", "-C", checkout, "rev-parse", "--verify", recorded + "^{commit}"],
    check=True,
    capture_output=True,
    text=True,
).stdout.strip()
if resolved != expected_commit:
    raise SystemExit(f"answers commit {recorded!r} resolves to {resolved}, not {expected_commit}")
recorded_source = str(data.get("_src_path", ""))
if recorded_source.rstrip("/") != expected_source.rstrip("/"):
    raise SystemExit(f"answers source {recorded_source!r} is not {expected_source!r}")
PY
}

commit_candidate() {
    message=$1
    cd "$STAGE"
    git commit -m "$message"
    CANDIDATE=$(git rev-parse HEAD)
    test -z "$(git status --porcelain)" || {
        echo "staging area is not clean after the candidate commit" >&2
        return 1
    }
}
```

## Inspect the reviewed source

Run this before an install or update. It verifies the complete rendered inventory,
not only the managed payload: an extra root file would otherwise render into the
consumer.

```sh
# kit-step: review-source
review_source() {
    test -z "$(git -C "$KIT_CHECKOUT" status --porcelain)"
    REVIEWED_COMMIT=$(git -C "$KIT_CHECKOUT" rev-parse --verify "$REF^{commit}")
    test "$REVIEWED_COMMIT" = "$FULL_COMMIT"
    git -C "$KIT_CHECKOUT" ls-tree -r "$FULL_COMMIT" -- template > "$SCRATCH/source-tree"
    while IFS="$(printf '\t')" read -r meta path; do
        [ -n "$path" ] || continue
        set -- $meta
        mode=$1
        type=$2
        case "$path" in
            'template/{{ _copier_conf.answers_file }}.jinja'|template/.ai-engineering/*) ;;
            *)
                echo "source renders an unexpected path: $path" >&2
                return 1
                ;;
        esac
        if [ "$mode" != 100644 ] || [ "$type" != blob ]; then
            echo "source entry is not a regular file: $path ($mode $type)" >&2
            return 1
        fi
    done < "$SCRATCH/source-tree"

    git -C "$KIT_CHECKOUT" show "$FULL_COMMIT:copier.yml" > "$SCRATCH/copier.yml"
    for setting in \
        '_subdirectory: template' \
        '_answers_file: .copier-answers.ai-engineering.yml' \
        '_min_copier_version: "9.19.1"' \
        '_templates_suffix: .jinja'
    do
        grep -qF "$setting" "$SCRATCH/copier.yml" || {
            echo "copier.yml is missing: $setting" >&2
            return 1
        }
    done
    if grep -qE '^_(tasks|migrations|jinja_extensions):' "$SCRATCH/copier.yml"; then
        echo "copier.yml must not define tasks, migrations or Jinja extensions" >&2
        return 1
    fi

    test "$(git -C "$KIT_CHECKOUT" show "$FULL_COMMIT:template/.ai-engineering/FORMAT")" = 1 || {
        echo "source FORMAT is not the supported version 1" >&2
        return 1
    }
    git -C "$KIT_CHECKOUT" show "$FULL_COMMIT:template/.ai-engineering/MANIFEST.sha256" \
        > "$SCRATCH/source-manifest"
    RECORDED_DIGEST=$(sha256sum "$SCRATCH/source-manifest" | cut -d' ' -f1)
    test "$RECORDED_DIGEST" = "$EXPECTED" || {
        echo "approved-export.json does not match the source manifest" >&2
        return 1
    }
    git -C "$KIT_CHECKOUT" ls-tree -r --name-only "$FULL_COMMIT" \
        -- template/.ai-engineering \
        | sed 's|^template/.ai-engineering/||' \
        | grep -v '^MANIFEST.sha256$' | LC_ALL=C sort > "$SCRATCH/source-files"
    awk '{print substr($0,67)}' "$SCRATCH/source-manifest" | LC_ALL=C sort \
        > "$SCRATCH/source-manifest-paths"
    if ! diff "$SCRATCH/source-files" "$SCRATCH/source-manifest-paths" >/dev/null; then
        echo "source manifest inventory differs from the source payload" >&2
        return 1
    fi
    while IFS= read -r line; do
        [ -n "$line" ] || continue
        digest=${line%%  *}
        rel=${line#*  }
        actual=$(git -C "$KIT_CHECKOUT" show "$FULL_COMMIT:template/.ai-engineering/$rel" \
            | sha256sum | cut -d' ' -f1)
        if [ "$actual" != "$digest" ]; then
            echo "source digest mismatch: $rel" >&2
            return 1
        fi
    done < "$SCRATCH/source-manifest"
}
review_source
```

## Install preflight

An install requires both reserved destinations to be absent and neither to be
ignored. `test -e` alone would miss a dangling symlink, so the reserved-state
snapshot records that case too.

```sh
# kit-step: install-preflight
install_preflight() {
    OPERATION=install
    cd "$CONSUMER"
    reserved_state > "$RESERVED"
    assert_reserved_expected "$RESERVED"
    if git check-ignore -q .ai-engineering/; then
        echo "managed destination is ignored by the consumer" >&2
        return 1
    fi
    if git check-ignore -q .copier-answers.ai-engineering.yml; then
        echo "answers file is ignored by the consumer" >&2
        return 1
    fi
    TARGET_SOURCE=$KIT_SOURCE
    TARGET_COMMIT=$FULL_COMMIT
    TARGET_DIGEST=$EXPECTED
}
install_preflight
```

## Update preflight

An update requires the previously adopted managed directory and answers file.
Compare the installed payload against the previously retained digest and resolve
the recorded answers revision to its full commit. Do not reuse the new target
values for the old lineage.

```sh
# kit-step: update-preflight
update_preflight() {
    OPERATION=update
    : "${ADOPTED_DIGEST:?set ADOPTED_DIGEST to the digest recorded outside the managed tree}"
    : "${ADOPTED_COMMIT:?set ADOPTED_COMMIT to the previously adopted full commit}"
    cd "$CONSUMER"
    reserved_state > "$RESERVED"
    assert_reserved_expected "$RESERVED"
    verify_payload .ai-engineering "$ADOPTED_DIGEST"
    git ls-files --error-unmatch -- .copier-answers.ai-engineering.yml >/dev/null || {
        echo "answers file is not tracked by the consumer" >&2
        return 1
    }
    verify_answers "$ADOPTED_COMMIT" "$ADOPTED_SOURCE"
    TARGET_SOURCE=$KIT_SOURCE
    TARGET_COMMIT=$FULL_COMMIT
    TARGET_DIGEST=$EXPECTED
}
update_preflight
```

A foreign `_src_path`, an unknown `_commit`, a non-regular answers file, a digest
mismatch, drift or an unexpected installed path is a refusal. Stop and restore
the approved managed payload and answers file before updating. Copier may record a
tag, a short hash or a `git describe` form; always resolve it to the full commit
and never compare the raw text with a regular expression. YAML values may be
quoted, so parse the document rather than matching lines.

```sh
# kit-step: helpers-checkpoint
checkpoint_consumer() {
    capture_checkpoint
}

create_stage_worktree() {
    cd "$CONSUMER"
    if [ -e "$STAGE" ] || [ -L "$STAGE" ]; then
        echo "staging path already exists: $STAGE" >&2
        return 1
    fi
    if git rev-parse --verify --quiet "refs/heads/$STAGE_BRANCH" >/dev/null; then
        echo "staging branch already exists: $STAGE_BRANCH" >&2
        return 1
    fi
    git worktree add -b "$STAGE_BRANCH" "$STAGE" "$(cat "$CHECKPOINT")"
    (cd "$STAGE" && reserved_state > "$SCRATCH/stage-reserved")
    assert_reserved_expected "$SCRATCH/stage-reserved"
}
```

## Capture the consumer checkpoint

For every operation, capture the exact live identity and state before
creating staging. The reserved-path expectation follows the operation selected
above.

```sh
# kit-step: checkpoint
checkpoint_consumer
```

## Stage in a disposable Git worktree

Create the worktree outside the consumer tree at the captured commit. Copier
writes only into this checkout; the live consumer is untouched.

```sh
# kit-step: stage
create_stage_worktree
```

## Run the native operation

```sh
# kit-step: helpers-operation
install_preview() {
    cd "$STAGE"
    copier copy --pretend --defaults --vcs-ref "$REF" \
        --answers-file .copier-answers.ai-engineering.yml "$KIT_SOURCE" .
    test ! -e .ai-engineering && test ! -L .ai-engineering
    test ! -e .copier-answers.ai-engineering.yml
    test -z "$(git status --porcelain --ignored --untracked-files=all)"
}

install_candidate() {
    cd "$STAGE"
    copier copy --defaults --vcs-ref "$REF" \
        --answers-file .copier-answers.ai-engineering.yml "$KIT_SOURCE" .
}

update_preview() {
    cd "$STAGE"
    before=$(git status --porcelain --ignored --untracked-files=all)
    copier update --pretend --defaults --vcs-ref "$REF" \
        --answers-file .copier-answers.ai-engineering.yml
    after=$(git status --porcelain --ignored --untracked-files=all)
    test "$before" = "$after" || {
        echo "copier update preview changed staging" >&2
        return 1
    }
}

update_candidate() {
    cd "$STAGE"
    copier update --defaults --vcs-ref "$REF" \
        --answers-file .copier-answers.ai-engineering.yml
}

review_candidate() {
    cd "$STAGE"
    git add -A
    git add -f -- .ai-engineering .copier-answers.ai-engineering.yml
    git diff --cached --name-status --no-renames "$(cat "$CHECKPOINT")" > "$DELTA"
    while IFS="$(printf '\t')" read -r status path; do
        [ -n "$path" ] || continue
        case "$status" in
            A|M|D) ;;
            *)
                echo "candidate has an unresolved status: $status $path" >&2
                return 1
                ;;
        esac
        case "$path" in
            .ai-engineering/*|.copier-answers.ai-engineering.yml) ;;
            *)
                authorised=0
                for allowed in $AUTHORISED_PATHS; do
                    [ "$path" = "$allowed" ] && authorised=1
                done
                if [ "$authorised" -ne 1 ]; then
                    echo "candidate path is not authorized: $path" >&2
                    return 1
                fi
                ;;
        esac
    done < "$DELTA"
    REVIEWED_TREE=$(git write-tree)
}

verify_candidate() {
    cd "$STAGE"
    if grep -RInE '^(<<<<<<<|=======|>>>>>>>)' \
        .ai-engineering .copier-answers.ai-engineering.yml; then
        echo "candidate contains conflict markers" >&2
        return 1
    fi
    if find . -name '*.rej' -not -path './.git/*' -print -quit | grep -q .; then
        echo "candidate contains reject artifacts" >&2
        return 1
    fi
    verify_payload .ai-engineering "$TARGET_DIGEST"
    verify_answers "$TARGET_COMMIT" "$TARGET_SOURCE"
    test -z "$(git diff --name-only)" || {
        echo "candidate has unstaged changes after review" >&2
        return 1
    }
    test -z "$(git ls-files --others --exclude-standard)" || {
        echo "candidate has untracked changes after review" >&2
        return 1
    }
}
```

A preview is a report, not a transaction. It must not write into staging.

```sh
# kit-step: install-preview
install_preview
```

```sh
# kit-step: install
install_candidate
```

```sh
# kit-step: update-preview
update_preview
```

```sh
# kit-step: update
update_candidate
```

## Review and verify the complete candidate

Add all explicitly authorized routing and policy changes in staging before the
final review. The review block stages the complete delta and records its native
Git tree.

```sh
# kit-step: review
review_candidate
```

```sh
# kit-step: verify-candidate
verify_candidate
```

Inspect the exact staged changes with
`git --no-pager diff --no-renames "$(cat "$CHECKPOINT")" "$REVIEWED_TREE"`
from staging. Approve the complete diff, including file contents and modes,
and record `REVIEWED_TREE` in the adoption evidence. If further edits are
needed, repeat review, verification and approval before committing.

The installed inventory must equal the reviewed manifest and the complete source
template inventory, including additions and deletions. A valid digest covers
managed content only; it does not excuse an unexpected root path in the candidate.

## Commit the authorized candidate

Run the commit block for the selected operation in staging. The commit uses the
staged index. Promotion compares the commit's tree with the approved tree.

```sh
# kit-step: commit
commit_candidate "adopt engineering export at $TARGET_COMMIT"
```

```sh
# kit-step: commit-update
commit_candidate "update engineering export at $TARGET_COMMIT"
```

```sh
# kit-step: commit-rollback
commit_candidate "rollback engineering export to $TARGET_COMMIT"
```

For a first installation or adoption, add the routing block below to the
consumer `AGENTS.md` and create `docs/engineering-policy.md` in staging before the
review above, so both are part of the same reviewed candidate. Set
`AUTHORISED_PATHS='AGENTS.md docs/engineering-policy.md'`. The snippet is inert;
copying it is an explicit consumer change.

```markdown
## Engineering baseline

- Requirements: `.ai-engineering/requirements.md`
- Project policy: `docs/engineering-policy.md`
- Task routes: `.ai-engineering/tasks.md`
- Skills: `.ai-engineering/skills/<name>/SKILL.md` (open manually)
```

Mandatory guidance resolves inside `.ai-engineering/` with no skill activated and
no network access. Skills are opt-in and grant no permissions. If a host discovers
skills automatically, register one location per skill name; a second active copy
of the same name blocks activation.

## Shared promotion and disposal helpers

```sh
# kit-step: helpers-promote
promote_candidate() {
    cd "$CONSUMER"
    assert_checkpoint promotion
    test "$(git rev-parse --verify "$CANDIDATE^{commit}")" = "$CANDIDATE" || {
        echo "candidate is not the exact committed revision" >&2
        return 1
    }
    git merge-base --is-ancestor "$(cat "$CHECKPOINT")" "$CANDIDATE" || {
        echo "candidate does not descend from the captured checkpoint" >&2
        return 1
    }
    if [ "$(git rev-parse "$CANDIDATE^{tree}")" != "$REVIEWED_TREE" ]; then
        echo "committed candidate differs from the reviewed tree" >&2
        return 1
    fi
    git diff --name-status --no-renames --diff-filter=A \
        "$(cat "$CHECKPOINT")" "$CANDIDATE" > "$ADDED"
    while IFS="$(printf '\t')" read -r status path; do
        [ -n "$path" ] || continue
        if [ -e "$path" ] || [ -L "$path" ]; then
            echo "refusing to overwrite live path: $path" >&2
            return 1
        fi
        parent=$(dirname -- "$path")
        while [ "$parent" != "." ] && [ "$parent" != "/" ]; do
            if [ -e "$parent" ] && [ ! -d "$parent" ]; then
                echo "refusing: parent is not a directory: $parent" >&2
                return 1
            fi
            parent=$(dirname -- "$parent")
        done
    done < "$ADDED"
    git merge --ff-only --no-overwrite-ignore "$CANDIDATE"
}

verify_live() {
    cd "$CONSUMER"
    test "$(git rev-parse HEAD)" = "$CANDIDATE" || {
        echo "live HEAD is not the approved candidate" >&2
        return 1
    }
    test "$(git symbolic-ref --quiet --short HEAD || echo detached)" = "$(cat "$BRANCH")" || {
        echo "live branch or detached state changed after promotion" >&2
        return 1
    }
    verify_payload .ai-engineering "$TARGET_DIGEST"
    verify_answers "$TARGET_COMMIT" "$TARGET_SOURCE"
    git status --porcelain --ignored --untracked-files=all | diff - "$STATUS" >/dev/null || {
        echo "live untracked or ignored state changed after promotion" >&2
        return 1
    }
}

discard_stage() {
    cd "$CONSUMER"
    if [ -e "$STAGE" ]; then
        git worktree remove --force "$STAGE"
    fi
    git worktree prune
    git branch -D "$STAGE_BRANCH" >/dev/null 2>&1 || true
    rm -rf "$STAGE_PARENT"
}
```

## Promote the exact candidate

Re-check the live consumer immediately before promotion. The commit, branch or
detached state, tracked status, index snapshot, untracked and ignored path state,
reserved-path occupancy and approved candidate tree must still match. A branch
switch at the same commit is a changed checkpoint. An empty reserved directory is
a collision even when Git status does not show it.

```sh
# kit-step: promote
promote_candidate
```

`--no-overwrite-ignore` protects ignored files from the ref update. The explicit
preconditions above protect branch identity, the exact approved tree, untracked
data and reserved-path occupancy. The command alone is not the safety contract.
If a newly introduced tracked path would overwrite untracked or ignored consumer
data, promotion is refused. That data is never deleted, moved, stashed, tracked or
overwritten automatically.

## Verify the live result and dispose of staging

```sh
# kit-step: verify-live
verify_live
```

```sh
# kit-step: discard
discard_stage
```

## Update

An update uses the same checkpoint, staging, verification, review, commit,
promotion and disposal steps. Set the adopted values from the consumer record
before the update preflight, then run `copier update` instead of `copier copy` in
staging. A failed or conflicting update stays in staging.

Set `ADOPTED_DIGEST` from the consumer record, `ADOPTED_COMMIT` to the full
previously adopted commit and `ADOPTED_SOURCE` to the adopted identity. Then run,
in order: `review_source`, `update_preflight`, `checkpoint_consumer`,
`create_stage_worktree`, `update_preview`, `update_candidate`. Apply authorised
consumer edits in staging, run `review_candidate` and `verify_candidate`, then
inspect and approve the [pinned diff](#review-and-verify-the-complete-candidate).
Run
`commit_candidate "update engineering export at $TARGET_COMMIT"`,
`promote_candidate`, `verify_live`, `discard_stage`.

```sh
# kit-step: helpers-rollback
prepare_rollback_revert() {
    : "${ROLLBACK_COMMIT:?set ROLLBACK_COMMIT to the reviewed update commit}"
    : "${RESTORE_DIGEST:?set RESTORE_DIGEST to the digest to restore}"
    : "${RESTORE_COMMIT:?set RESTORE_COMMIT to the earlier Engineering Kit source commit}"
    cd "$STAGE"
    OPERATION=rollback
    if ! git revert --no-commit "$ROLLBACK_COMMIT"; then
        echo "rollback conflicts with later changes; stop for human review" >&2
        return 1
    fi
    TARGET_SOURCE=$RESTORE_SOURCE
    TARGET_COMMIT=$RESTORE_COMMIT
    TARGET_DIGEST=$RESTORE_DIGEST
}

record_uncertain_state() {
    cd "$CONSUMER"
    printf 'HEAD %s\n' "$(git rev-parse HEAD)"
    printf 'BRANCH %s\n' "$(git symbolic-ref --quiet --short HEAD || echo detached)"
    if [ -e .git/MERGE_HEAD ]; then
        printf 'MERGE_HEAD %s\n' "$(cat .git/MERGE_HEAD)"
    else
        printf 'MERGE_HEAD none\n'
    fi
    printf 'STATUS\n'
    git status --porcelain --ignored --untracked-files=all
    printf 'INDEX\n'
    git ls-files -s
    printf 'STAGED\n'
    git diff --cached --name-status
}
```

## Rollback

Rollback is a new reviewed consumer commit built in the same disposable staging
worktree. It restores the export, its answers lineage, routing and policy
together, while preserving unrelated consumer state. Do not run a live revert or
a live `git restore`.

Use the currently installed source revision for `REF` and set `ADOPTED_*` to the
currently installed state. Set `RESTORE_*` to the earlier Engineering Kit source
identity, revision and digest, and `ROLLBACK_COMMIT` to the reviewed consumer
update commit. Set `AUTHORISED_PATHS` to any consumer-owned paths explicitly
approved for the revert. After setup and the helper definitions, run
`update_preflight`, `checkpoint_consumer` and `create_stage_worktree` in order.
The revert block stops for human review if it conflicts with later work.

```sh
# kit-step: rollback-revert
prepare_rollback_revert
```

Run `review_candidate` and `verify_candidate`, then inspect and approve the
[pinned diff](#review-and-verify-the-complete-candidate). Run
`commit_candidate "rollback engineering export to $TARGET_COMMIT"`,
`promote_candidate`, `verify_live` and `discard_stage`. The rollback candidate is
reviewed and promoted exactly like an install or update, including the collision
checks at restored paths. A rejected rollback preserves the existing ignored
bytes, mode, index and ref.

## Project policy

Create `docs/engineering-policy.md`. It records choices and delegates concrete
settings to native configuration. Use links to stable requirement anchors instead
of copying obligation text. Record the adopted source revision and expected
manifest digest here, outside the managed tree.

```markdown
# Engineering policy

Adopted export: `.ai-engineering/` from <source-repository>@<commit>,
manifest SHA-256 `<digest>`, format 1.
Responsibilities, public boundaries and dependency direction: see
[ENG-ARCH-01](../.ai-engineering/requirements.md#eng-arch-01) and
`docs/adr/0003-module-boundaries.md`.

| Choice | Effective setting |
| --- | --- |
| Architecture | Modular layout; `parser` and `cli` are public modules; runtime dependencies point from `cli` to `parser` only. Native check: `import-linter` contract in `pyproject.toml`. |
| Dependencies (runtime / build / development / verification) | `minimal` / `reuse-first` / `balanced` / `balanced`; additions need the maintainer's approval in the change record. |
| Quality strictness | Standard baseline; lint config and thresholds are owned by the native tool configuration. |
| Tests | Deterministic behavioral and regression tests in the default run; oracle is the written contract; coverage authority is the native config; no network. |
| Documentation and contracts | Public behavior documented in module docstrings; internal detail is optional. |
| Complexity | Native lint thresholds; qualitative review for design. |
| Exceptions | One record per waiver, in `docs/engineering-exceptions.md`. |
```

In a language with a native declaration, link it; never duplicate the effective
value. In a language without one, record the effective choice directly. Docs Kit
keeps documentation conventions; the Planner keeps planning records.

## Conflict and failure recovery

A refusal before mutation leaves the live consumer at the reviewed checkpoint.
Verify the actual state, report the reason and capture a new checkpoint before
another attempt. A rejected candidate is discarded with staging only.

```sh
# kit-step: discard-rejected
discard_stage
```

For an interrupted promotion or any uncertain live state, stop immediately. Do
not mutate the consumer. Record the actual ref, branch, index, status and relevant
filesystem state, preserve every available byte and require an explicitly
reviewed recovery decision. Automatic recovery from every possible interruption
is not part of this contract.

```sh
# kit-step: record-uncertain
record_uncertain_state
```

After that record, a human may authorize exact, path-scoped recovery from a
reviewed revision with `git restore --source=<reviewed-commit> -- <exact path>`.
Do not use a broad path set, `git reset --hard`, `git clean`, an automatic stash
or a forced branch move. A refused operation does not prove that an
already-mutated state has been recovered.

An unresolved Copier conflict stays in staging. Resolve it in staging and
repeat candidate review, verification and approval before committing, or discard
staging and keep the previous approved consumer state.

## Evidence record

```markdown
- Claim: <decision or verification result>
- Revision: <commit> | worktree with `<diff fingerprint>`
- Dirty status: clean | listed paths
- Adopted: export format 1, manifest `<digest>`
- Source: `<identity>`, reviewed commit `<full commit>`; Copier recorded `<answers _commit>`
- Scope: <paths, requirements, environment>
- Commands: `<command>` → exit <code>; tool `<name> <version>`
- Results: passed / failed / skipped (<reason>) / not executed
- Findings and gaps: <ids, links, unknowns>
- Approvals: <approver, reviewed tree, candidate commit, scope>
```

## Offline use and static snapshots

After installation, reading and applying guidance needs no Copier, Python,
network, model, harness or other kit. Verification tools are provisioned separately
by the maintainer and are not part of consumer use.

A future Python Kit imports the approved payload directly as a static snapshot at
`.ai-python/kit/engineering/`. The maintainer may produce that snapshot from a
reviewed revision with `git archive`; it is not a second consumer installation
system and does not require Copier at read time.

## Compatibility

Supported: one active route, one export contract version, one policy per project.
Two copies may coexist only with identical normalized path, type and digest
inventories. A changed `FORMAT`, divergent inventory, tampered manifest, duplicate
active skill name, or two owners for one native setting blocks activation of the
affected scope until resolved by review, an authorized exception, or a compatible
revision. Independent Copier lineages for other kits start from disjoint answers
files and managed paths.
