# The desk: a first sitting without a command line

| Status | Version | Date |
|:--|:--|:--|
| Informative guide | 0.8 | 18 December 2026 |

Practical guidance that goes with the specification. The requirements that bind are in [spec/spec.md](../../spec/spec.md).

This guide is for the person who runs a business and does not use a terminal, and for whoever helps them start. It covers the same ground as [the first hour](first-hour.md), through a desktop in a browser. The worked example is the same fictional organization, the Northern Reading Society, and its chair, Ada Okafor. The assistant's replies in the pictures come from a test model.

The desk is part of the kit. What it is made of, how it guards its door and what it does not do are in the [kit guide](../../kit/README.md#desk).

## Before you begin

Someone who is comfortable with a terminal does two things once. They need Python 3.10 or later and a copy of this repository.

```
python3 kit/bdlc.py desk society --person "Ada Okafor"
```

The command prints an address. Open it in a browser on the same computer. The name after `--person` is the person the desk acts as, so each person starts their own desk under their own name. The folder, here `society`, may not exist yet. The desk then opens at Setup, and that person becomes the owner.

The desk runs on that computer and answers nowhere else. Treat the address like a login: anyone who has it, on that machine, acts as that person.

## 1. Setup

Setup asks one question on each screen. Each screen says why the answer matters and shows the command the desk will run when you save. An empty field stays empty, because nothing is made up for you.

![The Setup screen asks why the business exists. The owner's answer is typed in, and the command the desk will run is shown beneath it.](../../assets/desk/setup.png)

The screens, in order:

| Screens | What you decide |
|:--|:--|
| The business | Its name, its size, its kind and its owner. Saving creates the folder. Every agent seat in it starts as an Observer, and nothing is approved |
| Compass | Six questions: why the business exists, who it serves best, what it offers, what it will not do, where it is heading, and how you know it is working |
| Compass: approve it | You read the Compass in plain words and approve it under your own name. Only you can press that button |
| People | The other people who decide. Moving an agent up a level takes two different people, so a second name matters early |
| Compute | Where AI models may run for your business, how this computer reaches that place, and where each seat runs |
| The first seat | One kind of routine task for one agent seat. It only observes until people move it up on evidence |
| Check | The level you have reached and what is missing for the next |

You can leave Setup at any screen and come back. A step already done is marked.

## 2. The desktop

After Setup the desk shows a Program Manager with three groups.

![A Program Manager window with the groups Main, Accessories and Control Panel. A small compass in the corner has opened a balloon that names the next step.](../../assets/desk/program-manager.png)

| Program | Use it to |
|:--|:--|
| Brief | See what waits for you and decide it. The number on the icon is the count |
| Setup | Return to any step |
| Levers | Read every limit a person can move |
| Record | Read the decision record, newest first, and check that it has not been altered |
| Check | See what is missing for the next level |
| AI Terminal | Talk with an assistant that runs on compute your business chose |
| Read Me | Read what the desk is, in five paragraphs |
| Connections | Name where models may run, connect this computer to them, keep keys, and register the tools seats may use |
| People | See who is in the business and add a person |
| Stop | Stop every agent seat at once, or one of them |

The small compass in the corner is called Needle. Press it and it names one next step, with a button that opens the right program. It can be hidden from the Options menu.

## 3. Brief

Open Brief first each day. It lists what needs you: a request an agent seat is waiting on, a question a seat has asked, and any document that waits for your approval.

![The Brief window says two things need this person, and shows the boundaries in plain words under the headings Closed to every agent and What agents read as the approved record.](../../assets/desk/brief.png)

A document is shown in plain words, with the file one press away. You approve by pressing a button that names what you are approving. Nothing else on the desk approves anything.

## 4. Connections

The kit supplies no AI model. Your business names the compute it already has. That may be a model running on a computer you own, or a provider you already pay.

![The Connections window on its Models tab, showing a place called on-this-machine, the web address of its service, and the models offered from it.](../../assets/desk/connections.png)

| Tab | What it holds |
|:--|:--|
| Compute | The places your boundaries allow models to run, and which place each seat runs in |
| Models | How this computer reaches each place, and which of its models you offer |
| Keys | The keys those places need. A key is typed once and kept on this computer, outside the business folder. It is never shown again |
| Tools | The outside tools a seat may use, with what each one touches and the person who answers for it |

Naming a place changes your boundaries, so you approve them again in Brief.

## 5. The assistant

With a place connected, the AI Terminal and Needle's balloon both reach the same assistant. It can explain a step and suggest the next one. The bar at the bottom of the terminal says where your words are being sent.

![The AI Terminal shows the assistant suggesting a draft of the first Compass answer. A dialog shows the exact command and two buttons: Run as Ada Okafor, and Not now.](../../assets/desk/terminal.png)

When the assistant suggests a step, the desk shows the exact command and waits. It runs only if you press the button with your name on it. The assistant cannot approve, sign, stop a seat, or change compute or a limit. Those stay with you.

A model can be wrong. Read the command before you run it.

## What still needs a terminal

Starting the desk, promoting a seat, moving a limit other than where a seat runs, and editing the boundaries, the priority list or a role pack are done from the command line or over MCP. The [first hour](first-hour.md) and the [kit guide](../../kit/README.md) cover them.
