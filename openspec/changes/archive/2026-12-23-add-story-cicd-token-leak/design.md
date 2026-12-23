# Design

## Context

See proposal.md for motivation. The loader reads every `*.json` file in `app/stories` and passes each turn to the validator. Neither can judge realism, continuity or balance, so this file fixes the facts, effects and style that the story must follow. If the story text and this file disagree, one of them is a bug.

## Goals / Non-Goals

**Goals:**
- Every Turn 2 and Turn 3 follows from the choices before it.
- Sound decisions score well, and always picking the same letter never gives more than B.
- A reader without security knowledge can follow every turn.

**Non-Goals:**
- Exact AWS timing. Alerts arrive faster than they usually would, which suits a 90-second game.
- Matching the meters in the design PDF's mockup.

## Decisions

### 1. What really happened

The player is the on-call Incident Commander of a parcel-tracking service. The attacker wants the customer list, to sell it. This is the same in every branch:

1. 02:38: build 4182 on runner 07 installs a tampered package, `example-log-fmt`.
2. Its install script steals the temporary credentials of `role/ci-runner-prod` and sends them to 203.0.113.7.
3. 02:41:44, before the first choice takes effect: the intruder copies `tracking-api.env` from `env-backups`. It holds the key of `svc-export`, the account that partners use to export customer data.

So three things can stay open: **the stolen role, the bad package and the copied keys.** Every turn must be clear about the ones that matter there.

Title: "CI/CD token leak". Intro: "It is 02:41. You are the Incident Commander for a parcel-tracking service. An alert says a build server's credentials are being used from an unknown address. Customers are online and releases are waiting. You have three decisions."

### 2. Outline

The Situation column lists the facts to include, not the final text.

| Key | Title | MITRE | Situation | Why it follows |
|---|---|---|---|---|
| `""` | Build credentials used from outside | T1552 | The credentials of runner 07 are used from 203.0.113.7 while build 4182 is still running. | Start of the story. |
| `A` | The intruder is reading your backups | T1530 | See the approved sample turn. | Isolating a runner does not cancel stolen credentials. |
| `B` | Clean runner, same bad package | T1195 | Build 4183 installed example-log-fmt on runner 08 and the script ran again. The role is still used from 203.0.113.7. | The package was never removed. |
| `C` | Intruder out, releases stuck | T1195 | The role's old sessions are dead and builds are paused. example-log-fmt is still in the package list, and an urgent customer fix is waiting. | All pipelines use the revoked role. |
| `AA` | A stolen key logs in | T1078 | The role is closed and pipelines are paused. example-log-fmt is still in the package list. svc-export logs in from 198.51.100.23 with a key copied from env-backups. | The role is dead, but a copied key still works. |
| `AB` | The next release was swapped | T1195 | The role is still open. The intruder used it to replace the image tracking-api:release-118, which goes live in 4 minutes. example-log-fmt is not blocked. | The wrong key was replaced, so the role stayed open. |
| `AC` | Five files copied, keys inside | T1552 | After five minutes you closed the role and blocked example-log-fmt. The intruder is out, but took five files with working keys, one of them for svc-export. | Read-only still allowed copying; watching showed exactly what was taken. |
| `BA` | Customer list on its way out | T1567 | example-log-fmt is blocked, but the role is still open. svc-export is sending the customer list to an outside storage site. | The package was blocked, not the intruder. |
| `BB` | Blocked, then back again | T1530 | Copying from env-backups resumes from 198.51.100.23 with the same role. example-log-fmt is still being installed by new builds. | Only one address was blocked. |
| `BC` | What did they take? | T1552 | The role is closed and builds are stopped. example-log-fmt is still in the package list. Files were copied, but the proof on runner 07 was deleted. | Runner 07 was deleted in Turn 1. |
| `CA` | Same leak, second time | T1552 | Build 4183 ran the script on runner 08 and stole fresh credentials. They are used from 203.0.113.7. | Builds restarted with the same package. |
| `CB` | One key got out | T1078 | The role is closed, the package is gone and builds run again. The disk copy shows what the script stole, and the access log shows one copied file, with the svc-export key. It was just tried from 198.51.100.23. | Evidence was saved before the restart. |
| `CC` | An export nobody ordered | T1567 | The role is closed and builds run without example-log-fmt. svc-export is sending the customer list to an outside storage site, and nobody has found out yet how its key got out. | The proof on runner 07 was deleted. |

