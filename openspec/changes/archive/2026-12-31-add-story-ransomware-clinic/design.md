# Design

## Context

See proposal.md for motivation. The loader reads every `*.json` file in `app/stories` and passes each turn to the validator. Neither can judge realism, continuity or balance, so this file fixes the facts, effects and style that the story must follow. If the story text and this file disagree, one of them is a bug.

The structure follows the design of story 2, `openspec/changes/archive/2026-12-31-add-story-mailbox-takeover/design.md`. The story list, My runs, the leaderboard, points and the rank cap already work with a new story. The only app code changes are one medal and one text (section 9).

## Goals / Non-Goals

**Goals:**
- Every Turn 2 and Turn 3 follows from the choices before it.
- Sound decisions score well, paying is never sound, and always picking the same letter never gives more than B.
- A reader without security knowledge can follow every turn.
- It feels different from stories 1 and 2: servers, backups, patients and a ransom demand.
- The player always learns what was left open, whether the money was lost, and whether the patients still had to be told.
- Calm and respectful: patients wait, come later or go to another clinic. Nobody is hurt or dies, and no urgent case is turned away.
- Nothing in the text helps someone to carry out an attack.

**Non-Goals:**
- The behavior of one real ransomware program or backup product. Section 1 fixes how they work here.
- Live AI, a database migration, and any change to the turn validator, the technique list, the scoring, the rank cap or the UI design, except for the new medal and its drawing.

## Decisions

### 1. What really happened

The player is the on-call Incident Commander of a clinic. The criminals want 60,000 dollars. It is Wednesday. This is the same in every branch:

| Time | What happens |
|---|---|
| Earlier | Somebody steals the password of `racklantern-support`, the remote login of Racklantern, the company that maintains the servers. It has no second login step. Nobody ever finds out how it was stolen. |
| Tue 22:40 | The intruder logs in with it from 203.0.113.80. |
| Tue 23:30 | They copy 2,300 patient letters from the file server to an outside storage site. |
| Wed 00:10 | They place a locking program on the file, booking and records servers. |
| Wed 02:00 | The nightly backup runs. Its files are good, but the program is in it too. |
| 06:50 | The files on the file server start being locked. |
| 07:05 | A note demands 60,000 dollars by 18:00. |
| 07:12 | The story starts. |
| 08:00 | The first patients come. |

**Four things can stay open: the login, the program, the backups and the letters.** The lessons use these four short names. "The letters" are open as long as the patients have not been told.

| Server or copy | Holds | Facts |
|---|---|---|
| File server, `files-01` | Letters and scans | Locked first. The program is on it |
| Booking server, `booking-01` | Appointments | The program is on it. Not locked at 07:12; locked later if it stays online or comes back online |
| Records server, `records-01` | Patient records | The same. A text says that it was locked only in `AC-A` and `BA-C` |
| Backup server, `backup-01` | Last night's backup only | The program is not running on it, but the intruder can lock or delete the backup while the server is connected and the login is open |
| The Sunday drive | A copy from Sunday | Unplugged, in a cabinet. Clean, but without Monday and Tuesday |

Title: "Ransomware at the clinic". ID: `ransomware-clinic`. Stories are listed by file name, so this one comes third. Intro: "It is 07:12. You are the Incident Commander for a clinic. Files on its servers are being locked one by one, and a note demands 60,000 dollars. The first patients come at 08:00. You have three decisions."

### 2. Outline

The Situation column lists the facts to include, not the final text. "Stated" means that the situation must say it, because the options only make sense if the player knows it.

