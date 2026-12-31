# SPDX-License-Identifier: Apache-2.0
"""What waits for a person, and how a person resolves it."""

import datetime as dt
import hashlib
import json
import os
import secrets

from .base import (
    SCORE,
    clean,
    fail,
    load,
    load_seat,
    now,
    people,
    person,
    policy,
    read_json,
    seat_path,
    seat_text,
    seats,
    today,
    ts,
)
from .breaker import paused_now, say_paused
from .extend import core, each
from .gate import acting_for, edited_hash, open_asks, reach_of
from .learning import propose, say_mechanisms, waiting
from .outcomes import logs_to_read, say_logs
from .ranking import engineering_returns
from .record import append, levels_of, pending, read_record
from .rights import agreement, row_for, waiting_on
from .rightsparts import input_called_for, say_told, stamp, to_tell
from .selectors import wrong_action
from .verbatim import say_quotes
from .waitflag import say_stalled


def waited(e):
    h = (now() - ts(e["ts"])).total_seconds() / 3600
    return f"{h:.0f} h" if h < 48 else f"{h / 24:.0f} days"


def unapproved(d):
    """The founding documents nobody has approved yet. A brief that said nothing needed a person while
    these waited would be wrong on the first day."""
    out = []
    for name, file in (("the Compass", "COMPASS.json"), ("the boundaries", "BOUNDARIES.json")):
        path = os.path.join(d, file)
        if os.path.exists(path) and not (load(path).get("approval") or {}).get("approved_by"):
            out.append(name)
    return out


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


def returned_items(d, rec, pri, for_):
    """Returns from engineering that are shipped, stopped or ask a question, for the owner of the item
    (the person who sent it where the item names no listed owner), until that person acknowledges the return."""
    cleared = {e.get("ref") for e in rec if e["type"] == "acknowledged"}
    owners = {i["id"]: i.get("owner") for i in pri["items"]}
    names = set(people(d))
    out = []
    for r in engineering_returns(rec):
        if r["status"] not in ("shipped", "stopped", "needs_clarification", "waiting") or not r["item"]:
            continue
        # engineering_returns gives the latest return per key, which is the one whose id is acknowledged.
        owner = owners.get(r["item"])
        who = owner if owner in names else r["sent_by"]
        if who in for_ and r["id"] not in cleared:
            out.append(r)
    return sorted(out, key=lambda r: r["ts"])


def say_returned(returned, k, n, who):
    """Engineering handed something back: shown until the person acknowledges it."""
    for r in returned:
        k += 1
        what = {
            "shipped": "SHIPPED. Check it against what you asked for",
            "stopped": "STOPPED. Decide whether to park the item or send it again",
            "needs_clarification": "NEEDS AN ANSWER. Answer it on the item, then send it again",
            "waiting": "WAITING on something that has to happen first. The item is not stopped",
        }[r["status"]]
        print(f"\n{k} of {n}  FROM ENGINEERING  {r['id']}   item {r['item']}   key {r['attribution_key']}")
        print(f"  {what}.")
        if r.get("note"):
            print("  Engineering says: " + clean(r["note"], 300))
        print(f"  Reply: ack --id {r['id']} --by {who}  (clears it from your brief)")
    return k


