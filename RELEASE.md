# Release Workflow for iPad Dashboard

## Important Rules for Nita (AI Assistant)

When working on this project, **ALWAYS** follow these steps after making changes:

### 1. Update VERSION File
- Increment version in `VERSION` file based on changes:
  - **Patch** (2.2.1 → 2.2.2): Bug fixes, small improvements
  - **Minor** (2.2.1 → 2.3.0): New features, non-breaking changes
  - **Major** (2.2.1 → 3.0.0): Breaking changes, major redesign

### 2. Run Version Injection
```bash
python3 scripts/inject_version.py
```
This updates all files with {{VERSION}} placeholder.

### 3. Commit and Push
```bash
git add VERSION config.json CHANGELOG.md README.md src/manifest.json
git commit -m "chore: bump version to X.Y.Z"
git push origin main
```

### 4. Create Release
The GitHub Action will automatically:
- Detect new version from VERSION file
- Build release package with manifest
- Create GitHub release with assets
- Publish to latest

**OR manually:**
```bash
git tag -a vX.Y.Z -m "Release X.Y.Z: <summary>"
git push origin vX.Y.Z
```

## Checklist Before Release

- [ ] All tests passing
- [ ] VERSION file updated
- [ ] inject_version.py executed
- [ ] CHANGELOG.md updated with changes
- [ ] All changes committed and pushed
- [ ] Release created (auto or manual)

## Current Version

Check current version:
```bash
cat VERSION
```

Last release:
```bash
gh release list --limit 1
```

## Notes

- Never skip version bump
- Never push without updating VERSION
- Always create release after version change
- The updater relies on GitHub releases, not commits
