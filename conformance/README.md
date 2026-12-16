# Conformance

| Status | Version | Date |
|:--|:--|:--|
| Normative | 0.8 | 15 December 2026 |

What an implementation of the AI-BDLC specification must do, in a form that does not depend on the kit's language.

```
fixtures/<resource>/valid-*.json     a conformant implementation MUST accept these
fixtures/<resource>/invalid-*.json   a conformant implementation MUST reject these
requirements.json                    every requirement in the specification, and the test or attestation that meets it
```

`requirements.json` lists each requirement identifier from [spec/spec.md](../spec/spec.md) (the core, R-RES to R-INT) and from [spec/direction.md](../spec/direction.md) (the optional direction layer, R-DIR). An implementation may conform to the core alone. A requirement marked tested names the tests that exercise it. A requirement marked attested names the attestation a person records. One of the kit's own tests reads this file and fails if a requirement in the specification is missing from it, if a named test does not exist, or if a tested requirement names none. A requirement cannot be added to the specification without a test or an attestation.

To check another implementation: run it against the fixtures, then reproduce the behaviour of the tests named for each requirement. The kit's tests are in [kit/tests/](../kit/tests).

| Level | Requirement |
|---|---|
| Core | Every valid fixture accepted and every invalid fixture rejected, and the tests for sections 3 to 9 of the specification |
| Full | Core, and every test in `requirements.json` |