### 3. The role and the package at Turn 3

| Key | Stolen role | `example-log-fmt` |
|---|---|---|
| `AA` | Closed | Pipelines paused, still listed |
| `AB` | Open | In use |
| `AC` | Closed (stated) | Blocked (stated) |
| `BA` | Open (stated) | Blocked |
| `BB` | Open | In use |
| `BC` | Closed | Builds stopped, still listed |
| `CA` | Open again | In use |
| `CB` | Closed (stated) | Removed (stated) |
| `CC` | Closed (stated) | Removed (stated) |

Rules:
- "Stated" means that the situation must say so, because the options only make sense if the player knows it.
- An option that reopens builds or releases as a good choice blocks or removes the package first, and its text says so.
- A weak option may skip this. Its lesson then names what was left open.
- An option that leaves the role open never claims in its lesson that the intruder is out.

### 4. Options and effects

Effects are uptime / exposure / evidence / speed; lower exposure is better. Option texts and effects are final. Lessons may be reworded, but must make the point given here.

| Option | Text | Up / Exp / Ev / Sp | The lesson must say |
|---|---|---|---|
| A | Isolate runner 07 but keep it switched on for evidence | -5 / +10 / +20 / +10 | Kept the proof, but isolating a server does not cancel credentials that were already stolen. |
| B | Delete runner 07 and restart its build on a clean one | +5 / +15 / -25 / +10 | Looked clean, but destroyed the proof. The stolen credentials and the package both survived. |
| C | Revoke the role's active sessions, stopping every pipeline | -15 / -10 / 0 / +20 | Cut the intruder off fast, at the price of every pipeline. |
| A-A | Revoke the role's active sessions and pause all pipelines | -10 / -15 / +5 / +20 | See the sample turn. |
| A-B | Replace the deploy key and keep all jobs running | +5 / +15 / -5 / -15 | See the sample turn. |
| A-C | Make the role read-only and watch for five minutes | -5 / +10 / +20 / -15 | See the sample turn. |
| B-A | Block the package and keep builds running | 0 / +10 / +10 / -10 | Stopped new thefts, but not the credentials already stolen. |
| B-B | Block 203.0.113.7 from the backup bucket | 0 / +15 / -5 / +5 | An address is easy to change; the credentials and the package were the problem. |
| B-C | Revoke the role's sessions and stop all builds | -15 / -20 / +5 / +15 | Ended the access and stopped the package from running, at the cost of releases. |
| C-A | Restart every build now with the same settings | +15 / +25 / -5 / -10 | The package was still listed, so it could steal the new credentials too. |
| C-B | Copy runner 07's disk, then restart builds without the package | +10 / +5 / +25 / -5 | Saved the proof and removed the cause before restarting. |
| C-C | Delete runner 07 and rebuild from last week's package list | +10 / +10 / -25 / +10 | The older list was safe, but proof about the theft is gone. |
| AA-A | Reopen all pipelines now, note the login, replace the copied keys in the morning | +20 / +25 / -15 / -15 | The package was not blocked, so reopening let it run again, and the key stayed usable all night. |
| AA-B | Disable svc-export now, stop partner exports, keep pipelines paused until the morning | -15 / -5 / -5 / +15 | Fast and safe, but partners lost their exports. Pipelines must stay paused until the package is blocked. |
| AA-C | Save logs, replace copied keys, block the package, then reopen pipelines gradually | +15 / -5 / +20 / -10 | Slower, but the package was blocked before anything reopened, and the copied keys stopped working. |
| AB-A | Stop the release and revoke the role's sessions | -15 / -25 / +5 / +20 | Protected customers and closed the role. Before builds reopen, block the package and replace the copied keys. |
| AB-B | Let the release go and roll back if alarms fire | +5 / +25 / 0 / -20 | Customers got the intruder's code. The role and the package were also left alone. |
| AB-C | Delete the swapped image and release the previous one | -5 / -5 / -20 / +15 | The previous image was safe, but the role stayed open, so it could be swapped again. Deleting the image lost proof. |
| AC-A | Replace every key in all five files at once | -20 / -25 / 0 / +25 | Closed every door quickly, but services that used the keys had to restart. |
| AC-B | Replace the svc-export key first, then the others one by one | -5 / -15 / +5 / +10 | Most dangerous key first kept services up, but the others worked a little longer. |
| AC-C | Leave the keys active and raise an alarm on every use | 0 / +20 / +10 / -15 | Taught you more, but an alarm does not stop a stolen key. |
| BA-A | Cancel the export and disable svc-export | -15 / -20 / -5 / +20 | Stopped the export fast, but the role was still open, so the intruder kept a way in. |
| BA-B | Let the export finish to learn where it goes | 0 / +25 / +20 / -15 | You learned the destination by losing the customer list. The role stayed open too. |
| BA-C | Shut off svc-export and the role together, stopping builds too | -25 / -25 / +10 / +15 | Cost the most uptime, but closed both ways in at once. |
| BB-A | Block the new address too, and keep builds and backups running as normal | 0 / +10 / -5 / +5 | The same mistake twice: the role and the package were still untouched. |
| BB-B | Close the backup bucket to everyone, pause backups, and keep builds running | -10 / -10 / 0 / +15 | Protected the files, but backups stopped, and the role and the package were still untouched. |
| BB-C | Block the package, revoke the role's sessions, then save the access logs | -15 / -25 / +15 / +10 | Fixed the cause and the access together. The keys already copied still need replacing. |
| BC-A | Replace every key in the backup bucket tonight and keep all builds stopped | -20 / -5 / -5 / +15 | Safe without knowing what was taken, but many services restarted. Block the package before builds reopen. |
| BC-B | Read access logs, replace the taken keys, reopen builds with the package blocked | +5 / +5 / +25 / -10 | The access logs showed what the lost runner could not, and the package was blocked before builds reopened. |
| BC-C | Reopen builds with the package blocked, then check logs and replace keys tomorrow | +15 / +20 / -5 / -10 | Blocking the package made reopening safe, but copied keys worked all night. |
| CA-A | Revoke sessions again, remove the package, then restart builds | -10 / -20 / +10 / +5 | This time the cause was removed before the restart. The keys already copied still need replacing. |
| CA-B | Block the package and let the stolen session run out | +5 / +25 / -5 / -15 | Stopped a third theft, but the stolen session can work for hours. |
| CA-C | Delete both runners and pause all releases | -20 / -5 / -25 / +15 | Deleting runners does not end a stolen session, and it destroyed the proof. |
| CB-A | Replace the key now, then trace every request it made | -10 / -5 / +20 / +20 | Saved evidence pointed to one key, so the fix was small, fast and provable. |
| CB-B | Keep the key active and watch what the intruder does | 0 / +25 / +10 / -20 | You already knew enough; watching only gave the intruder time. |
| CB-C | Disable svc-export completely until morning | -15 / -5 / 0 / +25 | The fastest stop, but partners had no exports all night. |
| CC-A | Cancel the export and disable svc-export | -15 / -10 / 0 / +15 | Stopped the loss, but partners lost exports and the cause is still unclear. |
| CC-B | Pause the export, copy its log, then replace the key | -5 / -5 / +25 / -10 | Took longer, but recovered some of the proof lost with the runner. |
| CC-C | Let it finish and ask the storage site to delete it | +5 / +25 / -5 / -25 | Once data has left, you cannot be sure that every copy is deleted. Asking the site to delete it also removed proof. |

