# Release process

The user wants every change released under a new version and explicitly prohibits modifying or deleting any previous release or its assets. A release is a public side effect: follow the user's authorization for the current task and do not push, dispatch or publish merely because these instructions exist. An authorized push to `main` triggers the release workflow automatically.

## Prepare

1. Bump the root `VERSION` to a strictly greater stable `X.Y.Z` (no leading zeroes or suffix). Choose patch for fixes, minor for compatible features, major for breaking changes. Include the version bump with the changes to be released; record an appropriate changelog.
2. Commit the exact intended files, review the commit and run the tests. Do not inject or rewrite version strings in the CI checkout. The builder and updater must agree with `VERSION`; a mismatch is a failure, not an invitation to mutate the checkout.
3. Only with the user's authorization, push the intended commit to `main`. Every push to `main` runs the release workflow; it validates that the resulting VERSION is greater than the previous main revision and fails closed otherwise. This enforces one bump per pushed batch, not per individual commit, and cannot stop pushes without a required branch-protection check. Configure branch protection separately if pre-merge enforcement is required.
4. The workflow checks out the event SHA, runs the unittest suite and package contract tests, builds from that commit, records version and source SHA, creates a new tag and draft, checks uploaded SHA-256 digests and publishes. The builder may deterministically derive versioned runtime assets from the committed VERSION; it must not mutate the checkout. Any failing check blocks publication. The retired tag workflow does not publish.

## Recovery and safety

- Never delete, overwrite, move or edit existing tags, releases, drafts or assets; never use `--clobber`. A pre-existing tag or release is an error, not an implicit skip or permission to repair it.
- A failure can leave a newly created tag or draft. Inspect the run and remote state. Do not rerun publication against it or modify it; prepare a new greater version and obtain the user's authorization for any subsequent push/release. A rerun of a run that already published also fails safely.
- For a failed run **before** tag creation, a user-authorized `workflow_dispatch` on `main` can retry the currently committed version even when the earlier VERSION push was missed. It reruns all tests, checks for existing tag/release and never replaces them. Verify the selected `main` SHA and release authorization first; do not rerun an old workflow definition expecting it to contain later fixes.
- GitHub concurrent runs are serialized but GitHub may replace a pending run with a newer pending run; inspect run status after a push. The publisher rejects a source that is no longer the main tip at its pre-publication check, although main can advance immediately afterward. Changes in a multi-commit push share one release/version. A workflow cannot prevent direct pushes, nor provide exactly-once delivery under all failures.
- Uploaded checksum confirms transport integrity, not independent authenticity. The user and maintainers must protect `main`, workflow permissions and release credentials.
