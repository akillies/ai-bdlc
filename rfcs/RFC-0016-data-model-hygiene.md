# RFC-0016: Data model hygiene

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** kit/domains/core.json; kit/schemas/; spec/spec.md §3, §9; kit/bdlc.py

## Problem

A review of the kit as a data system found the foundations sound and several conventions missing. In place: a root ontology of 48 kinds mapped to open vocabularies (schema.org, the W3C Organization, PROV, SKOS, ODRL and SOSA vocabularies), a schema for every file, an append-only record with a declared list of entry types, versioned documents, UTC time, and a data dictionary command. Missing:

1. **Identifiers are local.** Record entries are numbered within one folder, and clients, items and goals are short names. Two units' records cannot be merged without collisions.
2. **Money has no currency.** Amounts are numbers in "the business's currency", stated nowhere.
3. **Time has no zone marker.** Timestamps are UTC by convention and do not say so. A date a person signs is their local date, while a date typed as a limit (an absence's end, an emergency's end, the day an advantage is expected to erode) is read as midnight UTC, which on the Pacific coast is the afternoon before. One rule is needed for all of them.
4. **Entry types are declared by name only.** Each type has a description and no schema for its fields.
5. **Files have no envelope.** AI-SDLC's resources carry an API version, a kind and metadata. These files are bare, with one version marker for the whole folder.
6. **Personal data is flagged by kind and nothing acts on the flag.** There is no retention period, no erasure procedure that respects the hash chain, and no rule on what a seat may read by class.
7. **References are checked in places.** Effort must name a listed item. A forecast, an experiment's goal and a signal's persona are not checked against what they name.
8. **No flat export.** The record leaves the folder only in AI-SDLC's audit format.

## Proposal

1. Give the folder a stable identifier at creation, and form global identifiers from it: `<folder>:<kind>:<local id>`. Record identifiers gain the folder prefix on export.
2. State the currency once, in the folder marker, in ISO 4217. Every amount is in it unless it says otherwise.
3. Write timestamps with an explicit `Z`. Read both forms.
4. Add a field schema for each entry type and validate on write.
5. Add `apiVersion` and `kind` to each governed file, following AI-SDLC's form, with `migrate` adding them to existing folders.
6. Act on the personal-data flag: a retention period per kind in policy, an erasure procedure that replaces content with a tombstone and keeps the chain verifiable, and a boundary rule by class.
7. Check every reference at write time and report dangling ones in `validate`.
8. Add `export` to write the record and the governed files as flat tables with the data dictionary alongside.

## Alternatives considered

Leave conventions to adopters. Set aside: each would choose differently, and records from two firms or two units could not be compared, which the field evidence in RFC-0012 depends on.

## Effect on conformance

Adds requirements under §3 and §9. Items 1, 3 and 5 change file formats and need a migration step.

## Effect on AI-SDLC parity

Items 1 and 5 bring the two frameworks' resources into the same form, which makes joining their records (bridge §5) direct.

## Evidence

The declared list of entry types was added with a check on write, and that check immediately found two types the kit wrote that had not been listed.
