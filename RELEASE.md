# Release athm

1. Update the package and Commitizen versions in `pyproject.toml` and `athm/__init__.py`. Run `uv lock`.
2. Add a section titled `## vX.Y.Z (YYYY-MM-DD)` to `CHANGELOG.md`. Include any migration steps.
3. Run `uv run pytest`, `uv run pre-commit run --all-files`, `uv run mkdocs build --strict` and `uv build --no-sources`.
4. Merge the reviewed changes into `main`. Check that the commit you intend to release matches the tested tree.

To test publishing, run the Release workflow manually. Manual runs target TestPyPI only.

## Publish

Fetch the merged commit and push only its release tag.

```bash
git fetch origin main
git switch main
git merge --ff-only origin/main
tag="v$(uv run --locked python -c 'import athm; print(athm.__version__)')"
git tag -a "$tag" -m "Release $tag"
git push origin "$tag"
```

The Release workflow tests the package, checks the tag and publishes to PyPI
with trusted publishing. It then attaches the same distributions to a GitHub
release with the matching changelog section.

Verify the published version in a clean environment. Check the package hashes
and the documentation build. If a job fails, inspect PyPI before retrying.
Rerun only failed jobs. Never move a published tag or reuse a published version.
