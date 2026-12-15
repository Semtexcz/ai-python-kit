# Adoption proposal for project instructions

Merge the block below into the project root instructions after review.

## Python engineering workflow

Follow the project instructions, [Python policy](.ai-python/policy.toml), and
native configuration. Apply the local [engineering requirements](.ai-python/kit/engineering/requirements.md),
[Python policy map](.ai-python/kit/references/engineering-policy.md), and
[guardrails](.ai-python/kit/references/guardrails.md) on every applicable task.
Stay within authorized scope, preserve gates and tests, and refer exceptions to
the named human approver. Raise conflicts in authority or applicability.

Run the unified check before reporting completion:

    just --justfile .ai-python/kit/justfile --working-directory . check

Record [verification evidence](.ai-python/kit/references/evidence.md), including
dispositions for applicable component-metric review triggers and advisory
architecture graph metrics/baseline deltas. After authorized publication,
follow the [non-blocking CI handoff](.ai-python/kit/references/evidence.md#non-blocking-ci-handoff):
record the candidate SHA, one bounded CI run reference if available and
truthful pending status; do not wait or poll for remote CI. Independent
verification checks the actual run against the exact SHA and required matrix.
Do not raise thresholds, disable checks or approve your own exceptions; route
waivers and architectural decisions to the named human approver.
See [skill discovery and manual opening](.ai-python/kit/README.md#skill-discovery)
for focused workflows. Mandatory guidance applies with no skill activated.
