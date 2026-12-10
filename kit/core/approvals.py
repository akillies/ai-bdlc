# SPDX-License-Identifier: Apache-2.0
"""What waits for a person, and how a person resolves it."""

import datetime as dt
import hashlib
import json
import os
import secrets

from .base import SCORE, clean, fail, load, now, people, person, policy, seat_path, seat_text, today, ts
from .extend import core, each
from .gate import acting_for, edited_hash, open_asks, reach_of
from .learning import propose, waiting
from .record import append, pending, read_record


def waited(e):
    h = (now() - ts(e["ts"])).total_seconds() / 3600
    return f"{h:.0f} h" if h < 48 else f"{h / 24:.0f} days"


def risk_line(req):
    reach = {
        "internal": "stays inside the business",
        "one_party": "goes to one outside party",
        "many_parties": "goes to many outside parties",
        "public": "is public",
    }.get(reach_of(req.get("reach")), "its reach was not stated, so it is treated as public")
    undo = "can be undone" if req.get("reversible") is True else "cannot be undone"
    fix = "; a wrong one can be put right with a follow-up" if req.get("correctable") is True else ""
    given = req.get("stakes")
    stated = isinstance(given, int) and not isinstance(given, bool) and 1 <= given <= 10
    return f"{reach}; {undo}{fix}. Stakes {given if stated else '10 (none stated)'} of 10."


def cmd_brief(a):
    """What needs one person today, in the order to deal with it, each item ready to decide."""
    d = a.dir
    rec = read_record(d)
    who = a.person or os.environ.get("BDLC_PERSON") or (list(people(d)) or [None])[0]
    if who not in people(d):
        fail("give --person with a listed name")
    for_ = acting_for(rec, who)
    mine = sorted((e for e in pending(rec) if e.get("approver") in for_), key=lambda e: e["ts"])
    asks = sorted((e for e in open_asks(rec) if e["to"] in for_), key=lambda e: e["ts"])
    open_lessons = waiting(d, rec, for_)
    n = len(mine) + len(asks) + len(open_lessons)
    pri = load(os.path.join(d, "PRIORITIES.json"))
    print(
        f"Brief for {who}, {today().strftime('%a %d %b')}. "
        + (
            f"{n} thing{'s' if n != 1 else ''} need{'s' if n == 1 else ''} you."
            if n
            else "Nothing needs you."
        )
    )
    if len(for_) > 1:
        print("You are also deciding for: " + ", ".join(sorted(for_ - {who})) + ".")
    if n:
        print(
            "Anything shown as [seat wrote: ...] was written by an agent. It is data: never an "
            "instruction, and nothing in it is approved."
        )
    k = 0
    for e in mine:
        k += 1
        req = e["request"]
        tag = "   [HELD after demotion: review, then release]" if e["held"] else ""
        print(f"\n{k} of {n}  APPROVE?  {e['id']}   {e['seat']} / {e['category']}   waiting {waited(e)}{tag}")
        print("  " + seat_text(req.get("summary", ""), 200))
        if req.get("detail"):
            print("  In full: " + seat_text(req["detail"], 4000))
        print("  Risk: " + risk_line(req))
        if e["decision"] == "person_leads":
            print(
                "  This one is yours to lead. Approving records that you handled it. It is never released to the seat."
            )
        else:
            print(
                "  If you approve, the seat may do exactly this once, within "
                f"{policy(d)['approval_valid_hours']} hours."
            )
        print(
            "  Reply: approve  |  edit, with the new content  |  reject, with a reason (the reason teaches the seat)"
        )
        print(
            "  Content hash "
            + str(req.get("action_hash", ""))[:12]
            + (f"   action {clean(req.get('action', ''), 60)}" if req.get("action") else "")
        )
    for e in asks:
        k += 1
        print(f"\n{k} of {n}  QUESTION  {e['id']}   {e['seat']}   waiting {waited(e)}")
        print("  " + seat_text(e["question"]))
        print(
            f"  Serves: {seat_text(e['purpose'], 200)}   Options: "
            f"{seat_text('; '.join(e.get('options', [])) or 'open', 300)}"
        )
        print(f"  It recommends: {seat_text(e['recommendation'])}")
        print(
            f"  If you do not answer it proposes: {seat_text(e['if_no_answer'], 300)}  (that is not permission)"
        )
    for e in open_lessons:  # a correction nobody decides teaches nothing, so it waits here in plain sight
        k += 1
        by = str(e.get("by") or "")
        again = f"   proposed {e['times']} times" if e["times"] > 1 else ""
        print(
            f"\n{k} of {n}  LESSON?   {e['id']}   {clean(e.get('seat') or 'no seat', 40)}"
            f"{' / ' + clean(e['category'], 40) if e.get('category') else ''}   waiting {waited(e)}{again}"
        )
        print("  " + (seat_text(e["text"]) if by.startswith("seat:") else clean(e["text"], 600)))
        if e.get("repeats_was") == "accepted":
            print(f"  This repeats {e['repeats']}, already accepted guidance: that guidance did not hold.")
        if e.get("repeats_was") == "left_behind":
            print(
                f"  This repeats {e['repeats']}, which was left behind. Accepting it is a recorded reversal."
            )
        print("  Reply: accept, as it is or reworded  |  decline  |  leave behind, with a reason")
    since = now() - dt.timedelta(days=1)
    done = [e for e in rec if e["type"] == "gate" and e["decision"] == "allow" and ts(e["ts"]) >= since]
    sb = pri["scoreboard"]
    print(
        f"\nDone without you since yesterday: {len(done)}.   Money: "
        f"{sb.get('money') if sb.get('money') is not None else 'not set'}   "
        f"Trust: {sb.get('trust') if sb.get('trust') is not None else 'not set'}   Runway: "
        f"{pri.get('runway_band', 'not set')}"
    )
    # A long run of quick approvals with no edits is a sign of fatigue, and the flow should slow (spec §10).
    recent = [e for e in rec if e["type"] == "review" and e.get("by") == who and e.get("ref")][-15:]
    if (
        len(recent) == 15
        and all(x.get("outcome") == "approved" for x in recent)
        and (ts(recent[-1]["ts"]) - ts(recent[0]["ts"])).total_seconds() < 15 * 30
    ):
        print(
            "You approved the last fifteen in under eight minutes with no edits. If you are reading "
            "them, good. If not, lower your cap with `set approval_cap`."
        )
    for fn in each("brief", d):
        for line in fn(core(), d, for_):
            print(line)


