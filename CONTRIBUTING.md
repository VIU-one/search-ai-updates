# Contributing

Additions and corrections are welcome at any time. You can contribute in two ways:

- **No Git knowledge needed:** open an [issue](../../issues/new/choose) ("Report an update" or "Correction"). We will turn it into an entry.
- **Pull request:** add an entry file yourself. New entries that pass all checks are **merged automatically within minutes**. You don't have to wait for us.

## Adding an entry (pull request)

1. Read [docs/EDITORIAL.md](docs/EDITORIAL.md): classification, impact scale and source rules. The source rules are important.
2. Copy an existing entry of the same kind and engine as a template, for example from `data/entries/2025/`. Set `engines` (see the editorial guidelines, §2).
3. Save it as `data/entries/YYYY/MM/<start-date>-<short-slug>.json` (for a change that has not started yet: the announcement date, with `start: null` and the field `announced`). The `id` must equal the file name.
4. Set `"review": {"status": "community", "by": "<your GitHub handle>"}` and the dates in `meta`.
5. Run `python3 scripts/build.py --check`. You only need Python 3.9+, no dependencies.
6. Open the PR and fill in the checklist.

Don't commit `dist/`. It is rebuilt automatically.

## When is a PR merged automatically?

A bot checks every PR. It never executes code from the PR, only reads the changed files as data. It merges the PR automatically if **all** of these are true:

| Rule | Why |
|---|---|
| The PR only **adds new** files under `data/entries/YYYY/MM/` | Existing data can't be vandalised. Corrections are reviewed by a maintainer. |
| At most 10 entries per PR | Bulk imports need a look. |
| Schema and taxonomy validation pass | Data quality |
| `review.status` is `"community"` | Community entries are labelled "not yet verified" on the website and in the product until a maintainer checks them. |
| All links point to [allowlisted domains](schema/source-domains.json) | Protection against link spam. This is an SEO dataset. Other domains are fine, but then the PR waits for a maintainer. |
| No duplicate of an existing entry | |
| The GitHub account is at least 90 days old, is not blocked, and has had at most 3 auto-merged PRs in the last 24 h | Protection against abuse |

If a rule is not met, the PR gets the label `needs-review` and a comment explaining why. A maintainer will look at it. Invalid PRs get the label `invalid` and a list of errors.

**If something goes wrong:** every auto-merge is a single squash commit with the label `auto-merged` and can be reverted with one click. Users who abuse the process are added to `.github/blocked-users.txt`.

## Contributor license

By opening a pull request or issue, you confirm that:

1. the contribution is your own work, and texts are written in your own words (except short, attributed quotes);
2. you have the right to contribute it, and it contains no confidential data;
3. your contribution is published under the project's licenses: [CC BY 4.0](LICENSE-DATA.md) for data, [MIT](LICENSE) for code;
4. **in addition, you allow searchVIU to use your contribution without attribution and under other licenses.** This way, searchVIU (as the maintainer) can use the whole dataset uniformly in its own website and products.

Contributors are credited in the entry (`meta.contributors`) and in the Git history.
