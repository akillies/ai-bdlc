# Decision rights

| Status | Version | Date |
|:--|:--|:--|
| Informative guide | 0.8 | 15 December 2026 |

Practical guidance that goes with the specification. The requirements that bind are in [spec/spec.md](../../spec/spec.md) §6.5.

A decision goes wrong in an organization less often because someone chose badly than because nobody knew whose choice it was. Agents sharpen the problem. A seat can prepare a recommendation in seconds, and if it is unclear who answers for the decision, the recommendation becomes the decision by default. The decision rights table states, for each kind of decision, who has which part in it.

## 1. The six parts

| Part | Meaning | Who may hold it |
|:--|:--|:--|
| proposes | Prepares the recommendation | A person, a role or a seat |
| decides | Makes the decision and answers for it | Exactly one listed person |
| must agree | Can stop the decision | Listed people |
| gives input | Is asked before the decision | A person, a role or a seat |
| carries out | Does the work once it is decided | A person, a role or a seat |
| is told | Is informed afterwards | A person, a role or a seat |

Three rules hold in every row.

1. One listed person decides. A committee, a role held by several people, or a seat is never named to decide.
2. Only listed people must agree, and each of them can stop the decision. Name them sparingly: every name added is a person every request waits for.
3. The table takes effect only as the person who decides for the business last approved it.

The table does not change what a seat may do without asking. A seat acts alone only where its level and the stakes allow, and it does so within a kind of decision that a named person answers for.

## 2. An example

A services firm sends payment reminders through a seat. The practice manager answers for them. The partner who holds the client relationship can stop one.

```json
{
  "decisions": [
    {
      "id": "payment-reminders",
      "about": "Sending a payment reminder to a client",
      "category": "collections",
      "proposes": ["seat:receivables"],
      "decides": "Dana Whitfield",
      "must_agree": ["Luis Ortega"],
      "gives_input": ["role:bookkeeping"],
      "carries_out": ["seat:receivables"],
      "is_told": ["role:account-management"]
    }
  ]
}
```

Because the row names a task category, it governs the seat. A reminder that needs a person goes to Dana Whitfield. When she approves it, it is released only once Luis Ortega has also agreed to that exact text. If he objects, the request is stopped and the seat asks again with different content. If she edits the text, his agreement to the earlier text does not carry over.

Three of the other parts are read as well, and none of them refuses anything. Dana Whitfield's `brief` lists bookkeeping beside the request as input the row calls for. Once she decides, each holder of the account-management role sees the decision in their `brief` until they acknowledge it with `ack`. If someone the row does not name reports with `done` that the reminder was carried out, the entry is recorded with `outside_carries_out` and `validate` lists it as a notice, so a folder that already runs is not stranded. The `proposes` part is recorded and exported and no command reads it yet.

A row without a task category governs no seat. It records how people decide something among themselves, such as accepting a grant or hiring, and it is checked for the same three rules.

## 3. Reading the table in a scheme you already use

Many organizations already describe decisions in a named scheme. The table is always kept in the six parts, and `rights FOLDER --as NAME` prints it in a scheme's own words. Every mapping loses something, and the loss is stated here and in [`kit/schemas/decision-schemes.json`](../../kit/schemas/decision-schemes.json).

**RACI**

| RACI | Read from | Fit |
|:--|:--|:--|
| Responsible | carries out, proposes | Lossy. Sources differ on whether Responsible also recommends |
| Accountable | decides | Contested. Accountable can mean answerable, signs off or decides. Here it is the one who decides |
| Consulted | gives input, must agree | Lossy. RACI does not say that a consulted party can stop a decision |
| Informed | is told | Exact |

**RAPID** (a registered trademark of Bain & Company)

| RAPID | Read from | Fit |
|:--|:--|:--|
| Recommend | proposes | Exact |
| Agree | must agree | Close. In RAPID the decider settles a disagreement. Here an objection stops the request |
| Perform | carries out | Exact |
| Input | gives input | Exact |
| Decide | decides | Exact |

RAPID has no part for those told afterwards.

**DACI**

| DACI | Read from | Fit |
|:--|:--|:--|
| Driver | proposes | Lossy. A Driver leads the process and may not be the one who recommends |
| Approver | decides | Good |
| Contributors | gives input, must agree | Lossy. A contributor has a voice and no vote |
| Informed | is told | Exact |

DACI has no part for who carries the decision out.

**DARE**

| DARE | Read from | Fit |
|:--|:--|:--|
| Deciders | decides | Exact, and always one here |
| Advisors | gives input, must agree | Lossy. An Advisor cannot delay a decision |
| Recommenders | proposes | Exact |
| Execution stakeholders | carries out, is told | Lossy. One role covers two parts |

**MOCHA**

| MOCHA | Read from | Fit |
|:--|:--|:--|
| Manager | (none) | No match. Supporting the owner and holding them to account is outside the table |
| Owner | proposes | Lossy. The Owner drives the work and is not the one who decides |
| Consulted | gives input, must agree | Lossy |
| Helper | carries out | Good |
| Approver | decides | Contested. Sign-off in MOCHA may be final or advisory. Here it is final |

RASCI reads as RACI with Support left empty, because the table does not separate helpers from those who carry the work out.

In every scheme, the role read from "decides" is held by one listed person and never by a seat. A seat belongs under the roles read from "proposes" and "carries out".

## 4. Why one person, and why the specification's own words

The word that causes most trouble in the older schemes is "accountable". It is used to mean the person who answers for the outcome, the person who signs off, and the person who decides, and a table can be filled in correctly by three people who each mean a different one. The six parts avoid the word. "Decides" means one thing.

The named schemes belong to their authors and communities, and one of the names is a registered trademark. A specification meant to outlast any vendor states its rules in plain words and treats each scheme as a way of reading them.

No standard requires that exactly one named person hold every decision. The European Union's AI Act asks deployers of high-risk systems to assign human oversight to natural persons with the necessary competence, training and authority. The NIST AI Risk Management Framework asks for documented roles and for accountability structures. Corporate governance practice reserves stated matters to a board and delegates the rest within limits. Naming one person for each kind of decision is stricter than any of these. It is a deliberate choice, made because an implementation can check it and because it leaves no doubt about who is asked.

Sources are listed in [references.md](../references.md) under "Decision rights".

## 5. Starting

1. List the five to ten kinds of decision that agents already touch or soon will. Leave the rest for later.
2. For each, write who decides first. If two names come to mind, the business has found a real disagreement, and it is better found here than in front of a client.
3. Add a person who must agree only where the business would in fact stop the work on their word.
4. Write the file with `put FOLDER rights`. The person who decides for the business approves it with `sign FOLDER rights`.
5. Read it back with `rights FOLDER`, and in the scheme the staff already know.
6. Review it when a person joins or leaves, and when a seat is promoted.
