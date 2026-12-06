# Proof validation sandbox

Use this when the review calls for isolation from untrusted proof code, including independent verification of unreviewed generated proofs. Routine tactic edits follow the lighter checks in the main skill. This is a runbook, not an implemented or tested container harness.

The requirement: executing the proposed proof must not let it change the trusted statement, checker, checking policy, or final result. A fresh container helps, but running a build and checker with the same write access inside it does not establish that separation.

## Default route

Use the project's maintained Comparator workflow, matched to its exact Lean version, with its supported sandbox and external checker enabled. Consult the current upstream instructions before choosing commands. Newer toolchains expose `lake comparator`; older projects may need pinned standalone tools. Keep existing proof/toolchain pins intact unless a separate port is requested.

Docker is optional packaging around that workflow. Prefer a known working Linux runner profile over inventing nested-container permissions. If the documented sandbox cannot start, report that this check is incomplete; do not disable isolation and report the same assurance.

## Specify the inputs once

Extend the project's existing verification configuration with these fields; avoid a second manifest when one already exists:

| Input | What to pin or identify |
| --- | --- |
| Proof | Source revision or digest, exact declarations and final wrappers |
| Trusted challenge | Separately reviewed statement, definitions/imports, and their revisions |
| Tools | Lean, dependencies, Comparator/exporter, external checker, workflow revision; image digest if used |
| Policy | Allowed axioms, comparison targets, permitted definition holes, resource limits |
| Execution | Actual command, sandbox/runner profile, trusted cache provenance, output location |

Treat submitted Lean, Lake configuration, scripts, plugins, and compiled artifacts as untrusted. The trusted challenge cannot acquire its meaning from unchecked solution-controlled imports. An image digest identifies bytes; it does not establish that their producer or contents are trustworthy.

## Repeatable run

1. **Prepare trusted tools and inputs.** Use the recorded revisions and a fresh disposable workspace. Prepare dependencies from accepted upstream sources without executing submitted project configuration outside isolation. Never install submitted tools into the trusted image or reuse a candidate-modified cache as trusted state.
2. **Check the isolation on this runner.** Run the maintained workflow's boundary probes and verification controls. Cover forbidden writes to trusted inputs/tools, allowed build writes, and the selected network/process restrictions. A known-valid proof must pass; an invalid proof or forbidden axiom must receive the intended rejection. A crash is not that rejection.
3. **Build and export under isolation.** Include every operation that can load candidate code or Lake configuration, including project cache commands. Keep writes confined to disposable candidate state. Use the supported exporter and transfer protocol.
4. **Check protected exports.** The trusted checking phase validates the export format, compares the exact targets with the trusted challenge, enforces the axiom policy, and runs the selected kernels. It must not execute the candidate's build scripts or load its native plugins. The maintained workflow may perform all these phases in one invocation.
5. **Record the result outside candidate control.** Require all selected checks and required log retention to finish. Record actual commands, exit statuses, input/output hashes, controls, tools, and execution provenance using the existing receipt format. Distinguish acceptance, proof/policy rejection, and infrastructure failure.

## If using Docker

Use a trusted image pinned by digest with a fresh container for each run. Maintain the image separately from proof submissions. Keep credentials, the Docker socket, and broad host mounts out of candidate execution. Use narrow mounts, protected tools/inputs, bounded scratch space, resource limits, and the least privileges supported by the chosen sandbox. Disable candidate network access after trusted dependency preparation when the workflow supports offline execution.

For a two-container design, the builder gets candidate source and disposable build state. The verifier gets its own trusted tools/challenge/configuration and only the expected serialized proof exports from the builder. Stop the builder and all descendants before freezing transferred output. Transfer regular files through a trusted bounded collection step; reject path escapes and symlinks. Do not transfer a writable `.lake`, executable, image, or candidate-generated success report as trusted checker state. Mount the frozen exports read-only for verification. Exports remain untrusted data until the checker accepts them.

These are design requirements, not a generic `docker run` command that guarantees safety. Docker isolation also depends on the host kernel and runtime configuration. Use the maintained verifier's supported profile and probes; do not add `--privileged` merely to make a nested sandbox launch.

## Keep repeat runs fast

Reuse the pinned tool image and accepted upstream dependency caches. Give each candidate disposable writable state, and never promote it into a trusted shared cache. Reuse completed verification only under the [existing evidence-reuse rules](artifact-validation.md#reuse-evidence-according-to-what-changed); a cached result is not a fresh run.

Preserve original proof bytes, protected hashes, and historical receipts. New verification adds evidence under a new run identity. It does not establish that the trusted statement expresses the intended mathematics; that remains part of specification review.

## Sources and version checks

Guidance reviewed 2026-10-09. Recheck compatibility and known limitations when changing the toolchain, verifier, image, or sandbox profile. Prefer current upstream commands to copying a historical command into this skill.

- [Lean: validating proofs](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) explains assurance levels and the Comparator workflow.
- [Palomar submission security model](https://github.com/PalomarRegistry/PalomarSubmission/blob/main/SECURITY.md) provides an operational example of protected checking and isolated candidate execution.
- [Comparator](https://github.com/leanprover/comparator) documents supported invocation and trust assumptions; consult the revision actually used.
- [Docker security](https://docs.docker.com/engine/security/) and [container runtime options](https://docs.docker.com/engine/containers/run/) explain runtime boundaries and configuration.
