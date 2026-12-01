# Policy export

A business folder is the one source of truth for what each seat may do. A policy engine on a tool gateway is where that is best enforced at scale, outside the agent's code. This adapter carries one to the other.

```
python3 bdlc_policy.py table <folder> > policy-table.json
python3 bdlc_policy.py cedar <folder> > policy.cedar
```

## The table

One row per seat and action, with the effect at the seat's current level, the reasons, the closed zones, the stopped seats, and the head of the decision record at the time. The default is deny.

| Effect | Meaning |
|---|---|
| `allow` | The seat may proceed |
| `allow_with_approval` | Only with a named person's approval of this exact content |
| `workspace_only` | Output to the seat's workspace; nothing is acted on |
| `person` | A person does this |
| `deny` | Refused |

The table is plain JSON, so any engine can load it: Cedar, OPA, or a gateway's own rule format.

## Cedar

The `cedar` rendering is an illustration. Gateways generate their schema from their own tool manifest, so entity types (`Seat`), action names and context attributes (`approved_content_hash`, `content_hash`, `zone`) must be adapted to yours. Where the catalogue entry names a `tool`, that name is used as the action.

## Keeping it current

A level is earned and lost over time, so the export is regenerated: after every promotion, demotion, stop, or change to a catalogue or to the boundaries. Regenerate, load, and record the head hash the engine is running against. The evidence that decides a promotion (counts, the confidence bound, shadow runs, outcomes) stays in the business folder, which reads what happened from the gateway's log through `log`.