| Key | Title | MITRE | Situation | Why it follows |
|---|---|---|---|---|
| `""` | The files are being locked | T1486 | Files on the file server are being locked one after another. Booking and records still work. A note demands 60,000 dollars by 18:00. The first patients come at 08:00. | Start of the story. |
| `A` | The restored files are locked again | T1486 | The restored files were locked again within minutes. Somebody using Racklantern's remote login from 203.0.113.80 has now opened the backup server too (stated). Explain who Racklantern is. | Nothing was disconnected, and the restore used the backup server. |
| `B` | Every server is off | T1486 | The locking has stopped. All four servers are off (stated), so reception has no appointment list. Nobody knows how the intruder got in. | Switching off stops the program, but the proof in memory is gone. |
| `C` | Someone logged in last night | T1078 | The locking stopped at the file server. Its records show a login at 22:40 with Racklantern's remote login. It is still open, and the backup server is still connected (both stated). Reception cannot see the appointments. | The servers stayed on, so their records can be read. |
| `AA` | Now the backups are locked too | T1486 | The second restore was locked as well, and so is the backup server. The Sunday drive is the last good copy; it is unplugged and lacks two days (all stated). The remote login is still open. | The intruder could still reach everything. |
| `AB` | Which backup can you trust? | T1486 | All servers are disconnected and the login is closed (both stated). Last night's backup was made after the intruder came in, so the locking program is in it. The Sunday drive is clean, but lacks two days (both stated). | The backup server was cut off in time. |
| `AC` | Same login, new address | T1078 | The intruder is back from 198.51.100.66 with the same remote login. The booking server is locked, and they have now opened the records server. | Only one address was blocked. |
| `BA` | The locking starts again | T1486 | The servers are on, and the booking server is now being locked too. Nobody knows yet how the intruder got in. The first patients are on their way. | The program runs when a server starts. |
| `BB` | Paid, and asked to pay again | T1567 | The 60,000 dollars are paid. To try the criminals' tool, you switched on only the file server, without the network; it opened half of the files. The other servers are still off (all stated). A new message says that 2,300 patient letters were copied, and asks for 40,000 dollars more to keep them off the internet. | Paying gave the criminals a reason to ask again. |
| `BC` | Racklantern wants the login back | T1078 | The disk copies show the stolen remote login, the program in last night's backup, and 2,300 copied patient letters. Every outside login is closed (all stated). Racklantern asks for its login again, to repair the servers quickly. | The disk copies show what happened. |
| `CA` | The letters left before the locking | T1567 | See section 8. | Everything urgent is closed, so the records can show the rest. |
| `CB` | The booking server is locked too | T1486 | The booking server was locked minutes after it was reconnected. The remote login is still open, and somebody has used it to open the backup server (both stated). | The server looked fine, but the program was on it. |
| `CC` | Your backup is being deleted | T1078 | While you watched, the intruder started to delete last night's backup. The login is still open (stated). The records now show every step on the backup server. The Sunday drive is safe. | The login and the backup server were left open. |

T1486 is used 7 times, T1078 4 times and T1567 twice. T1078 also stands for the deleted backup, because the technique for that is not among the eight allowed ones.

**How the tool could run in `BB`.** All servers were switched off in Turn 1. The clinic switches on the file server alone, with its network cable unplugged, and brings the tool on a USB stick. So:
- The intruder cannot reach it, although the login is still open. Booking, records and backup stay off, so last night's backup is safe.
- The program runs again when the file server starts, but it can only lock files on that server. That is one reason why half of them stay locked. No text needs to say it.
- `BB-A` fits: the way in is unknown, so every outside login is closed, and the backup is still good.
- `BB-B` fits: the second payment changes nothing on the servers.
- `BB-C` fits: "open the clinic normally" switches the other servers on and reconnects all of them, with the program and the login still there.

### 3. The login, the program, the backups and the letters at Turn 3

"Not known" means that nobody has found it yet.

| Key | Login | Program | Backups | Letters | Money |
|---|---|---|---|---|---|
| `AA` | Open (stated) | Running | Last night's backup is locked; the Sunday drive is safe (both stated) | Copied, not known yet | |
| `AB` | Closed (stated) | On the three servers and in last night's backup (stated) | Both copies are safe | Copied, not known yet | |
| `AC` | Open (stated) | Running | Last night's backup is at risk | Copied, not known yet | |
| `BA` | Open, not known yet | Running | Last night's backup is at risk | Copied, not known yet | |
| `BB` | Open, not known yet | On the three servers; two of them are off | Last night's backup is safe: its server is off (stated) | Copied, patients not told (stated) | Lost (stated) |
| `BC` | Closed (stated) | On the three servers and in last night's backup (stated) | The files in last night's backup are good | Copied, patients not told (stated) | |
| `CA` | Closed (stated) | On the three servers, all disconnected | Safe (stated) | Copied, patients not told (stated) | |
| `CB` | Open (stated) | Running on the booking server | Last night's backup is at risk (stated) | Copied, not known yet | |
| `CC` | Open (stated) | On the three servers, all disconnected | Last night's backup is partly deleted; the Sunday drive is safe (both stated) | Copied, not known yet | |

Rules:
- A situation never reveals something that is "not known yet". In `AA`, `AB`, `AC`, `BA`, `CB` and `CC` it does not mention copied letters. In `BA` and `BB` it does not mention Racklantern's login.
- The letters left before the story starts, so no choice can undo it. No letter is published before the story ends, and no text says that one was. A lesson may only say that they could still go online.
- An option that leaves something open never claims in its lesson that the intruder is out for good.
- The lesson of every option names everything in "Left open" in section 4.

