# Bounty Sentinel — prototype

A personal read-only agent for filtering software bounties before spending development time. It checks official issue labels, dollar amounts, assignments, comment evidence, and cross-referenced open PRs; then separates candidates from items that require review. An optional local state file enables change-only output. **Candidates are not confirmed funding or earnings.**

## Run
Python 3.10+; no paid services or dependencies needed.

```sh
python3 -m unittest -v
python3 sentinel.py --repo tenstorrent/tt-metal --repo firecrawl/firecrawl
python3 sentinel.py --search-days 2 --min-usd 100 --state seen.json
```

Search checks a bounded batch of up to 50 fresh, open, unassigned issues with an explicit bounty label, then checks only titles with an eligible-looking cash amount. It is not exhaustive and intentionally omits non-USD titles, unlabeled bounties and uncertain token rewards. GitHub API limits apply. A candidate still requires manual checks of sponsor legitimacy, funding, eligibility, AI policy, payout timing and exact acceptance criteria. No issue comments, PRs, account actions, transfers or purchases are performed.

## Optional GitHub connector (not tested)
On a Sprite with the approved GitHub connector, run `python3 sentinel.py --sprite --search-days 2 --min-usd 100`. The prototype reads the connector gateway URL via `sprite-env connectors find github` following [Fly's documented connector example](https://docs.fly.io/sprites/sprites-2/connectors). If a connector isn't connected, the script deliberately fails without switching to direct GitHub. Give the Sprite only the read permissions it needs. No token handling in app code.

## Evidence
Live public GitHub API test, 29 December 2026: 2 labeled bounties found in the initial two repositories; both were excluded from immediate work due to assignments and competing PRs. $2,100 advertised is not money available to us. Twelve unit tests passed (candidate, assignment, proposal, comments, competing PR, unreviewed comments, paid, closed, withdrawn). No earnings or contest submission yet.

### Fly Hack-mas deployment

The code was actually transferred to a Fly.io Sprite on 29 December 2026. All 12 unit tests passed inside the Sprite. The first attempted GitHub connector signup was unavailable in the browser; the working fallback is a **read-only Fly Machines API connector**, scoped to a dedicated test organization and an isolated Sprite name prefix. The agent checks that no other Fly Machines applications are in that dedicated organization before it scans public GitHub data. This does not estimate billing: a separate enforced Sprite spend limit of USD 0.30 was set, and no card was added.

```sh
# from within the dedicated Sprite, using the organization's slug
python3 sentinel.py --cost-guard-org YOUR_ORG --search-days 2 --min-usd 100
```

Actual Sprite run: eight fresh USD-labeled listings screened out for possible mirrored submissions; no qualified candidate or earnings. A static snapshot is included as `index.html`. Render the sample report:
```sh
python3 report.py demo-data.json demo.html
```
The sample contains public GitHub listing titles and links plus the verified connector result, not personal account or credential information.
