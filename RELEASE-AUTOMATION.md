# CI and release automation

The readiness requirements in [RELEASE.md](RELEASE.md) remain mandatory. The workflow does not certify provider and client validation, dependency review, reproducible builds, or a monitored security contact. No release is currently ready.

## Repository settings

Require all Python/OS matrix checks and the distribution check in branch protection. Restrict changes to the default branch, workflow files, release notes, and release tags to trusted maintainers (use rulesets and CODEOWNERS as appropriate). Create a GitHub environment named `release`, configure required reviewers and prevent self-approval where a separate reviewer is available, and restrict deployment to the default branch. The project currently has one maintainer, so requiring a second reviewer would make release approval impossible; this limitation must be revisited when another maintainer is available. Confirm these protections are active before using the workflow: referencing an environment alone does not require approval. Environment protection availability depends on the repository and plan. The workflow uses the built-in `GITHUB_TOKEN`; no publishing or mailbox secrets are needed. Never add provider credentials to CI. Live checks are manual, opt-in, and use a dedicated account as described in RELEASE.md.

## Prepare and publish

`project.version` in `pyproject.toml` is the authoritative version. Use stable semantic versions: increment MAJOR for incompatible changes, MINOR for backward-compatible features and PATCH for backward-compatible fixes; while 0.x, disclose any incompatibilities explicitly. Commit the version and `release-notes/vMAJOR.MINOR.PATCH.md` with an exact `# vMAJOR.MINOR.PATCH` heading. Include changes, compatibility, manual validation evidence and limitations in the notes. Merge the reviewed commit to the protected default branch.

Complete every readiness gate in RELEASE.md first, including independent reproducibility checks and review of build dependencies. Create and push a protected annotated tag pointing to the reviewed commit, for example `git tag -a v0.1.0 <commit> -m 'v0.1.0'` followed by `git push origin v0.1.0`. Never reuse or move a release tag. From Actions, run **Approved release** on the default branch and supply the tag. The workflow rejects a tag outside default-branch history, runs the offline matrix and package checks at the resolved commit, builds distributions and checks their version, metadata and notes. A reviewer must inspect the run, commit, artifacts, checksums, notes and readiness evidence before approving the `release` environment. Approval creates a GitHub Release, not a package-index or marketplace publication. A pre-existing release for the tag is rejected.

After publication, download the assets and run `sha256sum -c SHA256SUMS` from the directory containing both distributions and the checksum file. Compare the checksums with the reviewed build and independent reproducibility evidence. The workflow verifies the tag again immediately before publication; tag protection is still required to prevent a concurrent tag change.

## Local checks and recovery

Install the project in a virtual environment, then run `python -m unittest discover -s tests`. For a package smoke test, install `build` and `twine` in a separate environment, run `python -m build` and `python -m twine check dist/*`, and install each distribution in its own clean environment. From outside the checkout, run `ukrnet-mail --help` and `ukrnet-mail-setup --help`. Ordinary tests must not set `UKRNET_LIVE_TEST=1`.

If validation or approval fails, inspect the run and fix the underlying issue in a new reviewed commit. Create a new version and tag if the original tag has been pushed; do not move it. If publishing fails, first inspect GitHub Releases and assets: a release may have been created despite an interrupted run. Do not rerun against an existing release. Investigate any partial or inconsistent publication with a maintainer, retain evidence, and issue a corrected new version after the readiness gates are satisfied.

## Non-production exercise

Before production use, configure the same protections in a private test repository. Use a disposable stable version and matching notes, dispatch from its default branch, verify the full matrix and artifacts, reject one environment approval and confirm no release exists, then run again and approve. Verify checksums, duplicate-release rejection, mismatched tag/notes rejection, and the recovery procedure. Record the run URLs and reviewer in the release evidence. This exercise requires repository administration and GitHub Actions access; a local smoke check alone cannot validate environment protections or GitHub publication.

On 2026-11-28 a private test repository was created, but GitHub returned HTTP 422 when configuring required reviewers because its billing plan did not support that protection on private repositories. The rejection and approval exercise remains incomplete. The public production repository's `release` environment has a required reviewer and a `main` branch policy; its sole-maintainer configuration permits self-review. Do not infer that the workflow's approval and recovery paths have been tested from the environment configuration alone.
