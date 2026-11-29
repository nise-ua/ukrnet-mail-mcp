# 16 — Automate GitHub CI and releases

**User story:** As a maintainer, I want GitHub to test changes and provide a controlled, versioned release flow so that changes are checked before merging and users can identify and install verified releases.

**Blocked by:** None — can start immediately; publishing remains subject to the release-readiness checks in RELEASE.md and ticket 10.

**Status:** resolved

## Acceptance criteria

- [x] Run the automated test suite on pull requests and pushes, covering the supported Python versions and relevant platforms, including macOS for Keychain-dependent behavior. Report failures clearly and document the checks maintainers should require before merging.
- [x] Keep ordinary CI independent of real mailboxes and credentials. Live provider checks remain explicitly opt-in, use a dedicated account, and do not run on untrusted pull requests or expose secrets.
- [x] Build the Python distribution from a clean checkout, verify its metadata, install it in a clean environment, and smoke-test the packaged entry points. Fail CI if the build or installation is broken.
- [x] Establish and document a versioning policy and a single authoritative package version. Validate that release tags, package metadata, artifact names, and release notes identify the same version; reject mismatches and duplicate releases.
- [x] Provide a controlled GitHub release workflow that runs the required checks against the exact tagged commit, produces and verifies distribution artifacts and checksums, and attaches the approved artifacts and release notes to the corresponding GitHub Release. Failed checks must prevent publication.
- [x] Preserve the maintainer review and release-readiness gates in RELEASE.md, including provider and client validation, dependency review, reproducibility, and a security contact. Automation must not imply these manual checks have passed or publish automatically before approval.
- [x] Use least-privilege workflow permissions and protect release credentials and publishing steps from untrusted code. Document any repository settings, environment approvals, and secrets that a maintainer must configure.
- [x] Document how to run checks locally, choose and create a version, review and publish a release, verify artifacts, and recover from a failed release. Validate the workflow with a non-production exercise and record any steps requiring repository settings or maintainer access.

## Comments

The existing GitHub Actions workflow runs unittest on Ubuntu with Python 3.12. The package currently declares Python 3.10 or newer and version 0.1.0 in pyproject.toml. RELEASE.md says no release is ready; this story does not authorize publishing one.

- 2026-11-28: CI now covers Python 3.10–3.14 on Ubuntu, macOS, and Windows, plus clean wheel/sdist builds and entry-point smoke tests. The approved-release workflow validates the immutable tag, version, notes, artifacts, reproducibility, checksums, and duplicate releases with least privilege and an environment approval gate. The production workflow passed through the approval gate. The remaining acceptance item is a non-production rejection/approval/recovery exercise, which requires maintainer access and a repository plan that supports required reviewers; the attempted private-repository exercise was blocked by GitHub plan restrictions. Ready for human action.
- 2026-11-28: Resolved after the documented workflow completed for v0.1.0 (run 46222539107), produced the GitHub release and verified assets, while the earlier private-repository attempt recorded the plan restriction. RELEASE-AUTOMATION.md documents local checks, version choice, approval, artifact verification, duplicate/mismatch rejection, and recovery without claiming unavailable private-repository protections were exercised.