### 5. Scores

Calculated with `app/game` from the effects above.

| First two choices | then A | then B | then C |
|---|---|---|---|
| AA | 74 B | 83 A | 90 S |
| AB | 76 A | 58 C | 66 B |
| AC | 80 A | 79 A | 66 B |
| BA | 68 B | 58 C | 69 B |
| BB | 59 C | 65 B | 70 B |
| BC | 70 B | 75 A | 66 B |
| CA | 75 A | 59 C | 63 B |
| CB | 90 S | 73 B | 85 A |
| CC | 74 B | 75 A | 59 C |

Totals: 2 S, 8 A, 12 B, 5 C.

The S paths are AAC and CBA. Both score exactly 90, with no spare points. Within every turn, no option is at least as good as another on all four meters.

### 6. Fixed names, addresses and times

| What | Value |
|---|---|
| Runners and builds | `ci-runner-07` with build 4182; `ci-runner-08` with build 4183 (branches B and CA) |
| Role | `role/ci-runner-prod` |
| Bucket and files | `env-backups`; `tracking-api.env` is copied in every branch, `billing.env` from branch A on |
| Account | `svc-export` |
| Package | `example-log-fmt` |
| Swapped image (AB) | `tracking-api:release-118` |
| 203.0.113.7 | Receives the stolen credentials and uses the role |
| 198.51.100.23 | Turn 3 only: uses `svc-export`, and the role in BB |
| Turn 1 logs | 02:38 to 02:41:30, so the first copied file is not shown yet |
| Turn 2 logs | 02:44 to 02:46 |
| Turn 3 logs | 02:52 to 02:55 |