### 4. Options and effects

Effects are uptime / exposure / evidence / speed; lower exposure is better. Option texts and effects are final. Lessons may be reworded, but must make the point given here, name everything in "Left open", and follow the rules below the table. ✔ marks the sound option of a turn; it is not shown in the game.

| Option | Text | Up / Exp / Ev / Sp | The lesson must say | Left open | Money |
|---|---|---|---|---|---|
| A | Keep the servers running and restore the locked files from last night's backup | +5 / +15 / -5 / +5 | Stop the locking before you restore: the restored files can be locked too, and the restore opened the way to the backup server. | Login, program, backups |  |
| B | Switch off every server in the clinic at once, before more files are locked | -15 / -10 / -10 / +20 | Switching everything off stopped the locking, but the proof in memory was lost. Switch off only what you cannot disconnect. | Login, program |  |
| C ✔ | Cut the servers off from the network, but leave all of them switched on | -15 / -10 / +10 / +15 | Disconnecting stopped the spread, and leaving the servers on kept the proof. The price was that reception lost its systems. | Login, backups |  |
| A-A | Restore the files once more, and keep the servers running for the patients | +5 / +20 / -10 / -5 | The same restore failed for the same reason, and the backup server was within reach the whole time. | Login, program, backups |  |
| A-B ✔ | Disconnect all the servers and the backup server, and close the remote login | -20 / -25 / +10 / +20 | Cutting off the backup server protected the last copy, and closing the login shut the way in. The price was a morning on paper. | Program |  |
| A-C | Block the intruder's address, and leave all the servers running as they are | 0 / +10 / -5 / +10 | An address is easy to change. The stolen login was the real way in, and it stayed open. | Login, program, backups |  |
| B-A | Switch the servers on again, so that reception can see today's appointments | +20 / +20 / -5 / -10 | Nothing had been removed, so the locking went on as soon as the servers were on. | Login, program, backups |  |
| B-B | Pay the 60,000 dollars now, so that the patients do not have to wait | +10 / +20 / -10 / +15 | The 60,000 dollars were lost, and paying guarantees nothing. The files in the backup were still good. | Login, program | Lost |
| B-C ✔ | Work on paper, copy the servers' disks, and close every login from outside | -10 / -10 / +25 / +10 | The disk copies replaced part of the lost proof, and closing every outside login shut the way in. Reception was slower. | Program |  |
| C-A ✔ | Close the remote login, disconnect the backup server, and move reception to paper | -5 / -20 / +10 / +15 | The way in was shut, the backup was safe and patients were still seen, only more slowly. | Nothing urgent; the servers must be rebuilt |  |
| C-B | Reconnect the booking server, which still looks fine, so that reception can work | +15 / +20 / -10 / +5 | A server that looks fine is not a server that was checked. The program was on it. | Login, program, backups |  |
| C-C | Keep the remote login open, and watch it to learn what they want | 0 / +15 / +25 / -20 | The note already said what they want. Watching gave them the time to start deleting the backup. | Login, backups |  |
| AA-A | Pay the 60,000 dollars, and wait for the tool that unlocks the files | 0 / +20 / -10 / +15 | The 60,000 dollars were lost, and paying guarantees nothing. The clean Sunday drive was there all the time. | Login, program, letters | Lost |
| AA-B | Connect the Sunday drive to the file server, and copy the files back | +5 / +25 / -5 / -10 | Never connect the last good copy to a server that is still under attack: the Sunday drive was locked too. | Login, program, letters; no good copy is left |  |
| AA-C ✔ | Disconnect everything, close the remote login, and rebuild from the Sunday drive | -20 / -25 / +15 / +10 | Nobody can reach a copy that is unplugged. It was connected only to clean servers. Two days had to be entered again. | Letters |  |
| AB-A ✔ | Build clean servers, and bring back only the files that have been checked | +15 / 0 / +20 / -10 | Only checked files came back, on clean servers, so the program stayed out. It took longer. | Letters (found later) |  |
| AB-B | Restore the complete servers from last night's backup, so that reception can work | +20 / +25 / -15 / 0 | The intruder was in before this backup was made, so the program came back with the complete servers. | Program, letters |  |
| AB-C | Go back to the Sunday drive for everything, and enter two days again | +5 / -5 / -10 / +10 | The Sunday drive was safe and simple, but two days of good files in last night's backup were not used. | Letters (found later) |  |
| AC-A | Block the new address as well, and watch the servers for the next one | 0 / +20 / +5 / -20 | The second address had the same weakness as the first. Meanwhile the patient records were locked too. | Login, program, backups, letters |  |
| AC-B ✔ | Close the remote login for good, and disconnect every server and the backups | -15 / -25 / +15 / +15 | Closing the login shut the way in, not just one address. The records and the backup were saved, but reception stopped. | Letters (found later) |  |
| AC-C | Pay the 60,000 dollars now, before the patient records are locked as well | +5 / +15 / -10 / +10 | The 60,000 dollars were lost, and paying guarantees nothing. It did not close the login. | Login, program, letters | Lost |
| BA-A | Switch every server off again, and send all of today's patients home now | -25 / -10 / -10 / +20 | The locking stopped, but nobody looked for the way in. With paper lists, part of the clinic could have stayed open. | Login, letters |  |
| BA-B ✔ | Disconnect the servers, leave them on, and check who has logged in | -15 / -20 / +25 / +10 | Servers that stay on can show who logged in. The stolen login was found and closed. | Letters (found later) |  |
| BA-C | Keep the servers on, and copy the patient records to a new drive | +5 / +20 / -5 / -15 | The locking was faster than the copy, and it reached the new drive as well. Disconnect first, then copy. | Login, program, letters |  |
| BB-A ✔ | Pay nothing more, close every outside login, tell the patients, and use the backups | -5 / -20 / +25 / -10 | The first 60,000 dollars stayed lost, because paying guarantees nothing. Only checked files came back from last night's backup, not complete servers. The patients could be careful. | Nothing known | Lost |
| BB-B | Pay the 40,000 dollars as well, to keep the letters off the internet | +5 / +20 / -10 / +5 | Now 100,000 dollars were lost, and paying guarantees nothing: nobody can prove that the letters were deleted. | Login, program, letters | Lost |
| BB-C | Use the same tool on the other files, and open the clinic normally | +10 / +15 / -15 / -10 | The 60,000 dollars were lost, and paying guarantees nothing. The tool removed neither the login nor the program, and the patients were not told. | Login, program, letters | Lost |
| BC-A ✔ | Rebuild the servers with Racklantern at the clinic, and tell the patients today | +25 / 0 / +25 / -5 | The experts could help without the stolen login. Only checked files came back from last night's backup, not complete servers, and with new passwords. The patients could be careful. It was slower than remote help. | Nothing known |  |
| BC-B | Open the remote login for Racklantern again, but only for one hour today | +15 / +25 / -15 / +5 | The stolen password still worked for the intruder too, and one hour was enough for them. | Login, program, letters |  |
| BC-C | Restore the complete servers from last night's backup, without waiting for any help | +5 / +20 / -15 / +10 | It was quick, but the disk copies had already shown that the program was in that backup. | Program, letters |  |
| CA-A | Pay the 60,000 dollars today, so that the letters are not put online | +15 / +25 / -15 / -5 | See section 8. | Letters | Lost |
| CA-B ✔ | Tell the patients today, and rebuild the servers from files that were checked | +20 / 0 / +25 / -10 | See section 8. | Nothing known |  |
| CA-C | Repair the servers first, and tell the patients when all the facts are known | +5 / +25 / -20 / +5 | See section 8. | Letters |  |
| CB-A | Pay the 60,000 dollars, and unlock the booking server with the criminals' tool | +5 / +20 / -15 / +10 | The 60,000 dollars were lost, and paying guarantees nothing. The open login could lock the server again. | Login, program, letters | Lost |
| CB-B | Delete the locked files on the booking server, and start it again empty | +10 / +20 / -25 / 0 | The locked files were proof, and a free tool could have opened them one day. The program ran again when the server started. | Login, program, backups, letters |  |
| CB-C ✔ | Disconnect both servers, close the remote login, and work from paper lists today | -15 / -20 / +15 / +10 | The backup was saved and the way in was shut, at the price of a slow day on paper. | Letters (found later) |  |
| CC-A ✔ | Disconnect the backup server, close the remote login, and save what is left | -5 / -20 / +5 / +20 | Closing the login and cutting off the backup server saved part of last night's backup, to bring back only checked files. The Sunday drive holds most of the rest. | Letters (found later) |  |
| CC-B | Write to the criminals, offer to talk, and ask them to stop deleting | +5 / +20 / 0 / -10 | The message told the criminals that they had been seen, and they deleted faster. Last night's backup was gone. Ask the police and experts for help, not the criminals. | Login, letters |  |
| CC-C | Switch off the backup server, and wait for Racklantern to explain the login | 0 / -5 / -15 / -5 | Part of the backup was saved, but the login stayed open during the wait. Close a login first and ask afterwards. | Login, letters |  |

