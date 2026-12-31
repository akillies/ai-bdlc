# Running the scheduled checks

| Status | Version | Date |
|:--|:--|:--|
| Informative | 0.8 | 23 December 2026 |

Two commands are meant to run on a schedule and have none of their own: `watch` and `stop-test`. The kit contains no scheduler. Any system that can run a command at a set time will do, and a person answers what the commands report.

## What each command does

`watch` applies the automatic demotions, reports budget overruns and spend with no measured impact, flags lessons and ontology proposals that have waited too long, and prints whatever the loaded layers add. It writes one `watch` entry to the record. Run it at least once each working day.

`watch` also names each person who has an approval or a question waiting longer than `waiting_days_before_flag` in `policy.json` (2 days by default), with the count past the figure and the age of the oldest, as `WAITING NAME`. It works this out from the record and writes nothing for it, so the line repeats until the items are decided. The decider's `brief` shows the same line for everyone else's queue.

`watch` also reports a seat paused by repeated failure, as `PAUSED seat/category`, with the reason and the command that lifts it. The pause is described below.

`stop-test` checks that the gate refuses every seat when it is stopped, and records the result with the name of the person it was run for. The specification asks for it to be run on a schedule. Run it at least weekly. It does not prove that a harness calls the gate, so the same test should also be run through each harness in use.

`wiring` reads across the folder and lists what a person declared that nothing reaches. It writes nothing and exits 1 when it finds a fault. Run it before a seat goes live, and on the same schedule as `watch`, so a limit, a catalogue entry or a rule that stopped biting is seen. Its list of candidates to retire is for a person to read; nothing is removed by it.

## A pause after repeated failure

When a seat's allowed actions are reported failed (`done --outcome failed`, or the hook's `--done failed`) several times in a row in one category with no success between, the gate answers that seat's next requests in the category with `needs_approval` and says in its reason how many failed and which entry was last. The number is `failures_before_pause` in `policy.json`: from 2 to 20, 3 when it is absent or 0, and a value of 1 is read as 2 and reported by `validate`. A success counts as one between only where it has the standing of the failures: a report from the hook or from a listed person ends any run, and a report the seat made of itself ends only a run made wholly of its own reports, so a seat cannot reset the count by reporting its own successes. A pause is not a stop and not a demotion: the seat keeps its level, and a person may approve each request that waits. It is worked out from the record on each request and kept in no file of its own. If the seat or the hook reported a success that was not one, correct it with `done <folder> --id <gate entry> --outcome failed --by NAME`: your report is read in place of theirs and counts toward the pause.

The seat's accountable person sees the pause in `brief`, with the command that lifts it: `ack --id <last failed report> --by NAME`. Any listed person may run it, a seat may not, and where signed acts are required it is signed like any other act. After it, the count starts again from the next failure.

## Before a change to the rules

`python3 kit/bdlc.py replay FOLDER --replace policy.json=NEW.json` shows which past gate decisions a proposed change to a rule file would have altered, with those that would loosen first. Run it before approving the change. It writes nothing. It holds the folder's lock while it runs, so on a long record narrow it with `--since`, `--seat` or `--action`. [The kit guide](../../kit/README.md) states what it can and cannot tell you.

## Exit codes

| Command | Exit | Meaning |
|---|---|---|
| `watch` | 0 | It ran. Standard output holds either `nothing to do` or one finding on each line. Findings do not change the exit code, so the scheduler must send the output to a person |
| `watch` | 1 | The record failed its integrity check, or `policy.json` could not be read. The gate refuses every action until a person resolves it, and the message says which |
| `stop-test` | 0 | Every seat was refused as it should be |
| `stop-test` | 1 | A seat was not refused (`STOP TEST FAILED`), or the person named is not listed |

## Cron

```text
# Weekdays at 07:00: the daily check. Cron mails the output to the owner of the crontab, or to MAILTO.
0 7 * * 1-5 BDLC_ANCHOR=/srv/anchor/business.anchor python3 /opt/ai-bdlc/kit/bdlc.py watch /srv/business

# Mondays at 07:15: the weekly stop test, run for a listed person
15 7 * * 1 BDLC_ANCHOR=/srv/anchor/business.anchor python3 /opt/ai-bdlc/kit/bdlc.py stop-test /srv/business --by "Ada Rowe"
```

A finding printed by `watch` reaches a person only if the scheduler sends it. To tell each approver that work waits for them, run the [notify adapter](../../kit/adapters/notify/README.md) after `watch`. It hands one message to each person to a file or a program of the business's choosing, keeps what it has announced in a file outside the business folder, and writes nothing in the folder:

```text
5 7 * * 1-5 python3 /opt/ai-bdlc/kit/adapters/notify/bdlc_notify.py /srv/business --since /srv/notify/state.json --command "sh /srv/notify/send.sh"
```

Set `BDLC_ANCHOR` to the same path everywhere the tool runs, so that a scheduled write keeps the anchor current. The account the job runs under must be able to write the business folder and must not be a seat's account.

## Any other scheduler

Run the same command line as a job under a fixed account, at the same times, with these settings:

1. Run `python3 kit/bdlc.py watch FOLDER` from any directory, using the path to the kit and to the business folder.
2. Pass the environment variables the folder needs, at least `BDLC_ANCHOR` where an anchor is used.
3. Send standard output to a person, because a finding is printed and does not fail the job.
4. Treat a non-zero exit as an alert in its own right, and send standard error to the same person.
5. Do not run two `watch` jobs for one folder at the same moment. A second run waits for the record's lock, but it adds nothing.

Both commands read and write only the business folder and make no network request.
