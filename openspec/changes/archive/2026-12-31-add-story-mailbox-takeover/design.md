# Design

## Context

See proposal.md for motivation. The loader reads every `*.json` file in `app/stories` and passes each turn to the validator. Neither can judge realism, continuity or balance, so this file fixes the facts, effects and style that the story must follow. If the story text and this file disagree, one of them is a bug.

The structure follows the design of story 1, `openspec/changes/archive/2026-12-23-add-story-cicd-token-leak/design.md`. The story list, My runs, the leaderboard, medals and points already work with several stories. The only app code change is the rank cap for lost money (section 5), which the user decided after reading the 13 turns.

## Goals / Non-Goals

**Goals:**
- Every Turn 2 and Turn 3 follows from the choices before it.
- Sound decisions score well, and always picking the same letter never gives more than B.
- A reader without security knowledge can follow every turn.
- It feels different from story 1: people, mail, logins and money, not build servers.
- The player always learns what was left open and whether the money was lost.

**Non-Goals:**
- The behavior of one real mail product. Section 1 fixes how this mail system works.
- Story 3, the medal for every offline story, live AI, and any change to the score, the turn validator, the technique list or the UI, except for the rank cap and its line in the debrief (section 5).

## Decisions

### 1. What really happened

The player is the on-call Incident Commander of an online shop. The intruder wants one supplier payment. This is the same in every branch:

| Time | What happens |
|---|---|
| 08:47 | Robin in accounting types their password into a fake login page. |
| 08:52 | The intruder logs in to Robin's mailbox from 203.0.113.50. |
| 08:58 | They add a forwarding rule. It sends a copy of every incoming mail about invoices to an outside webmail address. |
| 09:05 | In Robin's name, they ask Sam, who prepares the payments, to change the bank account of Boxwillow, the box supplier. |
| 09:07 | They open the shared folder with supplier contracts and bank details. |
| 09:25 | Sam changes the account, unless somebody reaches Sam first (`BA`, `CA`, `CB`). |
| 10:00 | 48,000 dollars for invoice 2291 leave with the day's payments, unless they are stopped. In `CC` the intruder makes Sam hurry, and they leave at 09:33. |

So three things can stay open: **the login, the forwarding rule and the payment.** What else the intruder does depends on whether the login stays open.

Title: "Mailbox takeover". ID: `mailbox-takeover`. Intro: "It is 09:12. You are the Incident Commander for an online shop. An alert says someone at an unknown address is logged in to a mailbox in accounting. Today's supplier payments leave at 10:00. You have three decisions."

### 2. Outline

The Situation column lists the facts to include, not the final text. "Stated" means that the situation must say it, because the options only make sense if the player knows it.

