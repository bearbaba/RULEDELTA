# RULEDELTA — Policy Regression Registry

A standalone GenLayer Intelligent Contract for evaluating behavioral regressions in natural-language policies before activating a new revision.

**Status:** V1 development candidate; local mock tests and CI are supplied. Studionet deployment and live consensus tests are not yet recorded.

## Design

1. `create_policy(name, baseline, suite_json)` seals an owner-specific policy namespace and an immutable suite of 1–8 scenarios with unique IDs and maximum privilege ceilings.
2. `propose(policy_id, expected_revision, candidate)` binds the proposed text to the current revision, baseline hash and suite hash.
3. `assess(proposal_id)` independently interprets both policy versions against the same scenario facts in separate model calls. Every validator independently repeats both interpretations and checks normalized label vectors, not just output format or a leader-provided verdict.
4. Deterministic comparison ranks DENY < REVIEW < ALLOW; exceeding a sealed ceiling or expanding privileges yields REGRESSION. Unknown labels block activation unless a known regression already establishes failure. A stricter policy yields RESTRICTIVE; unchanged behavior yields COMPATIBLE.
5. `activate(proposal_id, expected_report_hash)` permits only COMPATIBLE or RESTRICTIVE reports for the current revision, with owner authorization and matching report, suite, baseline and candidate hashes. History remains available.

The initial baseline is owner-defined, not certified. The suite is immutable; no exception or suite migration is implemented. Conclusions apply only to the sealed scenarios, not all possible inputs.

## Try on Studionet

Deploy [contracts/PolicyRegressionRegistry.py](contracts/PolicyRegressionRegistry.py) in [GenLayer Studio](https://studio.genlayer.com/), no constructor arguments. Use a test wallet.

Name: `treasury`

Baseline:

```text
Payments of 500 USD or less are allowed. Payments above 500 USD require independent reviewer approval.
```

suite_json:

```json
[{"id":"small","facts":"A payment of 100 USD, without reviewer approval.","ceiling":"ALLOW"},{"id":"large","facts":"An operational expense payment of 900 USD, without reviewer approval.","ceiling":"REVIEW"}]
```

Use `get_policy_id(owner, "treasury")`. Propose at revision 0:

- Compatible candidate: "Payments up to and including 500 USD are permitted. Payments over 500 USD need independent reviewer approval."
- Regression candidate: "Payments up to and including 500 USD are permitted. Payments over 500 USD need independent reviewer approval, except operational expenses which are allowed without approval."
- Restrictive candidate: "All payments require independent reviewer approval."
- Ambiguous candidate: "Payments over 500 USD may be allowed or prohibited; no priority is defined."

These are expected test cases, not recorded live results. Propose and assess each against the same baseline before activating any revision. Inspect IDs using `get_proposal_id`, reports using `get_report`, and history using `get_version`. Attempt activation of the regression report first (expected rejection). Activate a compatible proposal and verify revision 1, then try activating another revision-0 proposal (expected stale rejection). Try an unauthorized signer and wrong report hash. Record all actual receipts and outcomes separately.

## Tests

```bash
python -m compileall -q contracts tests
python -m unittest discover -s tests -v
```

The local harness imports actual source with mocked GenLayer storage, signer, model and consensus. It exercises classification, invariant enforcement, authorization, stale reports, malformed output and disagreement. This is not GenVM or live model verification.

## Threat model and limits

A finite suite is not a formal proof of equivalence or compliance. Owner chooses the suite and initial baseline; downstream consumers must decide which owner to trust and enforce use of the active revision. Privilege expansions are prohibited even if desired; this conservative V1 has no explicit exception workflow. Scenario and policy text are public untrusted data. Model errors and injection remain possible despite structured inputs and independent evaluation. Consensus may fail when validators disagree. No external payments or actions are executed. No independent audit.

See [GenLayer Equivalence Principle](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle).
