# Project lifecycle

Operational procedures for initialization, adoption, updates, and rollback. The [MVP architecture](../architecture/mvp.md#lifecycle) defines the contract; this page records the commands and review points for the implemented overlay.

## Prerequisites

- Linux and Git. Supported stable CPython series are 3.11 through 3.15; new projects default to `.python-version` `3.15.3` with `requires-python = ">=3.11"`.
- Copier 9.19.1, uv 0.13.15, just 1.59.0, and Gitleaks 8.30.1. See [toolchain](../reference/toolchain.md).
- A clean Git checkpoint for adoption and update work.

The template requires no Copier tasks, migrations, custom Jinja extensions, or trust flag.

## Initialize

For development, start in a local Git checkout of AI Python Kit. Set
`REVIEWED_SHA` to the full reviewed source commit and `STAGING` to a new absolute
path outside the target, on the same filesystem. The `v0.1.0` tag is planned for
release. Once published and reviewed, it can be used as `--vcs-ref v0.1.0` with
the GitHub repository as the source.

Render and validate the reviewed development revision:

```sh
KIT_SOURCE="$(git rev-parse --show-toplevel)"
copier copy --defaults --vcs-ref "${REVIEWED_SHA:?Set the reviewed commit SHA}" \
  "$KIT_SOURCE" "${STAGING:?Set the staging path}"
cd "$STAGING"
uv python install "$(cat .python-version)"
just --justfile .ai-python/kit/justfile --working-directory . validate
```

Review the staged answers and seed before promotion.

`validate` uses the pinned interpreter and standard library only. It rejects blank names, unsafe paths, empty profiles or test categories, unresolved architecture choices, missing native files, duplicate configuration authority, and invalid exception records. It does not install project dependencies or modify tracked files.

Then complete the proposal:

```sh
uv lock
just --justfile .ai-python/kit/justfile --working-directory . provision
just --justfile .ai-python/kit/justfile --working-directory . check
```

Review `.ai-python/kit/bootstrap/README.md`, `.copier-answers.ai-python-kit.yml`, `pyproject.toml`, `.python-version`, `.ai-python/policy.toml`, `.ai-python/config/`, source, tests, `AGENTS.md`, the root `justfile`, and CI. Promote the complete staging directory to a new destination on the same filesystem. Do not merge it into a nonempty directory. Commit the result as the first project checkpoint.

## Adopt

Start from a clean Git checkpoint on an adoption branch. Set `KIT_SOURCE` to an
absolute path to the Python Kit source checkout and `REVIEWED_SHA` to the full
reviewed commit. Run the following blocks in the same shell from the consumer
root. Use `/tmp` or set `ADOPTION_PARENT` to an existing absolute directory
outside the consumer worktree so the proposal does not dirty the checkpoint:

```sh
ADOPTION_SCRATCH="$(mktemp -d "${ADOPTION_PARENT:-/tmp}/ai-python-adopt.XXXXXXXX")"
copier copy --defaults -d creation_mode=adopt \
  -d display_name="Existing Project" -d distribution_name="existing-project" \
  -d package=existing_project --vcs-ref "${REVIEWED_SHA:?Set the reviewed commit SHA}" \
  "${KIT_SOURCE:?Set the kit checkout path}" "$ADOPTION_SCRATCH"
```

Run the read-only preflight from the project root, using the adapter from the scratch proposal:

```sh
python "$ADOPTION_SCRATCH/.ai-python/kit/adapter/ai_python_policy.py" adoption-preflight .
```

The preflight refuses a dirty worktree, an existing `.ai-python` namespace or answers file, symlink collisions, and duplicate root native configuration files or `pyproject.toml` tool sections using the same read-only conflict inventory as validation. It does not copy files. It does not inventory tool flags, ordinary CI settings, or project-specific overrides; review those project-owned files in the separate pre-integration review below.

After preflight succeeds, review the new overlay against an empty directory and
compare the routing snippet with any existing instructions. `diff` exits with
status 1 when it finds differences:

```sh
mkdir "$ADOPTION_SCRATCH/empty"
diff -ruN "$ADOPTION_SCRATCH/empty" "$ADOPTION_SCRATCH/.ai-python" || test "$?" -eq 1
if [ -f AGENTS.md ]; then
  diff -u AGENTS.md "$ADOPTION_SCRATCH/.ai-python/kit/bootstrap/adopt/AGENTS-snippet.md" || test "$?" -eq 1
fi
```

Integrate only the reserved overlay:

- Copy `.ai-python/kit/`, `.ai-python/config/`, `.ai-python/policy.toml`, and `.copier-answers.ai-python-kit.yml`.
- Preserve source, tests, README, root instructions, CI, and other kit namespaces such as `.ai-docs/`.
- Append the routing block from `bootstrap/adopt/AGENTS-snippet.md` to existing instructions.
- Add the root alias from `bootstrap/adopt/justfile` or call the same command from the consumer task runner.
- Review the rendered YAML at `bootstrap/adopt/ci.yml` and merge its Python
  steps into the existing workflow. Preserve workflow ownership and use the
  same pinned tools, provisioning command, and verification gate.
- Create `docs/architecture.md` from `bootstrap/adopt/architecture.md` or point `[architecture].reference` at an existing document.
- Add the reserved `ai-python-kit` group and explicit native configuration ownership to `pyproject.toml` in a separately reviewed change.
- Resolve duplicate root Ruff, mypy, Flake8, pytest, coverage, Import Linter, and Gitleaks configuration reported by preflight or validation. Redirect consumers to `.ai-python/config/` or the kit entry point before activation. Separately review tool flags, existing CI checks, root `ruff.toml`/`pyproject.toml` tool sections, and the exact `.python-version` patch.
- Migrate any minor-only `.python-version` selector and obsolete `D1` docstring suppressions as described in [the Python migration notes](#migrate-existing-python-version-selectors) and [Ruff D1 suppressions](#migrate-ruff-d1-suppressions).

Adoption never rewrites existing source or tests. Configuration conflicts are explicit merge decisions.

### Existing technical debt

Record a narrow baseline instead of weakening the whole gate:

- Add `[[exceptions]]` records with the original finding, owner, tracking reference, current threshold or scope, expiry, and human approval. See [exceptions](#exceptions).
- Component-metric exceptions must name an exact metric rule and include a positive integer `baseline` equal to the approved observed maximum. Use an exact repository-relative `path` for `metric.module_lines` and an exact `path:symbol` for function lines, cognitive complexity and Ruff metrics. New files or symbols have no matching exception; growing beyond the baseline fails even while the exception is valid. The adapter validates shape, matching, dates and the cap; human approval remains a separate authenticity check.
- Put native suppressions in the native config or the exact source line and point the record at them. Never add a blanket directory exclusion or disable the metrics stage.
- Disposition every `REVIEW metrics:` trigger and record the semantic architecture assessment; never clear a trigger by mechanically splitting cohesive code.
- Keep active gates for unaffected code.
- If a gate has no stable baseline, leave its full enforcement pending and mark the affected acceptance criteria unsatisfied. Do not report adoption complete.

Review the lock, provision the selected groups and extras, and run the
[canonical check](../reference/verification.md#entry-point) locally and on a pilot CI
branch before marking adoption complete.

## Update

Use the staged procedure below. Only files under
`.ai-python/kit/` and the Python answers file can enter the automatic update.
Project-owned seed changes can be reviewed in a separate consumer change.

Use an ordinary Git checkout with a clean tracked index and worktree, no Git
operation in progress, and exclusive write access during checkpoint checks and
promotion. Keep local changes in a reviewed checkpoint first. Untracked and
ignored files outside the reserved paths can stay. Use a reviewed, immutable
source ref and a source checkout with both the adopted and target revisions.
Copier reads the existing source identity from the answers file. For an offline
update, that identity must already refer to the available local source. Review
both revisions and release notes before proceeding. Use the same interpreter as
Copier for YAML parsing.

Run the applicable blocks in order in one Bash session from the consumer root.
Stop when a command refuses. The maintainer regression executes the marked
blocks directly.

### Capture the consumer checkpoint

For either operation, set `SOURCE_ID` to the approved Copier source (the exact
`_src_path`), `SOURCE_CHECKOUT` to its reviewed local Git checkout,
`ADOPTED_REVISION` to the full currently installed source commit,
`CREATION_MODE` to the original `init` or `adopt`, and `COPIER_PYTHON` to the
absolute path of the interpreter that has pinned Copier installed. Use a fresh
clone of the template source when inspecting an unfamiliar lineage. Set
`OPERATION=update` or `OPERATION=rollback` before running this block.

```bash
# lifecycle-step: capture
set -euo pipefail

[[ ${OPERATION:-} == update || ${OPERATION:-} == rollback ]] || {
    printf 'Set OPERATION to update or rollback.\n' >&2
    exit 1
}
refuse() { printf 'Python Kit %s refused: %s\n' "$OPERATION" "$*" >&2; exit 1; }
consumer=$(git rev-parse --show-toplevel)
cd "$consumer"
checkpoint=$(git rev-parse HEAD)
branch=$(git symbolic-ref --quiet HEAD || :)
kit=.ai-python/kit
answers=.copier-answers.ai-python-kit.yml
other_paths=(. ":(top,exclude,literal)$kit" ":(top,exclude,literal)$answers")

check_checkpoint() {
    [[ $(git rev-parse HEAD) == "$checkpoint" &&
       $(git symbolic-ref --quiet HEAD || :) == "$branch" ]] ||
        refuse 'consumer HEAD or branch changed. Start from a new checkpoint.'
    local state tracked index_tree extras
    for state in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply sequencer; do
        [[ ! -e $(git rev-parse --git-path "$state") ]] ||
            refuse "finish the current Git operation ($state) first."
    done
    index_tree=$(git write-tree)
    [[ $index_tree == "$(git rev-parse "$checkpoint^{tree}")" ]] ||
        refuse 'the consumer index differs from the checkpoint.'
    tracked=$(git status --porcelain=v1 --untracked-files=no)
    [[ -z $tracked ]] ||
        refuse 'tracked changes exist. Commit or resolve them before continuing.'
    check_reserved
    extras=$(git status --porcelain=v1 --untracked-files=all --ignored -- "$kit" "$answers")
    [[ -z $extras ]] || refuse "untracked or ignored reserved-path collision: $extras"
}

check_reserved() {
    [[ ! -L .ai-python && -d $kit && ! -L $kit && -f $answers && ! -L $answers ]] ||
        refuse 'expected a real kit directory and regular Python answers file.'
    local special
    special=$(find "$kit" ! -type d ! -type f -print)
    [[ -z $special ]] || refuse "non-regular reserved path: $special"
    git ls-files --error-unmatch -- "$answers" >/dev/null ||
        refuse 'the Python answers file must be tracked.'
    [[ -n $(git ls-files -- "$kit") ]] || refuse 'the installed kit must be tracked.'
    local index_entries
    index_entries=$(git ls-files -v -- "$kit" "$answers")
    if grep -qv '^H ' <<< "$index_entries"; then
        refuse 'clear hidden or unmerged index entries in the reserved paths.'
    fi
}

check_lineage() {
    "$COPIER_PYTHON" - "$OPERATION" "$answers" "$SOURCE_ID" "$SOURCE_CHECKOUT" "$CREATION_MODE" "$1" <<'PY'
import re
import subprocess
import sys
from pathlib import Path

import yaml

operation, answers, source, checkout, mode, revision = sys.argv[1:]
try:
    record = yaml.safe_load(Path(answers).read_bytes())
    if not isinstance(record, dict) or record.get("_src_path") != source:
        raise ValueError("the Python answers source differs from the approved source")
    if mode not in ("init", "adopt") or record.get("creation_mode") != mode:
        raise ValueError("the recorded creation mode differs from the approved lineage")
    recorded = record.get("_commit")
    if not isinstance(recorded, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+/\-]*", recorded):
        raise ValueError("the Python answers file has no valid recorded ref")
    resolved = subprocess.check_output(
        ["git", "-C", checkout, "rev-parse", "--verify", "--end-of-options", recorded + "^{commit}"],
        text=True,
    ).strip()
    if resolved != revision:
        raise ValueError(f"the Python answers revision is {resolved}, expected {revision}")
except (OSError, ValueError, yaml.YAMLError, subprocess.CalledProcessError) as error:
    sys.exit(f"Python Kit {operation} refused: {error}. Check the original lineage and reviewed commits.")
PY
}

stage_worktree() {
    scratch=$(mktemp -d)
    stage=$scratch/project
    git -c core.hooksPath=/dev/null worktree add --detach "$stage" "$checkpoint"
    cd "$stage"
}

check_target_revision() {
    [[ $(git -C "$SOURCE_CHECKOUT" rev-parse --verify --end-of-options "${TARGET_REVISION:?}^{commit}") == "$TARGET_REVISION" &&
       $TARGET_REVISION != "$ADOPTED_REVISION" ]] ||
        refuse 'select a different, full target commit ID.'
}

check_checkpoint
check_lineage "${ADOPTED_REVISION:?set the full adopted commit}"
```

### Stage the update

Set `TARGET_REVISION` to the full reviewed source commit. The target must
descend from the adopted revision. For rollback, use [Stage the rollback](#stage-the-rollback)
instead, then return to candidate review below.

```bash
# update-step: stage
check_target_revision
git -C "$SOURCE_CHECKOUT" merge-base --is-ancestor "$ADOPTED_REVISION" "$TARGET_REVISION" ||
    refuse 'the target must descend from the adopted source revision.'
stage_worktree
"$COPIER_PYTHON" -m copier update --answers-file "$answers" \
    --vcs-ref "$TARGET_REVISION" --conflict rej --skip-answered \
    --exclude '**' --exclude '!/.ai-python/kit' --exclude '!/.ai-python/kit/**' \
    --exclude '!/.copier-answers.ai-python-kit.yml'
```

### Review the exact candidate

```bash
# lifecycle-step: review
check_reserved
check_lineage "$TARGET_REVISION"
rejects=$(find . -name '*.rej' -print)
[[ -z $rejects ]] || refuse "resolve Copier rejects in staging: $rejects"
[[ -z $(git ls-files --unmerged) ]] || refuse 'resolve unmerged paths in staging.'
git diff --quiet -- "${other_paths[@]}" &&
    git diff --cached --quiet "$checkpoint" -- "${other_paths[@]}" ||
    refuse 'unexpected project-owned changes in staging. Inspect the complete diff.'
extras=$(git ls-files --others --exclude-standard -- "${other_paths[@]}")
ignored=$(git ls-files --others --ignored --exclude-standard)
[[ -z $extras && -z $ignored ]] ||
    refuse "unexpected untracked or ignored output in staging: $extras $ignored"
git add -A -- "$kit" "$answers"
if git grep --cached -I -n -E '^(<<<<<<< |>>>>>>> )' -- "$kit" "$answers"; then
    refuse 'resolve conflict markers in staging.'
else
    [[ $? == 1 ]] || refuse 'could not inspect staged paths for conflict markers.'
fi
reviewed_tree=$(git write-tree)
if [[ $OPERATION == rollback ]]; then
    git diff --quiet "$restore_parent" "$reviewed_tree" -- "$kit" "$answers" ||
        refuse 'rollback differs from the previous managed overlay and answers.'
    snapshot_path=$kit/engineering
    expected_snapshot=$(git -C "$SOURCE_CHECKOUT" ls-tree "$TARGET_REVISION:template" -- "$snapshot_path")
    actual_snapshot=$(git ls-tree "$reviewed_tree" -- "$snapshot_path")
    [[ $actual_snapshot == "$expected_snapshot" ]] ||
        refuse 'restored Engineering Kit snapshot differs from the reviewed Python source.'
fi
printf 'Reviewed tree %s\n' "$reviewed_tree"
git --no-pager diff --cached --no-renames --binary "$checkpoint"
```

Review this exact tree, including adds, removals, types, modes and the answers.
For rollback the tree must restore the prior managed paths and match the
reviewed Python source's Engineering Kit subtree, or its absence on a source
that predates the export. Check the source against the approved export and
manifest identity when it includes a snapshot. A self-consistent manifest
cannot establish that identity.

Run `just --justfile .ai-python/kit/justfile --working-directory . check` in
staging with the prepared tools and cache. Resolve disagreements and rerun
review and verification before approval; include reasoned dispositions for
applicable component-metric `REVIEW metrics:` triggers in the review evidence.
An incompatible schema, stale policy/gate combination, unexpected changes or
failed verification stops the operation. Record the tree ID and verification
outcomes. The consumer owner approves that exact tree and supplies the recorded
ID as `APPROVED_TREE`. A passing check is evidence for that decision.

### Commit and promote after approval

```bash
# lifecycle-step: promote
check_reserved
[[ ${APPROVED_TREE:?set the tree ID from the owner approval} == "$reviewed_tree" ]] ||
    refuse 'approval does not identify the reviewed tree.'
[[ $(git rev-parse HEAD) == "$checkpoint" && $(git write-tree) == "$reviewed_tree" ]] &&
    git diff --quiet && [[ -z $(git ls-files --others --exclude-standard) ]] ||
    refuse 'the staged checkpoint or reviewed files changed. Repeat candidate review.'
message="Update Python Kit to $TARGET_REVISION"
if [[ $OPERATION == rollback ]]; then
    message="Roll back Python Kit to $TARGET_REVISION (revert $ROLLBACK_COMMIT)"
fi
git -c core.hooksPath=/dev/null commit -m "$message"
candidate=$(git rev-parse HEAD)
[[ $(git rev-list --parents -n 1 "$candidate") == "$candidate $checkpoint" &&
   $(git rev-parse "$candidate^{tree}") == "$reviewed_tree" ]] ||
    refuse 'candidate differs from the reviewed tree or checkpoint.'
git diff --quiet "$checkpoint" "$candidate" -- "${other_paths[@]}" ||
    refuse 'candidate contains a project-owned change.'

cd "$consumer"
check_checkpoint
git diff --no-renames --name-only --diff-filter=A -z "$checkpoint" "$candidate" > "$scratch/added"
while IFS= read -r -d '' path; do
    [[ ! -e $path && ! -L $path ]] || refuse "new path collides with existing data: $path"
    parent=${path%/*}
    while [[ $parent != "$path" ]]; do
        [[ ! -L $parent && ( ! -e $parent || -d $parent ) ]] ||
            refuse "new path has an occupied non-directory parent: $parent"
        path=$parent
        parent=${path%/*}
    done
done < "$scratch/added"
git -c core.hooksPath=/dev/null merge --ff-only --no-overwrite-ignore --no-autostash "$candidate"
[[ $(git rev-parse HEAD) == "$candidate" && -z $(git status --porcelain=v1 --untracked-files=no) ]] ||
    refuse 'promotion needs inspection. Record HEAD, status and index before recovery.'
```

After a successful promotion, remove the disposable worktree with
`git worktree remove --force "$stage"` and remove its scratch files.
On refusal, retain staging for inspection or discard only that disposable
worktree. If promotion is interrupted, record the actual live commit, branch,
index and status before any recovery decision. Recovery requires separate
review of the affected paths.

## Rollback

Discard a rejected candidate using the staging disposal procedure above. For
an update already promoted, build a new rollback commit in a disposable Git
worktree. A direct live revert can overwrite ignored data when restoring a
previously removed managed path.

### Stage the rollback

Use the [checkpoint capture](#capture-the-consumer-checkpoint) block with
`OPERATION=rollback`. Set `ROLLBACK_COMMIT` to the full consumer update
commit to revert. Set `TARGET_REVISION` to the full earlier **Python template
source** commit recorded before that update. Review both source revisions and
the original consumer delta. A commit containing project-owned changes or
later changes to the managed overlay requires a separate owner-reviewed
rollback plan.

```bash
# rollback-step: stage
check_target_revision
git -C "$SOURCE_CHECKOUT" merge-base --is-ancestor "$TARGET_REVISION" "$ADOPTED_REVISION" ||
    refuse 'the restored source must be an ancestor of the installed source revision.'
[[ $(git rev-parse --verify --end-of-options "${ROLLBACK_COMMIT:?}^{commit}") == "$ROLLBACK_COMMIT" ]] ||
    refuse 'select the full consumer update commit ID.'
restore_parent=$(git rev-parse "$ROLLBACK_COMMIT^") ||
    refuse 'the consumer update must have a parent.'
[[ $(git rev-list --parents -n 1 "$ROLLBACK_COMMIT") == "$ROLLBACK_COMMIT $restore_parent" ]] &&
    git merge-base --is-ancestor "$ROLLBACK_COMMIT" "$checkpoint" ||
    refuse 'the update must be a single-parent commit in the current history.'
git diff --quiet "$restore_parent" "$ROLLBACK_COMMIT" -- "${other_paths[@]}" ||
    refuse 'the selected update contains project-owned changes.'
git diff --quiet "$ROLLBACK_COMMIT" "$checkpoint" -- "$kit" "$answers" ||
    refuse 'managed paths changed after the selected update. Review the rollback separately.'
stage_worktree
git -c core.hooksPath=/dev/null -c rerere.enabled=false revert --no-commit "$ROLLBACK_COMMIT" ||
    refuse 'rollback conflicts in staging. Stop for owner review.'
```

Continue with [candidate review and native verification](#review-the-exact-candidate)
and [promotion of the approved tree](#commit-and-promote-after-approval).
Newly restored paths receive the same collision checks as paths added by an
update. If the branch, checkpoint, index or occupancy changes, inspect the
refusal before retrying. Keep the staging worktree available for review.

## Migrate existing project routing

A managed update preserves the root instructions. Before the decomposition,
initialized roots put kit workflows below local policy and pointed to the
`.ai-python/kit/references/` directory. The old adoption block pointed to
the same directory and listed a few guardrails. Those references and workflow
paths stay available. Opening the updated guardrails or a workflow can lead to
the shared requirements, but the old roots do not require that route for every
applicable task with zero skills activated. Treat the managed update as
installed and the routing migration as pending until the owner reviews it.

1. Compare the project root and any linked project-owned policy with the
   [current initialization route](../../template/AGENTS.md.jinja) or the
   [adoption block](../../template/.ai-python/kit/bootstrap/adopt/AGENTS-snippet.md)
   installed under `.ai-python/kit/bootstrap/adopt/` in adopted projects.
   In the existing routing section, require `.ai-python/kit/engineering/requirements.md`,
   `.ai-python/kit/references/engineering-policy.md` and
   `.ai-python/kit/references/guardrails.md` on applicable tasks. Route check
   results to `.ai-python/kit/references/evidence.md`. These targets are present
   in both installations. Keep project-specific rules, settings, scope and
   unrelated sections. Fold superseded stock wording into the new route and
   resolve ambiguous instructions with the owner.
2. Follow the links from the project root with no skills activated. The
   approved local engineering requirements and applicable Python guidance must
   be reachable. For a combined installation, select one shared requirements
   route and one discovery location per skill name using the
   [composition rules](../architecture/m2.5-migration-plan.md#composition-preflight). Keep the canonical Python gate and
   its existing native settings.
3. Review and commit the project-owned diff separately from the managed
   update. Record the owner's decision and both commit IDs. Report a fully
   migrated consumer only once the route, effective policy and applicable
   verification have been reviewed.

If a separately committed routing or policy migration depends on the newer
overlay, review a coordinated rollback on a maintenance branch. Restore or
adapt those consumer-owned files in a separate reviewed commit, preserve any
subsequent custom instructions, and review and verify the resulting pair
before making it active. In particular, restore the former route if the
target predates the shared snapshot or policy map. The staged managed
rollback only restores the update's overlay and answers. It leaves the
project-owned migration to the consumer owner.

## Migrate architecture fitness metrics and the Grimp pin

The updated overlay adds the advisory `architecture-metrics` stage and requires
Grimp 3.21 in the reserved `ai-python-kit` verification group. Grimp is already
the import-graph library used by Import Linter, but it is now a directly pinned
verification tool so the adapter imports an explicit dependency.

1. In a separately reviewed project-owned change, add `grimp==3.21` to the
   reserved group, refresh `uv.lock`, and review the resulting diff. A staging
   check refuses configuration until this pin exists.
2. Existing `[architecture]` policy remains valid: without
   `[architecture.metrics]`, reporting defaults to `module` granularity and
   stays advisory. Add the optional table to choose `package` granularity,
   configure a project-owned `baseline` JSON path, or enable `ratchet = true`
   with that baseline. Review the graph scope and limitations in the
   [policy reference](../reference/policies.md#architecture-fitness-metrics).
3. Optionally generate a baseline from reviewed `.ai-python/evidence/architecture.json`,
   store it at the project-owned path, and review its scope, tool identity and
   metrics. A baseline is comparison evidence, not approval; ratchet exceptions
   use exact `[[exceptions]]` records with human approval and `baseline` caps.
4. For a rolled-back kit overlay on a project that already added the pin,
   remove `grimp==3.21` and refresh the lock in a coordinated owner-reviewed
   commit; older overlays reject the unexpected tool pin.

## Migrate component metrics and the Complexipy pin

Existing consumers keep their project-owned `.ai-python/policy.toml`, native
Ruff configuration and `pyproject.toml` during a managed kit update. The
updated overlay adds the `metrics` stage and requires Complexipy 9.0.0 in the
reserved `ai-python-kit` verification group; the Grimp pin for
`architecture-metrics` is covered in
[migrate architecture fitness metrics](#migrate-architecture-fitness-metrics-and-the-grimp-pin).

1. In a separately reviewed project-owned change, add `complexipy==9.0.0` to
   the reserved group, refresh `uv.lock`, and review the resulting diff. A
   staging check refuses configuration until this pin exists.
2. Keep existing `function_lines` and `module_lines` values: they remain review
   triggers. Omitted new keys use the approved defaults (`function_hard_lines = 100`,
   `module_hard_lines = 600`, and the complexity/nesting triggers documented in
   [policies](../reference/policies.md#component-metrics-and-maintainability)). If an old
   line trigger is higher than its default hard value, the trigger remains the
   effective compatibility cap until the owner records explicit hard limits.
3. Run the canonical check and disposition every `REVIEW metrics:` finding in
   review evidence. For legacy hard-limit debt, prefer a cohesive refactor.
   When a temporary baseline is justified, have the maintainer approve an
   exact `[[exceptions]]` record with `baseline` and expiry; do not raise
   thresholds, add a package-wide exclusion, or self-approve the record.
4. For a rolled-back kit overlay on a project that already added the pin,
   remove `complexipy==9.0.0` and refresh the lock in a coordinated
   owner-reviewed commit; older overlays reject the unexpected tool pin.
5. Re-run the canonical check in staging and review the exact approved tree
   before promotion. Generated projects receive the complete seeded `[review]`
   block automatically.

## Migrate existing Python version selectors

Earlier renders used a minor-only `.python-version` such as `3.12` for both compatibility and verification. The kit now separates the application compatibility floor in `pyproject.toml` `[project].requires-python` from the exact verification patch in `.python-version`. Minor-only selectors fail configuration with an exact-patch migration diagnostic; updates preserve `.python-version` as project-owned data, so the migration is an explicit owner change.

1. Choose and review an exact supported CPython patch (3.11–3.15), for example the current default `3.15.3` or the latest reviewed patch for the project's series. Verify it against the [Python release files](https://www.python.org/downloads/) and install it with `uv python install X.Y.Z`.
2. Replace `.python-version` with that exact patch. Keep `requires-python` as the declared application compatibility floor unless compatibility intentionally changes.
3. Confirm `.ai-python/config/ruff.toml` `target-version` and `.ai-python/config/mypy.ini` `python_version` match the lower bound of `requires-python`, not the verification patch. For example, `requires-python = ">=3.11"` uses `target-version = "py311"` and `python_version = 3.11` while `.python-version` may be `3.15.3`.
4. Refresh `uv.lock` only if compatibility declarations or dependencies changed, review the resulting diff, and run `provision` and the canonical `check`. Local verification and consumer CI both install or resolve the exact selector and reject patch drift.

## Migrate Ruff D1 suppressions

The canonical lint stage excludes Ruff `D1` presence rules because the adapter AST check enforces mandatory docstrings for the policy scope; pydoclint still checks structured signatures. An existing valid suppression for a disabled presence rule, such as `# noqa: D100`, becomes redundant and, when RUF100 is enabled by the project-owned Ruff configuration as in the M3B pilot, fails with `RUF100 [*] Unused noqa directive (non-enabled: D100)`. The later gate protects the live checkout because the staged update stops at lint.

1. Review each `D1`/`D417` `# noqa` directive in the consumer diff. When the adapter presence gate and pydoclint already cover the declaration, remove the redundant directive in an owner-reviewed project change.
2. If removal cannot be completed immediately, approve a narrowly scoped native exception or scoped ignore with exact rule, target, owner and expiry under [exceptions](#exceptions). Do not re-enable `D1`, disable `RUF100`, or weaken the docstring presence check.
3. Re-run the canonical check in staging and review the exact owner-approved tree before promotion.

## Exceptions

An exception is valid only with a stable unique `id`, exact `rule`, narrow `target`, `reason`, accountable `owner`, human `approved_by`, ISO `approved_on` and `expires_on` dates, and `approval_ref`. Expired records fail the applicable gate.

```toml
[[exceptions]]
id = "legacy-import-001"
rule = "importlinter"
target = "example.legacy -> example.adapters"
reason = "Legacy boundary tracked by ADR-004; remove after the adapter split."
owner = "platform-team"
approved_by = "maintainer-name"
approved_on = "2026-11-24"
expires_on = "2027-03-31"
approval_ref = "https://example.invalid/decisions/1234"
```

Structural validation checks shape, matching, duplicates, and dates. It cannot authenticate the approver or prove that the approval covers the final content.

## Safety rules

- Stage outside the target and promote a complete directory on the same filesystem.
- Do not overwrite a nonempty destination.
- Do not use arbitrary Copier tasks or automatic migrations.
- Do not merge managed and project-owned files blindly.
- Do not treat a clean Copier exit as proof that conflicts were resolved.
- Do not claim adoption or update completion without the unified check on the recorded revision.