| Key | Title | MITRE | Situation | Why it follows |
|---|---|---|---|---|
| `""` | Someone else is reading Robin's mail | T1078 | Robin in accounting typed their password into a fake login page this morning. Someone at 203.0.113.50 has been logged in since 08:52 and opens mails about invoices. Robin is working in the same mailbox. Payments leave at 10:00. | Start of the story. |
| `A` | New password, same intruder | T1078 | The new password works, but the intruder is still reading: their login from 08:52 never ended. They are writing to Sam, who prepares the payments. | A new password does not end a login that is already open. |
| `B` | Mailbox locked, mail still leaving | T1567 | The intruder is out and Robin cannot work. A forwarding rule still sends a copy of every incoming mail about invoices to an outside webmail address. | A locked mailbox still receives mail, and its rules still run. |
| `C` | A request Robin never wrote | T1078 | The records show the forwarding rule and the 09:05 mail asking Sam to change Boxwillow's bank account. The intruder is still logged in. | You saved the records and left the mailbox open. |
| `AA` | Robin's name on a fake mail | T1078 | The intruder, still logged in, sent the fake login page to 30 colleagues in Robin's name. Two of them typed their passwords, so three mailboxes are affected. | The second login step only applies to the next login. |
| `AB` | The intruder answered your warning | T1078 | The intruder read your warning and told Sam, in Robin's name, that it was only a test. Sam has changed the account. 48,000 dollars leave at 10:00. The login is still open. | The warning went into the mailbox that the intruder reads. |
| `AC` | One payment, one new account | T1078 | The intruder is out and the rule is gone (both stated). The sent mail shows the 09:05 request, and Sam has already changed the account. 48,000 dollars leave at 10:00. | You ended the logins and checked the mailbox, but the request had already been sent. |
| `BA` | The caller knows your invoice | T1078 | The mailbox is locked and the rule is gone (both stated). You reached Sam before the account was changed. A caller who claims to be from Boxwillow wants 48,000 dollars today. | You read the sent mail early, so the intruder has to try by phone. |
| `BB` | Sam has a question | T1078 | Robin works in a new mailbox. Sam asks whether Boxwillow's new bank account is right; 48,000 dollars go there at 10:00. Robin never asked for it, and the old mailbox with the proof is gone. | Deleting the mailbox also deleted the request that nobody had read. |
| `BC` | Refund list copied to a stranger | T1567 | The intruder is out, but the rule is still active (both stated). A colleague mailed Robin the monthly refund list, with invoice numbers and customers' bank details, and a copy went outside. | The mailbox was reopened without checking its rules. |
| `CA` | The password in an old mail | T1552 | Sam has put the payment on hold (stated). The rule is still active (stated). The intruder, still logged in, found an old mail with the shared password of the payment system and tried it from 198.51.100.77. | The payment was stopped, but the mailbox was left for later. |
| `CB` | The supplier folder was opened too | T1530 | Login, rule and payment are dealt with (all stated). The saved records also show that at 09:07 the intruder opened the shared folder with all supplier contracts and bank details. | Everything urgent is closed, so the saved records can show the rest. |
| `CC` | Sam paid early | T1078 | While you watched, the intruder told Sam it was urgent. Sam sent 48,000 dollars to the new account at 09:33, ahead of the others. The login and the rule are still active (both stated). | Watching gave the intruder time to finish. |

T1078 is used for 9 of the 13 turns, because phishing (T1566) and mail collection (T1114) are not among the eight allowed techniques. T1567 stands for copies of mail that leave through an outside webmail service.

### 3. The login, the rule and the payment at Turn 3

| Key | Intruder's login | Forwarding rule | Payment |
|---|---|---|---|
| `AA` | Open | Active, not known yet | Account changed, nobody knows yet; leaves at 10:00 |
| `AB` | Open | Active, not known yet | Account changed; leaves at 10:00 |
| `AC` | Closed (stated) | Removed (stated) | Account changed; leaves at 10:00 |
| `BA` | Closed (stated) | Removed (stated) | Account not changed; a caller is pushing |
| `BB` | Closed | Gone with the old mailbox | Account changed; leaves at 10:00 |
| `BC` | Closed (stated) | Active (stated) | Account changed, nobody knows yet; leaves at 10:00 |
| `CA` | Open (stated) | Active (stated) | On hold (stated). The shared payment password is stolen too |
| `CB` | Closed (stated) | Removed (stated) | On hold (stated). The supplier folder was read |
| `CC` | Open (stated) | Active (stated) | Sent at 09:33 (stated) |

Rules:
- A situation never reveals something that "nobody knows yet". For "Active, not known yet", it does not mention the rule.
- An option that leaves something open never claims in its lesson that the intruder is out for good.
- The lesson of every option that leaves the login, the rule or the payment open names each one that was left open.
- In every branch where the money is lost, or may be lost, the situation or the lesson says so clearly. The rank cap in section 5 follows the same list.

### 4. Options and effects

Effects are uptime / exposure / evidence / speed; lower exposure is better. Option texts and effects are final. Lessons may be reworded, but must make the point given here, name everything in "Left open", and say what "Money" says if it is lost or may be lost. ✔ marks the sound option of a turn; it is not shown in the game.