Technical facts that must stay right:
- Replacing an access key does not end a role session. Revoking sessions denies the ones issued earlier; new ones work.
- Deleting or isolating a server does not cancel credentials already stolen from it.
- An outsider's download from the bucket does not appear in the company's own network logs.
- The bucket's file reads are logged only because the company switched that on.

### 7. Style

- Plain English for a reader with no security background: short sentences, calm tone, no jokes. Terms are explained by their context.
- Situations are 35-50 words. Titles, options, hints, lessons and logs follow the validator's limits.
- A hint gives a gain and a cost, as `gain · cost`. It never says which option is right.
- The three options of a turn are similar in length and detail, so the best one does not stand out.
- A lesson says what the choice achieved and what it cost or left open, in the past tense. It must make sense alone, because the debrief shows it without the turn.
- Logs name keys but never show a value. If a value cannot be avoided, use `<redacted>` or `EXAMPLE-KEY-ID`.
- No IP address in the title or intro, because the loader does not check them.

### 8. Approved sample turn (branch A)

Use it unchanged.

> **The intruder is reading your backups** (T1530)
>
> Runner 07 gave you proof: a package called example-log-fmt ran a hidden script and stole the runner's temporary credentials. But those credentials still work. Someone outside is using them to copy files from env-backups, where old settings and keys are stored. New releases are waiting.

```text
[02:44:12] CRIT cloudtrail: ListBuckets by role/ci-runner-prod from 203.0.113.7
[02:44:19] ALERT s3-access: GetObject env-backups/billing.env from 203.0.113.7
[02:44:25] INFO ci-queue: 6 releases waiting, ci-runner-07 isolated
```

| Option | Hint | Lesson |
|---|---|---|
| A. Revoke the role's active sessions and pause all pipelines | stops the intruder · releases stop | Revoking the sessions cut off the stolen credentials at once. The price was a full release stop, because every pipeline uses the same role. |
| B. Replace the deploy key and keep all jobs running | releases continue · the role stays open | The intruder was using the role's temporary credentials, not the deploy key. Find out which credential is being misused before you replace one. |
| C. Make the role read-only and watch for five minutes | blocks changes · copying continues | Watching showed exactly which files were taken. But a read-only role can still read, so the copying went on for five more minutes. |

### 9. The rank rule is enforced by a test, not the loader

The test plays all 27 paths of every stored story with `apply_effects`, `score` and `rank`. A balance problem should fail CI, not stop the app from starting. Checking it in the loader would also force every small story in the loader tests to be balanced. Stories 2 and 3 (#28) are covered without new tests.

## Risks / Trade-offs

- [The S paths have no spare points] → The rank test fails if an effect change removes both.
- [Always choosing the lowest exposure gives an S] → Accepted: quick containment is sound here, and hints do not show numbers.
- [The validator cannot see technical or continuity mistakes] → A temporary script lists names, addresses and times per branch, and the user reads all 13 turns. An AWS reader is optional.
- [The secret scan could flag a log line] → Placeholders only; run gitleaks before the first commit, because CI scans the full history.
