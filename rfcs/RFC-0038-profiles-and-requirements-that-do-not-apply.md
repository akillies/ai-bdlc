# RFC-0038: Profiles, and requirements that do not apply

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §1.3, §14.1, §14.2, §15; spec/glossary.md (Profile, Not applicable, Protected requirement); kit/schemas (a new profile.schema.json); kit/core/extend.py, adoption.py, statement.py; conformance/requirements.json; conformance/README.md
- **Extends:** §15 (the reserved name `profile` in the folder mark, R-EXT-1), §14.2 (adoption levels, R-ADO-1), R-PPL-6. Related: RFC-0008 (conformance depth), RFC-0015 (which uses the word profile for operation by many people), RFC-0039 (bands on decision rights)

## Problem

Conformance assumes that every requirement applies to every organization. The specification has one general exception. Each requirement in `conformance/requirements.json` states when it applies, and the only condition in use is `more_than_one_line`, which governs R-ROL-6 and R-ROL-7. Every other core requirement is marked `always`.

Some organizations have requirements that cannot apply to them. Three cases show it.

An organization of one person. R-PPL-1 requires that everyone whose work a seat touches is told which seats operate. R-PPL-2 requires that the business tells its people how it intends to treat the roles the change affects. R-PPL-6 holds the business below adoption level 2 until a listed person has attested to each duty in §12. A sole operator therefore attests to having informed a staff that does not exist. The attestation is true and says nothing.

An organization that sells nothing. Adoption level 4 asks for measured return on every seat that spends (Table 8), and §9.3 records outcomes under one attribution key from first signal to money received. A charity funded by grants has seats whose work produces no money received. The specification has met this case once already: R-ADO-1 gained a second way to leave Stage 0, a written commitment from an outside party, for a business that does not sell its work. That fix was made inside one requirement. The same case will recur in others, and each fix would be made by hand.

A public body. It may need more than the core asks, for example a written source of authority on every decision row. It has no way to state that its kind of organization carries those additions.

An organization in one of these positions has two choices today. It fails the requirement and is reported below a level it has otherwise met, or a person records an attestation that carries no information. Neither tells a reader of the conformance statement what is true.

The folder mark already reserves the name `profile`, and no requirement reads it (§15).

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### Definitions

- **Profile.** A file of data that names a kind of organization and states, for that kind, which requirements are set aside and why, and which requirements are added.
- **Not applicable.** The state of a requirement that a profile or a recorded decision has set aside for one business folder. It is a third reported state, beside met and not met.
- **Protected requirement.** A requirement that no profile and no decision can set aside.
- **Condition.** The fact about the organization that makes a requirement not apply to it, stated so that an implementation can check it or a person can attest to it.

This proposal concerns the conformance of a business (§14.2). The conformance of an implementation (§14.1) is unchanged in kind: an implementation still passes every test, and it gains the tests named below.