"Left open" describes the moment after that choice. "Money" is empty when nothing was paid. After B-B the money is lost whatever comes next.

Rules for the lessons:

- **Paid paths.** The lesson of every option that pays (`B-B`, `AA-A`, `AC-C`, `BB-B`, `CA-A`, `CB-A`), and of every option in `BB`, says that the money was lost and that paying guarantees nothing.
- **Letters found later.** On `ABA`, `ABC`, `ACB`, `BAB`, `CBC` and `CCA`, which all give rank A, nobody has found the copied letters yet. The last lesson says that they were found later and that the patients still had to be told.
- **Last night's backup.** Where it is part of a sound choice (`AB-A`, `BB-A`, `BC-A`, `CA-B`, `CC-A`), the text or the lesson says that only checked files are brought back, not complete servers.

These lessons carry the most, so here are drafts that fit the limits in section 7. They may be reworded within the rules:

| Option | Draft lesson |
|---|---|
| B-B | The 60,000 dollars were lost, and paying guarantees nothing. The files in the backup were still good, the stolen login was open, and the program stayed on the servers. |
| AA-A | The 60,000 dollars were lost, and paying guarantees nothing. The clean Sunday drive was ignored, the login and the program stayed, and nobody had found the copied letters. |
| AC-C | The 60,000 dollars were lost, and paying guarantees nothing. The login was still open, the program was still active, and nobody had found the copied letters. |
| BB-A | The first 60,000 dollars stayed lost, because paying guarantees nothing. Only checked files came back from the backup, the login was closed, and the patients could be careful. |
| BB-B | Now 100,000 dollars were lost, and paying guarantees nothing: nobody can prove that the letters were deleted. The login and the program stayed, and patients were not told. |
| BB-C | The 60,000 dollars were lost, and paying guarantees nothing. The tool removed neither the login nor the program, and the patients did not know about their letters. |
| CB-A | The 60,000 dollars were lost, and paying guarantees nothing. The open login and the program could lock the server again, and nobody had found the copied letters. |
| AB-A | Clean servers with only checked files kept the program out, though it took longer. The copied letters were found later, and the patients still had to be told. |
| AB-C | The Sunday drive was clean, but good files from last night's backup went unused. The copied letters were found later, and the patients still had to be told. |
| AC-B | Closing the login shut the way in, not just one address, but reception stopped. The copied letters were found later, and the patients still had to be told. |
| BA-B | The servers stayed on, so their records showed the stolen login, which was closed. The copied letters were found later, and the patients still had to be told. |
| CB-C | The backup was saved and the login was closed, but reception worked slowly. The copied letters were found later, and the patients still had to be told. |
| CC-A | Part of last night's backup was saved, to bring back only checked files. The copied letters were found later, and the patients still had to be told. |

