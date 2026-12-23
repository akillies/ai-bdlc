# Auto Ontology adapter

Brings business terms drafted by [NVIDIA Auto Ontology](https://github.com/NVIDIA/auto-ontology) into a business folder as proposed kinds. Auto Ontology reads a company's databases and drafts a term for each thing the tables describe. This adapter reads the file it exports and proposes one kind for each term. A listed person approves each kind, as with any other proposal.

It is independent of the Auto Ontology project: it reads a file in a format that project publishes and changes nothing in it. The format was read from Auto Ontology's main branch at commit a460529 (2026-12-22). That project is young and its export may change, so check the format against the version you run before relying on this.

```
python3 bdlc_ontology.py import <folder> --model export.json --by "Ada Rowe"
python3 bdlc_ontology.py drift <folder> --model export.json
```

[example-export.json](example-export.json) is a small made-up export, for a bookkeeping practice, to try the commands on.

## The export file

Use the native format (`auto_ontology`), which holds a `data_layer` and a `semantic_layer`. Auto Ontology writes it as YAML. The kit uses only the Python standard library, which reads JSON and does not read YAML, so the adapter takes the file in one of two ways:

- As YAML, where PyYAML is installed (`python3 -m pip install pyyaml`). The kit itself does not need it.
- As JSON. On a machine that has PyYAML, this converts a file:

```
python3 -c "import json, sys, yaml; json.dump(yaml.safe_load(sys.stdin), sys.stdout)" < export.yaml > export.json
```

Without PyYAML, a YAML file is refused with one sentence saying the same.

## What a term becomes

`import` writes through the kit's own `ontology propose --from`. Every kind arrives as `proposed`, with the name given to `--by` as the proposer and one entry in the record for each.

| In the export | On the kind |
|---|---|
| The term's name | `kind`, in the form the kit uses: `engagement letter` becomes `EngagementLetter`. The name as the source wrote it is kept in `also_called` |
| The term's description | `description`, as one line, up to 1,000 characters |
| The term's id | `source.id`, with `source.system` set to `auto-ontology` |
| The tables the term stands for (`represents`) | `source.tables`, as plain names: database, schema and table, joined by full stops |
| The term's name, description, tables and column attributes | `source.hash`, a SHA-256 over them. Table and column ids are replaced by names first, so a rebuilt catalog with new ids gives the same hash |

Foreign keys, SQL attributes and custom analyses are not brought across. They describe how to query the data, and the folder's ontology holds only what the business means by its words.

Three cases are reported and left alone:

- A term whose name is already a kind that came from somewhere else. A folder starts with kinds such as `Client` and `Invoice`, and a database usually has tables for both. Nothing is merged. A person decides whether they are the same thing.
- A term imported before whose content has since changed at the source. The kind in the folder keeps what was read at the time, including a kind that has been approved.
- A term with no name.

The import says nothing about personal data. A kind has a `personal_data` field, and a person who approves a kind drawn from a table of people sets it in `ONTOLOGY.json`.

Descriptions are text written by another system from the contents of a database. Read each one before approving the kind.

## What has moved at the source

`drift` compares a current export with the kinds imported earlier and prints the terms added, changed and removed. It writes nothing to the folder or the record. For a changed term it says which part differs, as far as the kind shows, and prints the hash the term has now.

Taking a change into the folder is not automated in this version. A person edits the kind in `ONTOLOGY.json`, sets `source.hash` to the hash that `drift` printed, and runs `validate`.

`drift` compares against the whole file it is given. An export limited to some databases shows the terms of the others as removed.

## Nothing is written back

This version does not send anything to Auto Ontology. Its model import replaces by default, and a replacing import can delete the terms a file leaves out. A business folder holds a part of what Auto Ontology holds, so a file written from the folder would always leave terms out. Writing back safely needs that project's own review and comparison steps, and belongs in a later version.

## Its MCP server as a tool a seat may use

Auto Ontology also ships an MCP server. Every tool it offers reads and none changes anything. To let a seat use it, enter it in the register of what the business depends on, with the person who answers for it:

```
python3 bdlc.py owns <folder> add --kind system --id mcp-auto-ontology \
  --name "Auto Ontology, read-only" --owner "Ada Rowe" \
  --touches "client records and invoices in the practice database, including names and amounts" \
  --outside no --seat finance-seat --by "Ada Rowe"
```

The desk does the same from the Tools tab of Connections ([the desk guide](../../../docs/guides/desk.md)). An id that begins `mcp-` is what marks the entry as a tool.

A tool that only reads can still return sensitive data. The server's `ask_question` tool turns a question into SQL, runs it, and returns rows from the company's databases. Whatever those tables hold can reach the seat. So:

- State in `--touches` every class of data the connected databases hold, in the words your boundaries use for them. Name personal data where there is any.
- Give `--outside yes` if the Auto Ontology deployment, or the model it calls to write SQL, runs outside the business.
- A session on that server can read what the account behind it can read. Give the seat an account of its own with the least access that does the job.
- The register records the dependency and the gate decides each call. Write the seat's rules for these tools before it uses them. The hook map the desk writes refuses every tool until a person does.
