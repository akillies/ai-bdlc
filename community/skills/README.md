# Shared skills

Skills that are the same for every role, published so that others can copy them. Proposed in [RFC-0028](../../rfcs/RFC-0028-shared-skills-and-output-load.md), which is a draft.

Nothing here is normative, and nothing here does anything by being here. A skill takes effect only when a person copies its entry into a role pack and that pack is approved as it stands (R-ROL-8).

Each skill has a folder with two files:

- `SKILL.md`, the skill in prose, which can also be pasted as is into an assistant's instructions.
- `role-pack-entry.json`, the same skill as an entry for a role pack's `skills` list.

| Skill | What it does | Status |
|---|---|---|
| [dimmer](dimmer/SKILL.md) | Shapes what a seat says to a person by the hour of that person's day: fewer words, shorter sentences and fewer choices as the day goes on, with every fact, figure and warning kept exact | Experimental, 0.1 |

To put one in a role's briefcase, run `bdlc.py briefcase <folder> --role <role> --suggest` to see what is on offer, then `--add <skill> --by "Your Name"`, and approve the pack.

To add one, open a pull request with the folder and a line in this table. Say what it does, what it needs, and what would show it was a mistake.