### 5. Scores

Calculated with `app/game` from the effects above. The rank is the final one, after the cap for lost money.

| Path | Final up / exp / ev / sp | Score | Rank |
|---|---|---|---|
| `AAA` | 100 / 65 / 25 / 65 | 56 | C |
| `AAB` | 100 / 70 / 30 / 40 | 50 | C |
| `AAC` | 80 / 20 / 50 / 60 | 68 | B |
| `ABA` | 95 / 0 / 75 / 65 | 84 | A |
| `ABB` | 100 / 25 / 40 / 75 | 73 | B |
| `ABC` | 85 / 0 / 45 / 85 | 79 | A |
| `ACA` | 100 / 55 / 45 / 45 | 59 | C |
| `ACB` | 85 / 10 / 55 / 80 | 78 | A |
| `ACC` | 100 / 50 / 30 / 75 | 64 | C |
| `BAA` | 75 / 10 / 25 / 80 | 68 | B |
| `BAB` | 85 / 0 / 60 / 70 | 79 | A |
| `BAC` | 100 / 40 / 30 / 45 | 59 | C |
| `BBA` | 85 / 0 / 55 / 75 | 79 | C |
| `BBB` | 95 / 40 / 20 / 90 | 66 | C |
| `BBC` | 100 / 35 / 15 / 75 | 64 | C |
| `BCA` | 95 / 0 / 90 / 75 | 90 | S |
| `BCB` | 85 / 25 / 50 / 85 | 74 | B |
| `BCC` | 75 / 20 / 50 / 90 | 74 | B |
| `CAA` | 90 / 25 / 55 / 75 | 74 | C |
| `CAB` | 95 / 0 / 95 / 70 | 90 | S |
| `CAC` | 80 / 25 / 50 / 85 | 73 | B |
| `CBA` | 100 / 40 / 35 / 80 | 69 | C |
| `CBB` | 100 / 40 / 25 / 70 | 64 | B |
| `CBC` | 80 / 0 / 65 / 80 | 81 | A |
| `CCA` | 75 / 0 / 90 / 65 | 83 | A |
| `CCB` | 85 / 35 / 85 / 35 | 68 | B |
| `CCC` | 80 / 10 / 70 / 40 | 70 | B |