This proposal defines the mechanism and one profile, for an organization of one person. The other two cases in the Problem section show that the need is wider. A profile for an organization that sells nothing, and one for a public body, are each a separate proposal, and each SHOULD come from an adopter of that kind.

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-PRF-1 | A profile MUST be data and MUST NOT carry code. It MUST state an id, a version, the kind of organization in a sentence, and a list of the requirements it sets aside. Each entry in that list MUST name the requirement, the reason, and the condition under which the requirement does not apply. A profile MUST validate against its schema before it is read. | T | `validate` fails a profile with an entry that has no reason or no condition, and a profile that names a requirement the specification does not have | §15; `profile.schema.json` |
| R-PRF-2 | A business folder MAY name one profile in its mark, by id alone or with a version. The profile MUST be declared by the person the role map names to decide, and the record MUST say so. An implementation that does not have the named profile, or has it at a different major version, MUST refuse to act on the folder and MUST name the profile. A folder that names no profile is read as before. | T | Fixture: a folder naming a profile the implementation lacks is refused with the profile's name; a declaration by anyone other than the decider is refused | §15, R-EXT-1; `extend.py` |
| R-PRF-3 | A requirement MUST be treated as not applicable to a folder only where the declared profile sets it aside, or where the person the role map names to decide has recorded a decision that names the requirement, the reason and the condition. A seat, a module, a pack and the absence of data MUST NOT make a requirement not applicable. A decision of this kind MUST carry a review date (suggested 12 months), lapses as R-PRF-5 states, and is reversed only by a later entry from the decider. | T | Fixture: an entry from a seat or from a listed person who is not the decider is refused; a decision with no reason is refused; with neither a profile nor a decision, every requirement is reported as met or not met | §14.2; `adoption.py` |
| R-PRF-4 | A protected requirement MUST NOT be set aside. An implementation MUST reject a profile that names one and MUST refuse a decision that names one. The protected requirements are listed below and MUST be published as data. | T | `validate` fails a profile that sets aside R-REC-1; a decision to set aside R-AUT-10 is refused and the refusal is recorded | §14.2; `requirements.json` |
| R-PRF-5 | Where a condition is one an implementation can check, the implementation MUST check it each time it reports conformance, and the requirement MUST apply again from the first report in which the condition no longer holds. Where a condition cannot be checked, it MUST rest on the decider's attestation with a review date (suggested 12 months), and the requirement MUST apply again once that date has passed without a new attestation. | T | Fixture: a folder that sets aside R-PPL-1 on the condition that one person is listed has the requirement applied again when a second person is added; an attested condition past its review date is reported as lapsed | §14.2, §12 |
| R-PRF-6 | A report of conformance and a conformance statement MUST list every requirement that is not applicable, with its id, its reason, its condition, and its source (the profile and version, or the entry of the decision). A requirement that is not applicable MUST NOT be counted as met and MUST NOT be left out. An adoption level reached with any requirement set aside MUST be reported with the count of them beside the level, stating how many rest on the profile and how many on a decision. | T | Fixture: `conformance` and `statement` on a folder with two requirements set aside show both, with reasons, and report the level as reached "with 2 requirements not applicable", and say how many rest on the profile and how many on a decision | §14.2; `adoption.py`, `statement.py` |
| R-PRF-7 | A profile MAY add to what a business must meet in three ways: it MAY require that a named module is declared, it MAY raise a SHOULD of this specification to a MUST, and it MAY state a figure stricter than the suggested one. A profile MUST NOT state a looser figure (R-AUT-14), MUST NOT lower a MUST to a SHOULD, and MUST NOT change what a protected requirement asks. | T | `validate` fails a profile that sets an approval period longer than the specification's; a folder under a profile that requires a module it has not declared is reported as not conforming to the profile | §15, R-AUT-14, R-EXT-2 |
| R-PRF-8 | A change of profile, a change to a later version of the same profile, and the removal of a profile MUST each be made by the decider and recorded. A requirement that the earlier profile set aside and the later one does not MUST apply from that entry. A later version that sets aside more than the earlier one MUST NOT take effect until the decider has accepted it. | T | Fixture: after a profile is removed, the requirements it set aside are reported as met or not met; a new version that sets aside one more requirement changes nothing until the decider records acceptance | §15, R-RES-2 |

### Protected requirements

Three groups protect what the rest of the specification depends on: the record, the gate's refusals, and the naming of a person who answers. A fourth protects people. The list is by identifier, so that a later requirement is protected only by a change to the list.

| Group | Requirements | Why they hold for every organization |
|---|---|---|
| The record | R-REC-1 to R-REC-9 | Every other requirement is checked against the record. A record that may be incomplete supports no claim, including the claim that a requirement was set aside |
| The gate and its refusals | R-AUT-1 to R-AUT-16, R-ROL-4, R-ROL-5, R-CTX-1, R-CTX-4, R-MET-1, R-MET-4, R-INT-1, R-INT-2, R-EXT-1, R-EXT-2 | These state what a seat is refused. The size or kind of an organization does not change what a seat must be refused |
| Named accountability | R-ROL-1, R-ROL-2, R-RES-1 to R-RES-3, R-DEC-1 to R-DEC-3, R-PPL-6 | A seat always answers to a listed person, and an approval always names one. An organization of one person still has that person |
| Duties to a person | R-PPL-3, R-PPL-4, R-PPL-5 | These protect a person from a use of the record or of their knowledge. They bind wherever such a person exists |

R-AUT-12 is protected and already carries its own provision for a business with one person, so no profile needs to touch it. The requirements of this proposal, R-PRF-1 to R-PRF-8, are protected as well.

R-PPL-1 and R-PPL-2 are outside the protected list on purpose, and only narrowly. They protect people, so a profile or a decision MAY set either aside only on a condition that shows the protected group is empty: the role map lists one person, and that person attests that no seat touches the work of anyone else. Under R-PRF-5 the requirement applies again when a second person is listed. R-PPL-6 then asks for an attestation to each duty that still applies, and the report lists the two that do not.

### What a profile looks like

A profile is one JSON file kept with the implementation, as packs are. A business MAY write its own, and it is then read like any other governed file: it takes effect as approved by the decider. The example is illustrative.

```json
{
  "profile": "sole-operator",
  "version": "1.0",
  "kind": "An organization in which one person does and decides everything",
  "sets_aside": [
    {
      "requirement": "R-PPL-1",
      "reason": "There is no person other than the operator whose work a seat touches",
      "condition": "one_listed_person"
    },
    {
      "requirement": "R-PPL-2",
      "reason": "There are no roles held by anyone other than the operator",
      "condition": "one_listed_person"
    }
  ],
  "adds": {
    "modules": [],
    "raised_to_must": [],
    "figures": {}
  }
}
```

The folder mark names it: `"profile": {"id": "sole-operator", "version": "1.0"}`.

