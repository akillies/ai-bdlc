# Security

| Status | Version | Date |
|:--|:--|:--|
| Policy | 0.8 | 15 December 2026 |

AI-BDLC is a specification with a reference kit (`kit/`).

## In scope

- Weaknesses in the specification that could lead an adopter into a security or privacy failure.
- Vulnerabilities in the kit: a way past the gate or the hook, tampering with the decision record that `verify` does not detect within the stated trust model, unsafe handling of files or input.

## Out of scope

- Individual deployments and third-party platforms.
- The limits the kit states for itself in [kit/README.md](../kit/README.md) under "Trust model": it does not authenticate people or isolate an agent.

## Reporting

Use the repository's private vulnerability reporting ("Report a vulnerability" under the Security tab). Please do not open a public issue for a vulnerability. You can expect an acknowledgement within seven days. The issue will be credited to you when it is fixed unless you ask otherwise.

The current version is the only supported version.

Conduct concerns can be raised the same way. Everything else belongs in a public issue.
