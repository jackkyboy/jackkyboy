# ASHFORD IDENTITY v0.2.0

Python 3.10+; standard library only. No server or database.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/generate_profile.py
# Optional: use an existing GitHub CLI authentication and request line stats.
GITHUB_TOKEN="$(gh auth token)" python3 scripts/generate_profile.py --lines
# Offline re-render using the existing local cache.
python3 scripts/generate_profile.py --offline
```

GitHub Actions uses the repository-scoped built-in `GITHUB_TOKEN` and updates daily. No PAT secret needs to be created for Actions. Local GraphQL activity requires an authenticated token; if unavailable the activity fields show `n/a`. Never commit an access token. Use the narrowest token available. A public profile README requires a public `jackkyboy/jackkyboy` repository.

## Metric definitions

- Repositories and stars: public repositories owned by `jackkyboy`, including public forks. Followers: public profile count. Stars earned is the sum of repository stargazers, not the number of repositories the user starred.
- Commits / 1y: GitHub GraphQL commit contributions within its default one-year time range, grouped by repository and filtered to public visibility. Activity / 1y sums public commit, issue, pull request and pull request review contributions; it is not the entire contribution-calendar total. Repository creation and other activity types are excluded. Truncated group counts are not presented as complete.
- Lines added / deleted: lifetime default-branch contributor statistics for available, non-empty, owned, public non-fork repositories. These are line changes, not current source-code size; they can include documentation, generated files and repeated edits. GitHub excludes merges/empty commits from contributor stats. Coverage indicates available repositories over eligible repositories. Missing/cold-cache responses, errors, absent author entries or suspicious all-zero results with nonzero commit counts are excluded. A partial total is not an all-repository total.
- Only aggregate public counts are stored. Private repository contributions are filtered before aggregation. Do not add private statistics to the public README.
- `n/a` indicates unavailable data, not zero. The GitHub Actions API may reject some requests or require cached statistics to be computed on a later run. The base REST collection fails before replacing outputs if unavailable. The optional metrics may show `n/a` on individual runs.

The portrait is a traced vector representation of the supplied second reference image; light mode keeps the positive artwork on a dark inset. Verify rights to use this image before publishing. The source image is not included in the package.