| Option | Text | Up / Exp / Ev / Sp | The lesson must say | Left open | Money |
|---|---|---|---|---|---|
| A | Change Robin's password now and let Robin keep working in the mailbox | +5 / +15 / -5 / +5 | A new password stops new logins, but not always one that is already open. The login, the rule and the request to Sam were all left. | Login, rule, payment |  |
| B ✔ | End every open login to Robin's mailbox and lock it for now | -15 / -10 / 0 / +20 | Ending the logins cut the intruder off; the price was that Robin could not work. The rule and the request to Sam were still there. | Rule, payment |  |
| C | Save the login and mail records first, and leave the mailbox open | 0 / +15 / +25 / -10 | The records later proved every step, but meanwhile the login, the rule and the payment all stayed open. | Login, rule, payment |  |
| A-A | Turn on a second login step for Robin, starting with the next login | -5 / +15 / -5 / +5 | A second step protects the next login. The open login never had to pass it, and the rule and the payment were left too. | Login, rule, payment |  |
| A-B | Mail Robin and Sam a warning about messages sent from Robin's mailbox | 0 / +20 / +5 / -15 | Never warn people through a channel the intruder can read; use the phone. The login, the rule and the payment stayed open. | Login, rule, payment |  |
| A-C ✔ | End all of Robin's open logins, then check the mailbox for changes | -10 / -20 / +15 / +10 | Ending the logins removed the intruder, and the check found the rule and the request. The payment itself still had to be stopped. | Payment |  |
| B-A ✔ | Copy the rule, delete it, then read what was sent from the mailbox | -5 / 0 / +25 / +10 | The copy kept the proof, and reading the sent mail showed the real goal, the payment, while Sam could still be reached. | Nothing |  |
| B-B | Delete the whole mailbox and set up a new one for Robin | +10 / +5 / -25 / +5 | Robin could work quickly, but the proof was deleted, and nobody learned that a payment had been redirected. | Payment |  |
| B-C | Give Robin a new password and open the mailbox again for work | +15 / +20 / -10 / -5 | A new password does not remove a forwarding rule. The rule kept copying mail, and the payment was not noticed. | Rule, payment |  |
| C-A | Call Sam to stop the payment first, and deal with the mailbox later | -5 / +10 / 0 / +15 | Protecting the money first was sensible, but the open login and the rule let the intruder try something else. | Login, rule |  |
| C-B ✔ | End the login, change the password, delete the rule, then call Sam | -10 / -25 / +10 / +20 | Closing the login, the password and the rule together left no way back, and Sam heard about the payment by phone. | Nothing |  |
| C-C | Watch the open login for ten more minutes to see the full plan | 0 / +20 / +15 / -20 | You already knew the plan. While you watched, Sam sent the money, and the login and the rule stayed open. | Login, rule, payment |  |
| AA-A | Pull back the mail and ask everyone to choose a new password today | 0 / +20 / -10 / +10 | A new password by tonight is too late: the open logins and the rule kept working, and nobody stopped the 48,000 dollars. | Login, rule, payment | Lost |
| AA-B ✔ | Secure all three mailboxes: new passwords, all logins ended, unknown rules deleted | -10 / -20 / +15 / +5 | All three mailboxes were closed to the intruder, and the check found the rule and the request to Sam in time to stop the payment. | Nothing | Safe |
| AA-C | Switch off mail for the whole company until every mailbox is checked | -25 / -20 / 0 / +15 | It stopped the fake mail, but the whole company paid for three mailboxes. The rule and the changed account were not found yet, so the 48,000 dollars may be lost. | Rule, payment | May be lost |
| AB-A ✔ | Phone Sam to stop the payment, then end all of Robin's open logins | -10 / -20 / +15 / +10 | The intruder cannot read or answer a phone call, so the money was safe. The rule still had to be removed. | Rule | Safe |
| AB-B | Mail Sam again from your own mailbox and wait for a clear answer | 0 / +20 / +5 / -20 | The intruder had already used mail to fool Sam. Waiting cost the time until 10:00, and 48,000 dollars left. The login and the rule stayed open. | Login, rule, payment | Lost |
| AB-C | Lock Robin's mailbox and stop every payment that is planned for today | -20 / -20 / 0 / +15 | The money was safe, but suppliers who were not involved went unpaid. The rule was still active. | Rule | Safe |
| AC-A | Call the number in the request and ask Boxwillow to confirm the account | 0 / +25 / +5 / -15 | The intruder wrote the request, so its phone number leads to the intruder, who confirmed it. 48,000 dollars went to the wrong account. | Payment | Lost |
| AC-B | Stop all of today's payments until every supplier account has been checked | -20 / -10 / 0 / +15 | The money was safe, but every supplier waited because of one changed account. | Nothing | Safe |
| AC-C ✔ | Stop this payment, then call Boxwillow on the number in the contract | -5 / -10 / +15 / +10 | Check a new bank account with a number you already had, never one from the request. The money was safe. | Nothing | Safe |
| BA-A | Let Sam test the caller with questions about invoice 2291 before anything is paid | 0 / +25 / -15 / +5 | The intruder had read the invoices, so knowing the details proved nothing. Sam believed them and paid the wrong account, and 48,000 dollars were lost. | Payment | Lost |
| BA-B ✔ | Hang up, call the contract's number, then reopen the mailbox with a new password | +15 / 0 / +20 / -5 | The known number reached the real Boxwillow. Slower, but the right account was paid and Robin could work. | Nothing | Safe |
| BA-C | Stop all supplier payments today, and warn every supplier about the attack by mail | -25 / 0 / -5 / +20 | The money was safe, but one call would have been enough, and every supplier went unpaid. | Nothing | Safe |
| BB-A ✔ | Stop the payment, save Sam's copy of the mail, then call Boxwillow | -5 / -10 / +25 / +5 | Sam's copy replaced part of the lost proof. The person who received a mail still has it. The money was safe. | Nothing | Safe |
| BB-B | Change the account back, pay on time, and close the case today | +5 / +5 / -15 / +10 | This payment was right, but nobody checked what else the intruder had asked for. | Nothing known; other requests were not checked | Safe |
| BB-C | Ask the bank to block the new account, and keep today's payments running | +5 / +25 / -10 / -20 | Your bank cannot simply block an account at another bank. Meanwhile the 48,000 dollars left. | Payment | Lost |
| BC-A | Block the outside address in the mail filter and let Robin work on | +5 / +10 / -10 / +5 | Copies stopped going to that address, but the rule stayed and nobody saw that the account had been changed. The 48,000 dollars left at 10:00. | Rule, payment | Lost |
| BC-B | Lock the mailbox again and look for the cause of this tomorrow morning | -20 / -5 / -5 / +15 | Robin could not work, and a lock does not stop a rule, so incoming mail was still copied. Nobody noticed the payment: the 48,000 dollars left at 10:00. | Rule, payment | Lost |
| BC-C ✔ | Save and delete the rule, then go through every mail that it copied | -5 / -15 / +25 / -5 | The list showed which customers to warn. It also held Sam's reply about the new account, so the payment was stopped. | Nothing | Safe |
| CA-A | Change the shared password now, and follow what the open login does next | -5 / +15 / +5 / +10 | The payment system was safe again, but the login and the rule stayed open, so the intruder could find the next secret. | Login, rule | Safe |
| CA-B | Shut down the payment system and end every open login in accounting | -25 / -15 / -5 / +20 | It ended the intruder's login, but nobody could pay or work. The rule kept running, and the stolen passwords were not changed. | Rule, both passwords | Safe |
| CA-C ✔ | End the login, change both passwords, and delete the intruder's forwarding rule | -10 / -20 / +10 / +10 | Both passwords, the login and the rule were closed together. Shared passwords do not belong in mail. | Nothing | Safe |
| CB-A ✔ | Phone the suppliers in the folder and compare every stored bank account | -5 / 0 / +15 / +20 | Suppliers were warned before anyone could use their details, and every account was checked. Payments waited during the calls. | Nothing | Safe |
| CB-B | Wait for a sign that the files are misused before you alarm anyone | +10 / +25 / 0 / -20 | The first sign of misuse could be a lost payment to another supplier. Warn people while it can still help. | The stolen supplier details | Safe; other payments are at risk |
| CB-C | Take the whole shared folder offline and stop all payments this week | -25 / -5 / -10 / +25 | The files had already been read, so closing the folder could not undo that. Everyone's work stopped, and the suppliers were not warned. | The stolen supplier details | Safe |
| CC-A | Cancel the payment in your own system and correct the supplier's account | 0 / +25 / -10 / +5 | Changing your own records does not bring back money that was sent; only the bank can try. The 48,000 dollars were lost, and the login and the rule stayed open. | Login, rule, payment | Lost |
| CC-B ✔ | Call the bank to get the payment back, then lock Robin's mailbox | -10 / -20 / +5 / +25 | A bank has the best chance in the first hours, so the call came first. The 48,000 dollars may still be lost, and the rule had to be removed. | Rule, payment | May be lost |
| CC-C | Lock the mailbox, then write the bank a full report with the records | -5 / -10 / +20 / -20 | The report was useful, but it reached the bank late, so the 48,000 dollars are probably lost. The rule was still active. | Rule, payment | May be lost |

