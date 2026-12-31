# Roadmap

Milestones and issues from GitHub, as of 2026-12-31. GitHub is the source; every PR updates the status here.

| Milestone | Goal | Status |
|---|---|---|
| M0 Setup | Repo, specs, database and CI are ready for game code. | Done, 4 of 4 issues closed |
| M1 Offline game | A complete offline game in the browser, without AI. Login and saving come in M2. | Done, 10 of 10 issues closed |
| M2 Accounts and data | Login, saved runs, My runs, the leaderboard, medals with a profile, and a store, then review 1. | Done, 7 of 7 issues closed |
| M3 Live AI | AI-written turns and debrief with retry, prefetch, limits and key safety, then review 2. | In progress, 6 of 11 issues closed |
| M4 Finish | Remaining fixes, deployment, docs and demo. | Started: the first part of #30. 0 of 5 issues closed |

**Order of work from here:** #25 + #26 + #63, then #27, then #29, and then the rest of M4.

## M0 Setup

| Issue | Title | Status |
|---|---|---|
| [#3](https://github.com/SZ-io/Incident-Command/issues/3) | Repo scaffold and secret scanning | Done |
| [#4](https://github.com/SZ-io/Incident-Command/issues/4) | OpenSpec specs and project intent | Done |
| [#5](https://github.com/SZ-io/Incident-Command/issues/5) | Database and migrations | Done |
| [#6](https://github.com/SZ-io/Incident-Command/issues/6) | CI and M0 verification | Done |

## M1 Offline game

| Issue | Title | Status |
|---|---|---|
| [#7](https://github.com/SZ-io/Incident-Command/issues/7) | Turn schema and validator | Done |
| [#8](https://github.com/SZ-io/Incident-Command/issues/8) | Scoring | Done |
| [#9](https://github.com/SZ-io/Incident-Command/issues/9) | Story format and loader | Done |
| [#10](https://github.com/SZ-io/Incident-Command/issues/10) | Offline story 1 | Done |
| [#11](https://github.com/SZ-io/Incident-Command/issues/11) | Game API | Done |
| [#12](https://github.com/SZ-io/Incident-Command/issues/12) | War room UI | Done |
| [#13](https://github.com/SZ-io/Incident-Command/issues/13) | Loading and debrief UI | Done |
| [#14](https://github.com/SZ-io/Incident-Command/issues/14) | Complete architecture, how-it-works and ADRs for M1 | Done |
| [#15](https://github.com/SZ-io/Incident-Command/issues/15) | M1 verification | Done |
| [#39](https://github.com/SZ-io/Incident-Command/issues/39) | Roadmap and docs skeleton | Done |

## M2 Accounts and data

| Issue | Title | Status |
|---|---|---|
| [#16](https://github.com/SZ-io/Incident-Command/issues/16) | Register and login | Done |
| [#17](https://github.com/SZ-io/Incident-Command/issues/17) | Save runs and My runs | Done |
| [#18](https://github.com/SZ-io/Incident-Command/issues/18) | Leaderboard | Done |
| [#19](https://github.com/SZ-io/Incident-Command/issues/19) | Login UI | Done |
| [#48](https://github.com/SZ-io/Incident-Command/issues/48) | Achievements and profile | Done |
| [#49](https://github.com/SZ-io/Incident-Command/issues/49) | Store | Done |
| [#20](https://github.com/SZ-io/Incident-Command/issues/20) | Review 1 and M2 verification | Done |

## M3 Live AI

| Issue | Title | Status |
|---|---|---|
| [#21](https://github.com/SZ-io/Incident-Command/issues/21) | OpenRouter client | Done ([ADR 0013](adr/0013-openrouter-client.md)) |
| [#22](https://github.com/SZ-io/Incident-Command/issues/22) | Prompt and technique list | Done. After the first real run, in which only 1 of 14 turns kept the word limits, the limits and the prompt were changed. Three real runs were then finished. The two open gaps of the validator ([details](verification/M2-accounts-and-data.md#open)) are closed: a character limit, and hidden forms of addresses |
| [#23](https://github.com/SZ-io/Incident-Command/issues/23) | Live turns and retry | Done ([ADR 0014](adr/0014-live-turns-in-the-background.md)) |
| [#24](https://github.com/SZ-io/Incident-Command/issues/24) | Prefetch | Done |
| [#25](https://github.com/SZ-io/Incident-Command/issues/25) | AI debrief | Open |
| [#26](https://github.com/SZ-io/Incident-Command/issues/26) | Per-user limit and key safety | Open |
| [#27](https://github.com/SZ-io/Incident-Command/issues/27) | 30-turn quality test | Open |
| [#28](https://github.com/SZ-io/Incident-Command/issues/28) | Offline stories 2 and 3 | Done |
| [#62](https://github.com/SZ-io/Incident-Command/issues/62) | Story map, rare unlock animations and sounds | Done |
| [#63](https://github.com/SZ-io/Incident-Command/issues/63) | AI extras: panel, explain your choice, hint and attack tests | Open |
| [#29](https://github.com/SZ-io/Incident-Command/issues/29) | Review 2 and M3 verification | Open |

## M4 Finish

| Issue | Title | Status |
|---|---|---|
| [#30](https://github.com/SZ-io/Incident-Command/issues/30) | Fix review findings. The first part, the three open findings of review 1, is done: a limit on requests at once, a limit on request bodies, and the database tests on Postgres in CI ([ADR 0012](adr/0012-limits-on-requests.md)). The findings of review 2 are still to come | Open, first part done |
| [#31](https://github.com/SZ-io/Incident-Command/issues/31) | Deploy and auto-deploy | Open |
| [#32](https://github.com/SZ-io/Incident-Command/issues/32) | README and docs | Open |
| [#33](https://github.com/SZ-io/Incident-Command/issues/33) | Demo | Open |
| [#34](https://github.com/SZ-io/Incident-Command/issues/34) | M4 verification | Open |
