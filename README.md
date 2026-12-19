# GitHub Technology Intelligence V1.0

Public-only technology discovery dashboard. [Website](https://suksanfongfon.github.io/github-technology-intelligence/)

## Operation
- GitHub Actions runs every hour at minute 17 UTC (also manual dispatch and source pushes).
- Python standard library queries GitHub repository search and release APIs. Initial lookback 7 days; subsequent searches overlap by 48 hours, with a 30-day maximum. A persistent JSON event store deduplicates immutable repository and release IDs. It keeps new repository creation and published release events, not routine commits.
- The search is keyword-based and capped at 50 results per query and 180 release-candidate repositories per run, 20 releases per candidate. It is not a comprehensive GitHub index; partial coverage is visible in the update log.
- Relevance score: 35 base + logarithmic star score (max 30) + 10 for identified license + 10 for release + 5 per matching category (max 15). Not a code audit or benchmark.
- RSS exposes the most recent 100 events. The dashboard fetches JSON on open and every five minutes.
- GitHub Pages must use **Settings > Pages > Source > GitHub Actions**. When enabled, trigger Actions > Refresh and publish intelligence > Run workflow.
- No personal API key, Gemini API, proprietary data, tracking script, or private repository is used. Only the ephemeral job token is available to the collector, with repository-scoped contents-write permission for the DB commit; deployment has Pages-only write and OIDC. Metadata and release text are untrusted and rendered as plain text.
- Public repositories on GitHub Free may use standard hosted runners and Pages subject to GitHub limits and terms. Scheduled runs can be delayed or disabled after inactivity. Scores and use cases are heuristic; inspect source, licenses and security independently.

## Local check
`python3 -m unittest discover -s scripts -p 'test_*.py'`
`python3 -m http.server --directory site 8000`