"Left open" describes the moment after that choice. In Turn 1 and Turn 2, "Money" is empty because later choices decide it. The one exception is C-C, after which the money is always sent at 09:33, and its lesson says so.

### 5. Scores

Calculated with `app/game` from the effects above. The rank is the final one, after the cap below.

| Path | Final up / exp / ev / sp | Score | Rank |
|---|---|---|---|
| `AAA` | 95 / 60 / 30 / 70 | 59 | C |
| `AAB` | 85 / 20 / 55 / 65 | 71 | B |
| `AAC` | 70 / 20 / 40 / 75 | 66 | B |
| `ABA` | 90 / 25 / 65 / 50 | 70 | B |
| `ABB` | 100 / 65 / 55 / 20 | 53 | C |
| `ABC` | 80 / 25 / 50 / 55 | 65 | B |
| `ACA` | 90 / 30 / 65 / 50 | 69 | C |
| `ACB` | 70 / 0 / 60 / 80 | 78 | A |
| `ACC` | 85 / 0 / 75 / 75 | 84 | A |
| `BAA` | 75 / 25 / 60 / 85 | 74 | C |
| `BAB` | 90 / 0 / 95 / 75 | 90 | S |
| `BAC` | 50 / 0 / 70 / 100 | 80 | A |
| `BBA` | 85 / 0 / 50 / 80 | 79 | A |
| `BBB` | 95 / 10 / 10 / 85 | 70 | B |
| `BBC` | 95 / 30 / 15 / 55 | 59 | C |
| `BCA` | 100 / 30 / 30 / 70 | 68 | C |
| `BCB` | 75 / 15 / 35 / 80 | 69 | C |
| `BCC` | 90 / 5 / 65 / 60 | 78 | A |
| `CAA` | 85 / 50 / 80 / 65 | 70 | B |
| `CAB` | 65 / 20 / 70 / 75 | 73 | B |
| `CAC` | 80 / 15 / 85 / 65 | 79 | A |
| `CBA` | 80 / 0 / 100 / 80 | 90 | S |
| `CBB` | 95 / 25 / 85 / 40 | 74 | B |
| `CBC` | 60 / 0 / 75 / 85 | 80 | A |
| `CCA` | 95 / 70 / 80 / 25 | 58 | C |
| `CCB` | 85 / 25 / 95 / 45 | 75 | B |
| `CCC` | 90 / 35 / 100 / 0 | 64 | B |