The values of `condition` extend the vocabulary that `applies_when` already has in `conformance/requirements.json`. `one_listed_person` and `more_than_one_line` are conditions an implementation can check. A condition such as "the organization sells nothing" cannot be checked from the folder and is carried by an attestation under R-PRF-5.

### How a report reads

```
Conformance level 2: Record (with 2 requirements not applicable: 2 by profile, 0 by decision)
  not applicable: R-PPL-1. There is no person other than the operator whose work a seat touches.
                  Condition: one listed person (holds). Source: profile sole-operator 1.0
  not applicable: R-PPL-2. There are no roles held by anyone other than the operator.
                  Condition: one listed person (holds). Source: profile sole-operator 1.0
```

### Glossary

Add **Profile**: "Data that names a kind of organization, the requirements set aside for that kind with the reason for each, and the requirements added for it."

Add **Not applicable**: "The reported state of a requirement that a profile or a recorded decision of the decider has set aside for a business. It is never counted as met."

Add **Protected requirement**: "A requirement that cannot be set aside for any organization."

## Alternatives considered

- **Make no change.** Set aside: an organization either fails a requirement that cannot apply to it or records an attestation with no content, and a reader of its statement cannot tell which requirements were real for it.
- **Fix each requirement as the case arises, as R-ADO-1 was fixed.** Set aside as the only method: it works for one requirement at a time, it needs a change to the specification for each kind of organization, and it leaves the organization waiting for that change.
- **Let any listed person mark a requirement not applicable.** Set aside: the decision changes what the whole business is held to. R-EXT-1 gives the declaration of a module to the decider for the same reason.
- **Leave a requirement that does not apply out of the report.** Set aside: an omission cannot be told apart from a requirement that was never checked. Management system standards take the same position. ISO/IEC 27001 requires a statement of applicability that lists each control and justifies each exclusion.
- **Count a requirement that is not applicable as met.** Set aside: two businesses at the same level would then have met different things, and the statement would hide it.
- **Let a module set a requirement aside.** Set aside: a module is code, and R-EXT-2 already bars a module from making the gate less cautious. A profile is data that a person can read in full before declaring it.
- **Allow every requirement to be set aside with a reason.** Set aside: a reason can be written for anything. The protected list is the part of the specification that a reason does not reach.

## Effect on conformance

Adds R-PRF-1 to R-PRF-8, all tested. An implementation at Full gains their tests. Each entry in `conformance/requirements.json` gains a statement of whether it is protected.

Table 8 is unchanged. An adoption level is reported with the count of requirements that are not applicable, so a level reached under a profile reads differently from the same level reached with none.

A business that names no profile and records no decision of this kind is unaffected. A folder whose mark already carries a value under `profile` is affected: the name was reserved and kept as written, and after this change it is read. Such a folder is refused until the value names a profile the implementation has, or is removed by the decider.

## Effect on AI-SDLC parity

None. The proposal concerns how a business reports its own conformance and does not touch `spec/ai-sdlc-bridge.md`. If AI-SDLC later defines profiles of its own, the two SHOULD use one shape for the file, and that would be a matching proposal there.

## Evidence

This proposal comes from design and from the reserved name in the folder mark. It does not come from measured use. No adopter has yet reported a requirement that it had to fail or attest to without content, and the three cases in the Problem section are read from the text of the specification. None was reported from the field.

Three things in the specification as it stands support the design. First, `applies_when` already allows a requirement to apply on a condition, and one condition is in use. Second, R-ADO-1 was changed for an organization that does not sell its work, which shows that the case is real for at least one requirement. Third, R-AUT-12 carries its own provision for a business with one person. Each is a local answer to the general question this proposal addresses. The line pack for non-profit organizations in `kit/domains/nonprofit.json` shows that the kit already expects organizations of that kind.

The protected list follows one rule. A requirement is protected where it states what a seat is refused, what the record keeps, or which person answers. A requirement is open to being set aside only where it presumes a fact about the organization that may be absent: other people, more than one line, or work that is sold. The list applies that rule to the requirements as they stand, and a new requirement states which side of the rule it falls on when it is proposed.

**What would show this was a mistake.** If most folders that declare a profile also record further decisions to set requirements aside, the profiles do not describe real kinds of organization and the mechanism is being used as a general waiver. If requirements are set aside mostly on attested conditions and few on checked ones, R-PRF-5 gives less assurance than intended. If readers of conformance statements treat "level 2 with requirements not applicable" as plain level 2, the report is not doing its work and the level itself should change name when anything is set aside. If no organization declares a profile within a year of acceptance, the problem was smaller than it reads and the name can return to reserved.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

International Organization for Standardization & International Electrotechnical Commission. (2022). *Information security, cybersecurity and privacy protection: Information security management systems: Requirements* (ISO/IEC 27001:2022), clause 6.1.3. https://www.iso.org/standard/27001

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174
