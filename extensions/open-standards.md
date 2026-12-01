# Open standards and the root ontology

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. A business is not the first of its kind. Its industry, its roles, its processes and the things it keeps records about have been classified for decades. AI-BDLC starts from those classifications and adapts, so that a new business folder arrives with a working vocabulary and its records can be exchanged with other systems.

## How it works

1. **The root ontology loads first.** `kit/domains/core.json` names the kinds of thing every business knows about (business, Compass, function, role, person, seat, model, client, offer, deal, order, commitment, invoice, work item, task category, routine, playbook, evaluation set, decision, fact, signal, pattern, outcome, incident, checkpoint, handoff) and how they relate.
2. **Packs load next, in layers.** A common pack carries the roles every business has. Then one line pack loads for each line of the business (services, physical product, software on subscription, field service, or a pack the business wrote), adding the roles, routines, task categories, handoff contracts and kinds that line usually has, tagged with classification codes. A pack only adds what is missing, so a line can be added to a running business.
3. **The business adapts it.** Everything preloaded has the status `preloaded`. A person approves, renames, retires or adds to it. A seat may propose a kind and may never approve one (`bdlc.py ontology`). Each decision is written to the decision record with who made it and when, and a retired kind can name its replacement.

## Mappings say how near, never "the same"

Each kind is mapped to open vocabularies using the SKOS mapping relations: exact, close, broad or related. A seat, for example, is a close match to a post in the W3C Organization Ontology: a position with duties and a line of accountability. The model running in the seat is the software agent, and is a separate kind, because the model can change while the seat stays. Where no term fits, the kind carries no mapping. A deal in progress has none; a signed order is a close match to `schema:Order`.

Relations between kinds are mapped to properties where one exists (`org:reportsTo`, `prov:wasDerivedFrom`, `schema:customer`).

## The standards used

| Layer | Standard | Used for | Where |
|---|---|---|---|
| Things and relations | [schema.org](https://schema.org/) | Organisation, person, offer, order, invoice, product, how-to | Mappings in the root ontology |
| Organisation structure | [W3C Organization Ontology](https://www.w3.org/TR/vocab-org/) | Units, roles, posts, reporting lines | Business, function, role, seat |
| Provenance | [W3C PROV-O](https://www.w3.org/TR/prov-o/) | Entity, activity, agent and plan | Decision, fact, outcome, model, the decision record |
| Mapping and taxonomies | [W3C SKOS](https://www.w3.org/TR/skos-reference/) | Mapping relations; broader and narrower terms; preferred and alternative labels | Every mapping; task categories |
| Permissions and duties | [W3C ODRL](https://www.w3.org/TR/odrl-model/) | Duties and constraints | Commitment, checkpoint (related matches) |
| Observations | [W3C SOSA](https://www.w3.org/TR/vocab-ssn/) | An observation with its source and time | Signal |
| Linked data form | JSON-LD | Publishing the ontology with full identifiers | The `vocabularies` block is its starting context |
| Dates and times | ISO 8601 | Every time in the record | The decision record |
| Telemetry | OpenTelemetry generative-AI conventions | Agent activity, with the convention version pinned | [provenance-and-memory](provenance-and-memory.md) §2 |
| Records management | ISO 15489 | Retention, authenticity and disposal of records | The decision record and company memory |
| Privacy vocabulary | W3C Data Privacy Vocabulary | Naming data classes and purposes | Data classes, for adopters who exchange them |
| Industry | NAICS, ISIC | What kind of business this is | `industry` in `ONTOLOGY.json`, set by the domain pack |
| Occupations and skills | O*NET-SOC; ESCO and ISCO, and national schemes such as NOC | What each role is | `occupation` on each role in the role map |
| Processes | APQC Process Classification Framework | What each function does, in a shared numbering | `process` on each role in the role map |
| Products and services | UNSPSC, GS1 identifiers | What is bought and sold | Named for adopters; not populated in the packs |
| Finance | XBRL, ISO 20022, UBL; FIBO for regulated financial firms | Reporting, payments, invoices | Named for adopters; not populated in the packs |
| Organisation identity | Legal Entity Identifier | Identifying a business to others | Named for adopters |

## Codes, releases and terms of use

1. The packs carry short reference codes only, with the release each was written against (`standards` in each pack). They are a starting point. Check every code against the current release before relying on it. Where no code fits a role well, the field is left empty.
2. O*NET-SOC is a United States scheme. A business elsewhere SHOULD add its national code beside it.
3. The APQC numbers in the packs are top-level categories of the cross-industry framework, which is too coarse for process work and enough to orient a new folder.
4. Each standard has its own terms. Several of these are licensed frameworks and not open standards in the strict sense, among them the APQC framework, UNSPSC code lists and GS1 identifiers, and some published by standards bodies carry copyright terms. Read the terms of each before embedding more than a reference code or redistributing any part of it. Give attribution where a licence asks for it.

## What is not there yet

Persistent identifiers for each kind, a published JSON-LD context, versioned releases of the ontology, labels in more than one language, and export of the decision record as PROV. Proposals for each are welcome ([CONTRIBUTING](../CONTRIBUTING.md)).

## Adding a domain

A domain pack is one JSON file: industry codes, roles with their occupation and process codes, routines, task categories with suggested fixed-rule checks and must-never-fail errors, handoff contracts, and any kinds beyond the root. Packs for other sectors are welcome. A pack for a regulated sector should arrive with its regulatory overlay ([regulated](regulated.md)).

Ontologies kept in OWL or SKOS can be maintained in any standard editor, such as Protégé, and exported to the JSON form the kit reads.