Totals: 2 S, 7 A, 10 B, 8 C. Story 1 has 2 S, 8 A, 12 B, 5 C.

**Rank cap for lost money.** A good average must not hide that the money is gone. The cap changes only the rank, never the score, the effects or the points.

| The 48,000 dollars | Best rank | Paths | Rank lowered |
|---|---|---|---|
| Lost | C | `AAA`, `ABB`, `ACA`, `BAA`, `BBC`, `BCA`, `BCB`, `CCA` | `ACA`, `BAA`, `BCA`, `BCB`: from B to C |
| May be lost | B | `AAC`, `CCB`, `CCC` | `CCB`: from A to B |

- The story file lists these paths in an optional field `money`, with the value `lost` or `at_risk`. The loader checks it. The turns do not change, so an AI turn can never set a cap. Story 1 has no such field.
- `app/game` applies the cap. The capped rank is saved with the run, so My runs, the leaderboard, the medals and The boss use it.
- When the cap lowers a rank, the debrief shows one line under the score, also for a saved run and in the status line for screen readers: "Rank lowered from B to C because the money was lost." or "Rank lowered from A to B because the money may be lost." The six other paths already have a rank within their cap, so they show no line.
- The line is worked out from the saved score and rank: they differ only if a cap applied, and each cap has its own rank. So the database does not change.