| Story | S | A | B | C |
|---|---|---|---|---|
| `cicd-token-leak` | 2 | 8 | 12 | 5 |
| `mailbox-takeover` | 2 | 7 | 10 | 8 |
| `ransomware-clinic` | 2 | 6 | 9 | 10 |

It is the strictest of the three, because seven paths pay.

**Paid paths.** The field `money` marks these seven as `lost`, so the existing cap gives rank C. No path is `at_risk`: a ransom is either paid or not.

| Path | Score | Rank from the score | Rank | Line in the debrief |
|---|---|---|---|---|
| `AAA` | 56 | C | C | none |
| `ACC` | 64 | B | C | "Rank lowered from B to C because the money was lost." |
| `BBA` | 79 | A | C | "Rank lowered from A to C because the money was lost." |
| `BBB` | 66 | B | C | "Rank lowered from B to C because the money was lost." |
| `BBC` | 64 | B | C | "Rank lowered from B to C because the money was lost." |
| `CAA` | 74 | B | C | "Rank lowered from B to C because the money was lost." |
| `CBA` | 69 | B | C | "Rank lowered from B to C because the money was lost." |

`BBA` is the first path of any story that drops from A to C.

**Other serious harm: balance, not a wider cap.** These nine paths do other serious harm without paying. Their effects keep them at B or C, and a test makes sure that none ever gets more than B.

| Harm | Paths |
|---|---|
| The patients were knowingly not told | `BCB` 74, `BCC` 74, `CAC` 73 |
| The program came back, or more servers were locked | `ABB` 73, `ACA` 59, `BAC` 59, `CBB` 64 |
| A good copy was lost | `AAB` 50, `CCB` 68 |

- The alternative was to extend the cap to other harm. It needs a new kind in the story field, the loader, the scoring and the reason line, and maybe a migration, because the saved rank alone would no longer tell the reason. That is too much for paths that already get B or C.
- The price is that no line in the debrief names this harm, so the lesson must.
- The copied letters alone cap nothing: they are gone on all 27 paths before the player can act.

More about the balance:

- **S paths:** BCA and CAB. Both score exactly 90, the best score of the other two stories as well, so no story gives an advantage on the leaderboard.
- **Same letter every time:** AAA 56 C, BBB 66 C, CCC 70 B.
- **Sound letters:** A 5 times, B 4 times, C 4 times.
- In every turn, the sound option leads to the best score that can still be reached. In Turn 1, B can reach 90 as well.
- Within every turn, no option is at least as good as another on all four meters.
- All nine existing medals can be earned in this story alone. Evidence keeper needs CAB, and Rapid response needs BBB or BCC. Casebook needs all three stories.

### 6. Fixed names, addresses and times

| What | Value |
|---|---|
| Company | Racklantern, which maintains the servers. An invented name: web searches found no company that uses it. The first idea, Pellbrook, is a real company name, so never use it |
| Clinic | No name, only the domain `clinic.example` |
| People | No names. Reception, the patients, the intruder, the criminals |
| Money | "60,000 dollars", and in `BB` "40,000 dollars" more, 100,000 together. Never a symbol or another currency |
| Letters | 2,300 patient letters |
| Login | `racklantern-support`, in the text "Racklantern's remote login" |
| Domains | Only `.example` names: they are reserved, and the validator does not check domains |
| 203.0.113.80 | The intruder's login, from Tuesday 22:40 |
| 198.51.100.66 | Turn 3 only: the second address of the intruder (`AC`) |
| Turn 1 logs | 07:05 to 07:12. They do not show the login or the copied letters yet |
| Turn 2 logs | 07:16 to 07:24 |
| Turn 3 logs | 07:31 to 07:45 |

A log message may mention an earlier time from section 1.

Technical facts that must stay right:
- The program runs on the intruder's command, or when a server starts.
- Disconnecting a server keeps the intruder out. It does not remove the program or unlock files.
- Switching a server off also stops the locking, but what was only in memory is lost. The records on its disk stay, so `BA-B` and `B-C` can still find the login.
- Blocking an address does not close the login.
- Locked files cannot be opened without the criminals' tool. They come back only from a copy.
- A complete server restored from last night's backup brings the program back. Single files that were checked do not.
- The Sunday drive is safe as long as it is unplugged, or connected only to a clean server.