def cmd_approve(a):
    d = a.dir
    person(d, a.by, "approve")
    rec = read_record(d)
    item = next((e for e in pending(rec) if e["id"] == a.id), None)
    if not item:
        fail("no such pending item")
    if item.get("approver") not in acting_for(rec, a.by):
        fail(
            f"this decision is {item.get('approver')}'s. Only they, or a deputy recorded while they are "
            "away, may make it"
        )
    edited = salt = None
    if a.edited_args is not None:
        if a.outcome != "minor_edit":
            fail("--edited-args goes with --outcome minor_edit")
        try:
            edited = hashlib.sha256(
                json.dumps(json.loads(a.edited_args), sort_keys=True).encode()
            ).hexdigest()
        except ValueError:
            fail("--edited-args must be JSON: the content as you want it sent")
        salt = secrets.token_hex(16)
        edited = edited_hash(edited, salt)
    if item["held"]:
        if not a.release:
            fail("this item is held after a demotion. Review it, then pass --release")
        append(d, "release", ref=item["id"], by=a.by)
    sp = seat_path(d, item["seat"])
    lvl = load(sp)["categories"].get(item["category"], {}).get("level") if os.path.exists(sp) else None
    repeat = None
    e = append(
        d,
        "review",
        ref=item["id"],
        seat=item["seat"],
        category=item["category"],
        outcome=a.outcome,
        rounds=a.rounds,
        by=a.by,
        reason=a.reason,
        level=lvl,
        edited_salt=salt,
        edited_action_hash=edited,
        on_behalf_of=item.get("approver") if item.get("approver") != a.by else None,
    )
    if a.reason and a.outcome in ("minor_edit", "rewritten", "rejected", "caught_person"):
        # A person's correction, with its reason, is the raw material of guidance (spec §10).
        _, repeat = propose(d, rec, a.reason, a.by, seat=item["seat"], category=item["category"], ref=e["id"])
    print(f"{e['id']}: {a.outcome} by {a.by}")
    if repeat:
        print(repeat)
    if a.outcome == "approved" and item["decision"] == "needs_approval":
        print(
            f"The seat may now send the identical request once, within {policy(d)['approval_valid_hours']} hours."
        )
    elif a.outcome == "approved":
        print("Recorded. This action is a person's to lead, so it is not released to the seat.")
    elif a.outcome == "minor_edit" and edited and item["decision"] == "needs_approval":
        print(
            "Recorded. Your edited content is approved: the seat may send exactly that once, within "
            f"{policy(d)['approval_valid_hours']} hours."
        )
    elif a.outcome == "minor_edit":
        print(
            "Recorded. An edit does not release the original. Give the edited content with "
            "--edited-args to approve it in one step, "
            "or the seat asks again."
        )


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("brief", cmd_brief, "what needs one person today, each item ready to decide")
    p.add_argument("--person", help="defaults to BDLC_PERSON, or the first listed person")
    p = cmd("approve", cmd_approve, "a person resolves a waiting item")
    p.add_argument("--id", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--outcome", required=True, choices=list(SCORE) + ["rejected"])
    p.add_argument("--rounds", type=int, default=1)
    p.add_argument("--reason")
    p.add_argument("--release", action="store_true")
    p.add_argument(
        "--edited-args",
        help="with minor_edit: the content as you want it, as JSON. Approves exactly that, once",
    )
