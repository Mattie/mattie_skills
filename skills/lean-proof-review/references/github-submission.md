# GitHub submission and distribution

Use this reference only when GitHub PRs, Actions, or releases are the submission or distribution route. Apply the general [artifact, privacy, and receipt guidance](artifact-validation.md); reuse repository tooling and existing evidence formats rather than prescribing a new verification framework.

Before preparing a submission or review response, read the destination's current contribution rules, including policies adopted by reference. Consider their requirements for AI disclosure, contributor understanding, and discussion wording. Recommend the steps needed for compliance. Do not infer policy compliance solely from disclosure.

For FormalConjectures, audit the exact variant's category through its substantive mathematical prerequisites; a short corollary need not be textbook-level. When adding generic definitions or reusable lemmas, check shared-module placement and complete proofs under the current directory rules. For numerical bounds, apply the [quantitative specification checks](specification.md#quantitative-bounds-and-improvement-questions). These checks do not require restructuring an unchanged entry for a pure proof-link update.

## Pull request CI

Run relevant integrity and preservation checks, publication/privacy checks, and verification-tool regression tests on PRs. Verify workflow triggers, path filters, and build matrices against the project's package and advertised-target inventory. Cover every package and target in scope rather than copying a hard-coded example count.

Validate receipts selected to support current claims. Use relevant input changes and applicable receipts to select affected proof work. Historical receipts for previous identities may remain as history without satisfying the current check. Distinguish a fresh proof run, validated reuse, a skipped build, and a pending run. If expensive builds require manual dispatch, surface that pending state before claiming completion; a routine CI pass does not establish that separately dispatched work ran.

Ensure the checkout contains the pinned history needed for provenance checks. Configure necessary read-only authentication for upstream queries without exposing credentials or broadening permissions unnecessarily. A network or authentication failure leaves the provenance check incomplete; it does not establish a false theorem.

## Proof runs and retained evidence

Propagate command failures through logging pipelines. Retain useful logs on success and failure, configure hidden output directories deliberately when collecting artifacts, and fail required evidence collection when files are missing. Successful compilation with incomplete evidence retention is not a completed auditable verification step.

Report publication checks, proof compilation, axiom checks, independent replay, specification comparison, and log retention separately. A green job for one claim cannot establish the others. Bind execution receipts to checked inputs and the producing run. For validated reuse, reference the original execution receipt and provenance instead of claiming a fresh run. An untrusted, hand-authored pass marker is not evidence of independent execution.

Budget time, memory, disk, and concurrency for the actual proof jobs, and disclose cache provenance. Select work by the affected inputs and validation routes; a documentation-only PR need not cause a full proof rebuild. Preserve durable release evidence when Actions artifact expiry would otherwise break the promised reproduction path.

## Review status and acceptance

Keep an individual approval, its reviewed revision and scope, repository-required approvals, workflow authorization, CI results and actual acceptance separate. Read review submissions and later discussion rather than relying only on a search filter or an old approval. Check whether later replies or maintainer review resolved an earlier concern; an unchanged review badge alone does not establish that author work remains.

Check the current diff before treating a resolved thread or an author's completion report as implementation evidence. A later review can accept the mathematics while repeating an integration request; record the supported proof and the outstanding submission work separately.

Reuse mathematical and checker evidence that still covers the unchanged target. A later request about definitions, instances, source correspondence or venue conventions can require integration work without invalidating a supported proof. If a submission closes, inspect replacement PRs and the destination branch before classifying it as rejected. A merge records repository acceptance; it does not by itself certify independent proof replay or mathematical peer review.

## Release and submission checks

Before authorized publication, verify the prepared distribution's inventory, privacy, licenses and notices, transport identities, and uncompressed proof identities. Label download URLs as planned until they are live. Keep local verification, prepared distribution, and reviewer-accessible evidence distinct.

After authorized publication, retrieve the documented files with the access available to the intended reviewer, verify their identities, and record the retrieval check. Recheck access at submission milestones, including artifact expiry and access-policy changes. This is separate from replaying an unchanged proof; a failed download leaves a retrieval gap without discarding valid historical proof evidence.

Use stable source references and accurate CI links tied to the checked revision or demonstrably unchanged relevant proof inputs. Update stale claims that a run is pending or successful. If evidence is unavailable or required checks remain incomplete, report the exact gap and the supported local result.

Verification and preparation do not authorize posting, publishing, merging, or approving a later GitHub gate. Follow the human's authorization for those actions and report any pending approval without approving it on their behalf.