- **S paths:** BAB and CBA. Both score exactly 90, with no spare points, and 90 is also the best score of story 1, so neither story gives an advantage on the leaderboard.
- **Same letter every time:** AAA 59 C, BBB 70 B, CCC 64 B.
- **Sound letters:** A 4 times, B 5 times, C 4 times.
- In every Turn 2 and Turn 3, the sound option leads to the best score. In Turn 1, B and C can both still reach 90.
- Within every turn, no option is at least as good as another on all four meters.
- All nine medals can be earned in this story alone. Rapid response needs path BAC.

### 6. Fixed names, addresses and times

| What | Value |
|---|---|
| People | Robin, in accounting. Sam, who prepares the payments. Neither has a pronoun other than they |
| Supplier | Boxwillow, who sells boxes to the shop. An invented name: web searches found no company that uses it |
| Payment | Invoice 2291, always written "48,000 dollars", never with a symbol or another currency |
| Domains | `shop.example`, `boxwillow.example`, `webmail.example` (receives the copies), `shop-login.example` (the fake login page). Only `.example` names: they are reserved, and the validator does not check domains |
| 203.0.113.50 | The intruder's login to Robin's mailbox |
| 198.51.100.77 | Turn 3 only: tries the shared password of the payment system (`CA`) |
| Turn 1 logs | 09:08 to 09:12. They do not show the rule or the 09:05 mail yet |
| Turn 2 logs | 09:16 to 09:21 |
| Turn 3 logs | 09:31 to 09:40 |

A log message may mention an earlier time from section 1.

Technical facts that must stay right:
- In this mail system a new password does not end open logins. Some real systems do end them, so lessons say "not always".
- Locking a mailbox ends its logins and blocks new ones. A new password alone, or ending the logins alone, does only its own half.
- A locked mailbox still receives mail, and its rules still run. So locking never stops the forwarding rule.
- Deleting the mailbox deletes its rules and its sent mail. A mail that Sam received stays with Sam.
- Money that has been sent can only come back through the bank, which can try, but not promise.

### 7. Style

- Plain English for a reader with no security background: short sentences, calm tone, no jokes. Terms are explained by their context.
- A hint gives a gain and a cost, as `gain · cost`. It never says which option is right.
- The three options of a turn are similar in length and detail, so the best one does not stand out.
- A lesson says what the choice achieved and what it cost or left open, in the past tense, in one or two sentences. It must make sense alone, because the debrief shows it without the turn.
- Logs never show a password. No IP address in the title or intro, because the loader does not check them.

No text is longer than the longest of its kind in story 1:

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

### 8. Approved example turn (branch BA)

Use it unchanged.

> **The caller knows your invoice** (T1078)
>
> Robin's mailbox is locked and the rule is gone. At 09:05 the intruder asked Sam, in Robin's name, to pay your box supplier Boxwillow into a new bank account. Sam has not changed it yet. Now a caller who claims to be from Boxwillow wants 48,000 dollars today.