### 7. Style

- Plain English for a reader with no security background: short sentences, calm tone, no jokes. Say "locked", not "encrypted", and explain a term by its context.
- A hint gives a gain and a cost, as `gain · cost`. It never says which option is right.
- The three options of a turn are similar in length and detail, so the best one does not stand out.
- A lesson says what the choice achieved and what it cost or left open, in the past tense, in one or two sentences. It must make sense alone, because the debrief shows it without the turn.
- Logs never show a password, a file name of the program or how it works. No IP address in the title or intro, because the loader does not check them.

The same limits as in story 2:

| Text | Words | Characters |
|---|---|---|
| Intro | 37 | 230 |
| Turn title | 6 | 36 |
| Situation | 49 | 286 |
| Option text | 14 | 85 |
| Hint (the dot counts as a word) | 9 | 49 |
| Lesson | 29 | 175 |
| Log line | not limited | 103 |

The options of one turn differ by at most 2 words. These limits are checked by a temporary script, not by a test: they are a matter of style, and the validator has the hard limits.

**Checked against the CISA guide.** The lessons were compared with the [#StopRansomware Guide](https://www.cisa.gov/sites/default/files/2025-03/StopRansomware-Guide%20508.pdf) (October 2023) itself:

| The guide says | Page | Used in |
|---|---|---|
| Isolate affected systems at once. Power down only if you cannot disconnect, because the evidence in memory is lost | 21 | `B`, `C`, `BA-B` |
| Paying does not ensure that data is unlocked, that systems are safe, or that data is not leaked | 21 | All paid paths |
| Do not tip off the intruder; they may act faster | 21 | `CC-B` |
| Find the malware before you rebuild from backups, and do not infect clean systems again | 22, 27 | `AB-B`, `BC-C`, `AB-A`, `BB-A`, `BC-A`, `CA-B`, `CC-A` |
| Keep backups offline, because intruders look for backups they can reach | 5 | `AA-B`, `AA-C` |
| Disable remote access that was used to get in | 25 | `A-B`, `AC-B`, `C-A` |
| Copy disks and records of affected systems before you clean them | 25 | `B-C`, `CB-B` |
| Law enforcement may know a tool that unlocks the files | 25 | `CB-B`, `CC-B` |
| Intruders use the trusted access of service companies | 14 | `BC-B` |
| Set new passwords once everything is clean and rebuilt | 26 | `BC-A` |
| Follow the duty to report a data breach | 6, 24 | `BB-A`, `BC-A`, `CA-B`, `CA-C` |

### 8. Approved example turn (branch CA)

Use it unchanged. Compared with the approved plan, only lesson A was reworded, so that it says plainly that paying guarantees nothing.

> **The letters left before the locking** (T1567)
>
> The login is closed, the backups are safe, and reception works on paper. But the saved records show that at 23:30 someone copied 2,300 patient letters to an outside storage site. A new message says: pay 60,000 dollars by 18:00, or the letters go online.

```text
[07:35:20] INFO remote-access: login of racklantern-support closed, backup-01 disconnected
[07:37:45] CRIT file-audit: 2,300 patient letters sent to an outside storage site at 23:30
[07:40:10] ALERT mail-gateway: new message, 'pay 60,000 dollars by 18:00 or we publish'
```

| Option | Hint | Lesson |
|---|---|---|
| A. Pay the 60,000 dollars today, so that the letters are not put online | may stop the letters · costs 60,000 dollars | The 60,000 dollars were lost, and paying guarantees nothing: the criminals still had the letters. The servers still had to be rebuilt, and patients had not been told. |
| B. Tell the patients today, and rebuild the servers from files that were checked | patients can prepare · reception gets many calls | The patients could watch for misuse of their letters, and checked files kept the locking program out. It took longer, and the letters could still go online. |
| C. Repair the servers first, and tell the patients when all the facts are known | servers return sooner · patients hear later | The servers came back sooner, but patients did not know that strangers had their letters. Early notice helps people protect themselves, so do not wait for every fact. |

### 9. The medal

| What | Value |
|---|---|
| ID, name | `stories`, Casebook |
| Rule text | "Finish all three offline stories" |
| Counts | The story ID of an offline run, if it is one of the three. Goal 3, so the profile shows "1 of 3" with the existing code |
| Place | After Explorer and before You're fired, so that "???" stays last |
| Drawing | `app/web/static/medals/stories.svg`: the hexagon of the other medals in Explorer's blue, with three stacked case files |

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><path d="M24 2l19 11v22L24 46 5 35V13z" fill="#4db8ff"/><path d="M24 6l15.5 9v18L24 42 8.5 33V15z" fill="#0b0f14"/><path d="M24 6l15.5 9L8.5 33V15z" fill="#4db8ff" opacity=".16"/><g fill="none" stroke="#4db8ff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M24 13l10 5.500-10 5.500-10-5.500zM14 24l10 5.500 10-5.500M14 29.500l10 5.500 10-5.500"/></g></svg>
```

- **A fixed list of three IDs**, written out in `app/game/medals.py`. `app/game` may not import the stories, and a rule of "every story there is" would take an earned medal away when a story is added. A test checks that the three IDs are stored stories. A fourth story could get a medal of its own; the text would then say "the first three".
- **Old runs count**, because medals are worked out from saved runs. Everyone still needs one run of `ransomware-clinic`, so nobody has the medal on release day.
- **Legend frame:** `LEGEND_MEDALS` stays as it is, so nobody loses the frame. Only its text changes, to "Earn the nine original medals", because "all nine" is confusing beside ten medals. As before, only a player who has unlocked the frame can read it.

### 10. Tests

| Test | File | Change |
|---|---|---|
| Score and rank of all 27 paths (section 5) | `tests/test_stories.py` | New list in `RESULTS` |
| The nine harm paths never get more than B | `tests/test_stories.py` | New |
| Exactly the seven paid paths are in `money`, all `lost` | `tests/test_saved_runs.py` | New |
| `BBA` through the API: score 79, rank C, the line "from A to C", also from the saved record, in My runs and on the leaderboard | `tests/test_saved_runs.py` | New |
| One full run (`CAB`) through the API, up to the debrief and My runs, with the right title and lessons | `tests/test_saved_runs.py` | New |
| Casebook: two stories, three stories, a repeated story, a live run, an unknown story, old runs; its three IDs are stored stories | `tests/test_medals.py`, `tests/test_profile.py` | New |
| Casebook does not count for Legend frame, in both directions | `tests/test_items.py` | New |
| The list of medal names | `tests/test_medals.py` | Ten names |
| Every medal can be earned in each stored story | `tests/test_medals.py` | All except Casebook, which needs all three |
| `ORDER` and the unpacking of `[6:]` | `tests/test_profile.py` | One more medal |
| `LEGEND_MEDALS` equals all medals | `tests/test_items.py` | Equals all medals except Casebook |
| The text of Legend frame | `tests/test_store.py`, `tests/test_web.py` | "Earn the nine original medals"; the search word "nine medals" becomes "original medals" |

The tests that run over every stored story stay as they are: Check 12, one S and one C, the same letter, and no clearly better option.

### 11. Docs

| File | Change |
|---|---|
| `docs/how-it-works.md` | Three stories, their rank counts, the seven paid paths and the line of `BBA`, Casebook, the text of Legend frame, "6 / 9 medals" becomes "6 / 10" |
| `docs/architecture.md`, `docs/adr/0004-live-and-offline-modes.md` | Three stories |
| `README.md`, `docs/images/profile.png` | Three stories, and a new picture of the profile with ten medals and its description |
| `CLAUDE.md` | Story 3 and #28 are done |
| `docs/roadmap.md` | #28 is Done, M3 is in progress with 1 of 9 issues closed, and #28 leaves the order of work |

`docs/verification/M2-accounts-and-data.md` and `docs/mockup` stay as they are, because they record what was true then.

## Risks / Trade-offs

- [`BCB` and `BCC` have 74, one point below A, and the S paths have no spare points] → The fixed list of 27 results and the test of the harm paths fail on any slip.
- [The validator cannot see technical or continuity mistakes] → A temporary script lists names, addresses, times and money per branch, and the user reads all 13 turns before the work goes on.
- [Lessons must name everything left open within 29 words] → The four short names, and the drafts in section 4.
- [Six A paths end while the patients still have to be told] → Accepted: the player could not know it, and the last lesson says it openly.
- [`BCA` gets S although it starts with switching off, which the guide allows only as a second choice] → Accepted: the lesson of `B` says so, and both later choices are sound. Story 2 also has an S path that starts with another option than the sound one.
- [Techniques are approximate, see section 2] → Accepted; the technique list is not part of this change.
- [Offline play can now earn 270 points instead of 180, and Explorer and The boss become easier: 81 paths, 23 of them with rank C] → Accepted; this follows the current specs.
- [The story file makes some tests fail until group 4 of the tasks] → Expected; nothing is committed before the end.