def cmd_brief(a):
    """What needs one person today, in the order to deal with it, each item ready to decide."""
    d = a.dir
    rec = read_record(d)
    who = a.person or os.environ.get("BDLC_PERSON") or (list(people(d)) or [None])[0]
    if who not in people(d):
        fail("give --person with a listed name. Listed: " + (", ".join(people(d)) or "nobody"))
    for_ = acting_for(rec, who)
    mine = sorted((e for e in pending(rec) if e.get("approver") in for_), key=lambda e: e["ts"])
    asks = sorted((e for e in open_asks(rec) if e["to"] in for_), key=lambda e: e["ts"])
    open_lessons = waiting(d, rec, for_)
    to_agree = waiting_on(d, rec, for_, policy(d)["approval_valid_hours"])
    pri = load(os.path.join(d, "PRIORITIES.json"))
    returned = returned_items(d, rec, pri, for_)
    told = to_tell(rec, for_)
    paused = paused_now(rec, policy(d), seats(d), for_)
    logs = logs_to_read(d, rec, seats(d), for_)
    n = (
        len(logs)
        + len(mine)
        + len(asks)
        + len(open_lessons)
        + len(to_agree)
        + len(returned)
        + len(told)
        + len(paused)
    )
    docs = unapproved(d)
    print(
        f"Brief for {who}, {today().strftime('%a %d %b')}. "
        + (
            f"{n} thing{'s' if n != 1 else ''} need{'s' if n == 1 else ''} you."
            if n
            else "No request waits for you."
            if docs
            else "Nothing needs you."
        )
    )
    if docs:
        print(
            "Still to approve: " + ", ".join(docs) + ". Read each with `get`, approve with `sign`. "
            "`conformance` lists what else setup asks for."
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
        asked = input_called_for(d, e["category"])
        if asked:  # the decision rights name people whose input this kind of decision calls for
            print("  The decision rights call for input from: " + ", ".join(asked) + ".")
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
    for e in to_agree:  # the decision rights name this person as one who must agree
        k += 1
        req = e["request"]
        print(f"\n{k} of {n}  AGREE?    {e['id']}   {e['seat']} / {e['category']}   waiting {waited(e)}")
        print("  " + seat_text(req.get("summary", ""), 200))
        if req.get("detail"):
            print("  In full: " + seat_text(req["detail"], 4000))
        print("  Risk: " + risk_line(req))
        print(
            f"  {e.get('approver')} decides this. It is released only when they approve and you agree. "
            "Reply: agree  |  object, with a reason (an objection stops it)"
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
        say_quotes(d, e, "  ")
        if e.get("repeats_was") == "accepted":
            print(f"  This repeats {e['repeats']}, already accepted guidance: that guidance did not hold.")
            say_mechanisms(d, rec, e["repeats"], "  ")
        if e.get("repeats_was") == "left_behind":
            print(
                f"  This repeats {e['repeats']}, which was left behind. Accepting it is a recorded reversal."
            )
        print("  Reply: accept, as it is or reworded  |  decline  |  leave behind, with a reason")
    k = say_paused(paused, k, n, who)
    k = say_logs(rec, logs, k, n, who)
    k = say_returned(returned, k, n, who)
    k = say_told(rec, for_, who, k, n)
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
    say_stalled(d, rec, policy(d), who)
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
            edited = hashlib.sha256(json.dumps(read_json(a.edited_args), sort_keys=True).encode()).hexdigest()
        except ValueError:
            fail("--edited-args must be JSON: the content as you want it sent")
        wrong = wrong_action(d, dict(item["request"], detail=a.edited_args))
        if wrong:  # nothing the seat could send would match the edit, so it would approve nothing
            fail(f"the edit is not approved and nothing is recorded, since {wrong}")
        salt = secrets.token_hex(16)
        edited = edited_hash(edited, salt)
    if item["held"]:
        if not a.release:
            fail("this item is held after a demotion. Review it, then pass --release")
        append(d, "release", ref=item["id"], by=a.by)
    sp = seat_path(d, item["seat"])
    lvl = levels_of(rec, load_seat(d, item["seat"])).get(item["category"]) if os.path.exists(sp) else None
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
        **stamp(d, item["category"]),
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


def cmd_agree(a):
    """A person the decision rights name as one who must agree answers one exact request. The request
    is released to the seat only when the person who decides has approved it and everyone named has
    agreed. One objection stops it."""
    d = a.dir
    person(d, a.by, "agree to a request")
    rec = read_record(d)
    item = next((e for e in rec if e["type"] == "gate" and e["id"] == a.id), None)
    if not item or item.get("decision") != "needs_approval":
        fail("no such request waiting on a person")
    row = row_for(d, item.get("category")) or {}
    mine = [n for n in row.get("must_agree", []) if n in acting_for(rec, a.by)]
    if not mine:
        fail(
            f"the decision rights do not name {a.by} as one who must agree to '{item.get('category')}'. "
            "`rights` shows the table in force"
        )
    waiting, objection = agreement(d, rec, item)
    if objection:
        fail(f"this request was stopped by {objection.get('by')} ({objection['id']}). The seat asks again")
    name = next((n for n in mine if n in waiting), None)
    if not name:
        fail("already answered")
    if a.object and not a.reason:
        fail("an objection needs --reason: the person who decides and the seat are told why")
    e = append(
        d,
        "agreement",
        ref=item["id"],
        seat=item["seat"],
        category=item["category"],
        outcome="objected" if a.object else "agreed",
        by=a.by,
        reason=a.reason,
        on_behalf_of=name if name != a.by else None,
    )
    print(f"{e['id']}: {'objected to' if a.object else 'agreed'} by {a.by}")
    left = [n for n in waiting if n != name]
    if a.object:
        print("This request is stopped. The seat may ask again with different content.")
    elif left:
        print("Still waiting for the agreement of " + ", ".join(left) + ".")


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
    p = cmd(
        "agree", cmd_agree, "agree to one request, or object to it, as the decision rights require of you"
    )
    p.add_argument("id", help="the request's id, as the brief shows it")
    p.add_argument("--by", required=True)
    p.add_argument("--object", action="store_true", help="stop this request")
    p.add_argument("--reason")
