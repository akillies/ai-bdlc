# Accountability and continuity

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

> Not legal advice. This section describes good practice in general terms. Duties under employment, privacy and other law differ by country and change. Confirm what applies to you with qualified advisers.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. Accountability map

1. A conforming business MUST keep an accountability map naming, for every agent seat, every evaluation set and the Compass: the accountable person, a named deputy, and the legal entity that bears responsibility for the seat's actions.
2. The map MUST state that responsibility for an agent's actions rests with the business and its accountable people. Use of a vendor's model or platform does not transfer that responsibility.
3. An accountable person MUST hold the authority that goes with the name: to set the seat's scope within policy, to pause it at any time, and to decline to answer for a seat whose volume they cannot oversee. The business MUST state how it stands behind people who approve in good faith.
4. The business SHOULD record which insurance policies (for example professional indemnity and cyber) cover agent-assisted work, and any exclusions.
5. The decision record may be disclosable in legal proceedings and regulatory inquiries. Retention and content rules MUST be set with that in mind.
6. **Conformance is not compliance.** A conformance level describes how a business uses this framework. It is not a statement of compliance with any law, regulation or standard.

## 2. When people change

1. If an accountable person leaves or is unavailable, their deputy MUST assume the role, or the affected seats MUST pause.
2. An agent seat with no accountable person and no deputy MUST stop.
3. An evaluation set with no owner and no deputy MUST NOT support a promotion, and seats relying on it are sampled more heavily until an owner is named.
4. The Compass MUST have at least two people able to approve it, or a named successor process. A solo operator names one outside person for this and for the stop (see [scale.md](scale.md) §2).

## 3. When models or tools change

1. A material change to a seat's model, tool, prompt or playbook MUST reduce the seat to Level 1 in affected categories until its evaluation sets and a shadow run pass again (see [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md) §4). A change is material if it replaces the model or its version, alters what the seat may do or read, or changes a playbook's steps or standard.
2. Passing restores the level the seat held before the change. Its counts for the next promotion restart.
3. Every agent action in the decision record MUST carry the model and version the provider reports. When that value changes without notice, or cannot be read, the change is treated as material from the moment it is detected, and the accountable person MUST review the seat's actions since the last confirmed version.
4. A planned change SHOULD be evaluated before it serves live work.
5. Thresholds measured in counts or days apply within one model version. A trust record earned on one version carries over only as evidence for the shadow run, not as autonomy.

## 4. When the business changes hands

1. **Sale or merger:** the company memory, playbooks and decision record MAY transfer with the business, subject to client consent and data-protection law. Client-confidential and personal data MUST be reviewed before transfer. Trust records MUST reset to the shadow-run level for every seat whose accountable person or model changes.
2. **Merging two businesses:** the two Compasses are reconciled as a new version approved by the new accountable owners; until then each continues to govern its own line.
3. **Wind-up:** the business MUST either transfer or erase client and personal data according to its retention rules and contracts, and record the outcome.

## 5. Owner-absence test

Informative. A useful measure of how far a business has moved from owner-dependent to system-run: if the owner were unavailable for 30 days, which work would continue safely, which would pause correctly, and which would fail? Running this as a tabletop exercise once a year shows where know-how still lives only in one person's head.