```text
[09:31:05] INFO mail-rules: forwarding rule of robin@shop.example copied and deleted
[09:32:40] WARN mail-audit: 09:05 mail to Sam, 'new account for Boxwillow', sent from 203.0.113.50
[09:34:12] ALERT phone-desk: caller for Sam, says Boxwillow, asks about invoice 2291
```

| Option | Hint | Lesson |
|---|---|---|
| A. Let Sam test the caller with questions about invoice 2291 before anything is paid | tests the caller · the call goes on | The caller knew every answer, because the intruder had read the invoices in Robin's mailbox. Sam believed them and paid the wrong account, and 48,000 dollars were lost. |
| B. Hang up, call the contract's number, then reopen the mailbox with a new password | uses a number you trust · takes longer | The number in the contract reached the real Boxwillow, who had not changed banks. It took longer, but the right account was paid and Robin could work again. |
| C. Stop all supplier payments today, and warn every supplier about the attack by mail | no money leaves · every supplier waits | Stopping everything kept the money safe, but suppliers who were not involved went unpaid. One call to Boxwillow on a known number would have been enough. |

### 9. The new rules are enforced by tests, not the loader

As with the S and C rule, a balance problem should fail CI, not stop the app from starting. The two new rules run over every stored story, so story 3 has to follow them too. Story 1 already passes both.

| Test | File | Change |
|---|---|---|
| Fixed score and rank of all 27 paths, for `mailbox-takeover` (section 5) and `cicd-token-leak` (section 5 of its design). A stored story without a list fails | `tests/test_stories.py` | New |
| The same letter three times never gives more than B, for every stored story | `tests/test_stories.py` | New |
| No option is at least as good as another of its turn on all four meters, for every stored story | `tests/test_stories.py` | New |
| The rank and the line in the debrief of all 11 capped paths, through the API, also from the saved record; the cap rules; a bad `money` field | `tests/test_saved_runs.py`, `tests/test_scoring.py`, `tests/test_stories.py` | New |
| One run of `mailbox-takeover` through the API, up to the debrief and My runs, with the right title | `tests/test_api.py` or `tests/test_saved_runs.py` | New |
| Every medal can be earned, for each stored story | `tests/test_medals.py` | Now covers each story |

Check 12 and the S and C test already read every file in the folder and stay as they are.

### 10. Docs

| File | Change |
|---|---|
| `docs/how-it-works.md` | Two stories, the rank counts of both, the two new rules, the rank cap, the `money` and `rank_note` fields |
| `docs/architecture.md`, `README.md`, `docs/adr/0004-live-and-offline-modes.md` | Two stories instead of one; the rank cap in the README |
| `CLAUDE.md` | M2 is done, M3 is next, two stories |
| `docs/roadmap.md` | #28 shows "Story 2 done, story 3 open" and stays open; M3 stays at 0 of 9 closed. The new order: #28 (with story 3), the review 1 fixes of #30, #21 to #27, #29, then the rest of M4 |

`docs/verification/M2-accounts-and-data.md` stays as it is, because it records what was true then. So do the pictures in `docs/images`: none shows the story list.

## Risks / Trade-offs

- [The S paths have no spare points] → The fixed list of 27 results fails on any slip.
- [A lost payment can still score well, such as `BAA` with 74, because the score is an average] → The rank is capped, the debrief says why, and the lesson says that the money is gone.
- [The leaderboard sorts by score, so a capped B with 75 can stand above an A run finished later with 75] → Accepted; the score does not change.
- [The validator cannot see technical or continuity mistakes] → A temporary script lists names, addresses, times and money per branch, and the user reads all 13 turns.
- [Lessons must name everything left open within 29 words] → Use the short names "login", "rule" and "payment" everywhere.
- [Techniques are approximate, see section 2] → Accepted; the technique list is not part of this change.
- [Offline play can now earn 180 points instead of 90, and Explorer, The boss and Legend frame become easier] → Accepted; this follows the current specs.
