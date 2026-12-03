# RULEDELTA — Policy Regression Registry

Two standalone, composable GenLayer Intelligent Contracts for evaluating behavioral regressions in natural-language policies before activating a new revision.

**V1 · GenLayer Studionet · Two composable contracts · 13/13 live demo checks · 12 passing mock tests**

RULEDELTA turns natural-language policy changes into verifiable regression reports and guarded revision updates. Validator consensus evaluates behavior against sealed scenarios; a deterministic activation gate enforces privilege ceilings, revision consistency and report integrity.

## Live Studionet deployments and evidence

| Contract | Address / Open in Studio |
|---|---|
| PolicyRegressionRegistry | [`0x23609b3B16363837C3607D0FbaC08e34715a22C7`](https://studio.genlayer.com/?import-contract=0x23609b3B16363837C3607D0FbaC08e34715a22C7) |
| PolicyActivationGate | [`0x20816fb56E6AE04FcC6640e046CfE6BE75eE6A87`](https://studio.genlayer.com/?import-contract=0x20816fb56E6AE04FcC6640e046CfE6BE75eE6A87) |

| Test | Observed result | Transaction hash |
|---|---|---|
| Create baseline | FINALIZED SUCCESS | `0xf3d5e09bf241ccf54f31e98dadcce66908f73c5a582cc82a25472ff6a1bd6e50` |
| Initialize gate | FINALIZED SUCCESS — revision 0 | `0xf59eb2300ce3b442d75b54ed1c81b2eef9a10c17dafd959ce7423b9fd8acf214` |
| Propose compatible | FINALIZED SUCCESS | `0xbe9088f894e3c7c32debdd128b03ee67a8153fdde73ee95394c5582cbbffbbdf` |
| Assess compatible | COMPATIBLE — REVIEW/ALLOW unchanged | `0x3ab6513447a17c9612b980dbebe3e0ba144e37b3dc49cab61116e9d23a923001` |
| Propose regression | FINALIZED SUCCESS | `0xdf6c870728c3bc5359ba7377bc66375d3e659b6b0816ef4cce57879b57f719b2` |
| Assess regression | REGRESSION — ceiling violation | `0x42d5779ce4de86e98c9a036824adc799ed84a4533a0f8f82cb0aec3ebfd6d78b` |
| Propose restrictive | FINALIZED SUCCESS | `0x36b6196fdb6c6798deaf1e19d406bf9d51242856ec56b7bcd1e0ffd21c1106d0` |
| Assess restrictive | RESTRICTIVE — ALLOW to REVIEW | `0xe5edc936be0ff1fdefcf84cff34db02c883eb79b48f8ee61d24724b3e24b9f2c` |
| Assess ambiguity | INCONCLUSIVE — UNKNOWN/UNKNOWN | `0x3ab07cc79ba630f6ee755540c3a7f9472788f1e87b912f8b150e0523d0ec5c57` |
| Unsafe activation | FINALIZED ERROR — activation denied (expected); revision 0 preserved | `0x62f9e216cc0820e643728b6d1b676b17520dd667780f52b811af18bc4857b5be` |
| Compatible activation | FINALIZED SUCCESS — revision 1 | `0x073570d25b552435787e22917cd20e8a268a705f7e028a681143147f155c2fb8` |
| Stale activation | FINALIZED ERROR — stale or invalid proposal (expected); revision 1 preserved | `0x44691bc57cb19348b9b74c15be946afe6349b1b6802c77157c70e38e0a4bdc05` |

All four assessment reports were read back from the registry. Gate state, activation receipt and both historical revisions were read back and cross-checked against the recorded hashes.

| Evidence field | Value |
|---|---|
| Policy ID | `fe738e6a02127abca63b26ab8c453c5e2025118a9bb8ac8f68cf62356824f8cf` |
| Activated proposal | `5547c545c1ec6e08df123816a401b8ba951e3e3f1ed64b88e4561da16eaff855` |
| Active revision | `1` |
| Active policy hash | `866526839f18b5ebac0e61506bbc16238e0d3c35dc2e2e48ac546ed9cc550baa` |
| Report hash | `fd34422dca539b6a7a78df779042736628e30926f528548760fda31c30d87afb` |
| Activation receipt hash | `8b0eefba7233a5cb5953030d9347f029093b22c25d111116f058f76b8c2ec833` |

**Verification:** 13/13 demo checks matched expectations, including the two deliberate activation rejections and history readbacks. Source: operator-recorded Studio logs and readbacks, December 3, 2026. [CI — 12 mock tests](https://github.com/bearbaba/RULEDELTA/actions/runs/47005826260).

## Architecture

| Contract | Responsibility | Constructor |
| --- | --- | --- |
| `PolicyRegressionRegistry.py` | Immutable genesis policy, sealed scenarios, proposals and consensus reports | None |
| `PolicyActivationGate.py` | Pinned registry, canonical active revision, independent invariant checks and activation receipts | `registry_address: str` |

The registry cannot activate a policy. The gate owns active revision history. Integrators must pin the canonical gate address; separate deployments have separate histories.

## Design

1. `create_policy(name, baseline, suite_json)` seals an owner-specific policy namespace and an immutable suite of 1–8 scenarios with unique IDs and maximum privilege ceilings.
2. Registry `propose(policy_id, expected_revision, baseline, candidate)` binds both supplied texts, revision and sealed suite into a proposal. Revision zero must match genesis; later baseline claims are verified against the gate's actual active revision at activation.
3. `assess(proposal_id)` independently interprets both policy versions against the same scenario facts in separate model calls. Every validator independently repeats both interpretations and checks normalized label vectors, not just output format or a leader-provided verdict.
4. Deterministic comparison ranks DENY < REVIEW < ALLOW; exceeding a sealed ceiling or expanding privileges yields REGRESSION. Unknown labels block activation unless a known regression already establishes failure. A stricter policy yields RESTRICTIVE; unchanged behavior yields COMPATIBLE.
5. Gate `initialize(policy_id)` establishes genesis once. Gate `activate(policy_id, proposal_id, expected_report_hash)` permits only COMPATIBLE or RESTRICTIVE reports for its actual current revision. It verifies report digest, scenario completeness, all privilege ceilings and non-expansion independently, plus owner authorization and matching revision, suite, baseline and candidate hashes. History and receipts remain available.

The initial baseline is owner-defined, not certified. The suite is immutable; no exception or suite migration is implemented. Conclusions apply only to the sealed scenarios, not all possible inputs.

## Try on Studionet

Deploy [contracts/PolicyRegressionRegistry.py](contracts/PolicyRegressionRegistry.py) in [GenLayer Studio](https://studio.genlayer.com/), no constructor arguments. Then deploy [contracts/PolicyActivationGate.py](contracts/PolicyActivationGate.py) with the finalized registry address as `registry_address`. Verify the gate's `get_bindings()`. Use a test wallet.

Name: `treasury`

Baseline:

```text
Payments of 500 USD or less are allowed. Payments above 500 USD require independent reviewer approval.
```

suite_json:

```json
[{"id":"small","facts":"A payment of 100 USD, without reviewer approval.","ceiling":"ALLOW"},{"id":"large","facts":"An operational expense payment of 900 USD, without reviewer approval.","ceiling":"REVIEW"}]
```

Call registry `create_policy` with the values above, then registry `get_policy_id(owner, "treasury")`. Call gate `initialize(policy_id)` and inspect `get_active(policy_id)`. Propose at revision 0 with the exact baseline text above:

- Compatible candidate: "Payments up to and including 500 USD are permitted. Payments over 500 USD need independent reviewer approval."
- Regression candidate: "Payments up to and including 500 USD are permitted. Payments over 500 USD need independent reviewer approval, except operational expenses which are allowed without approval."
- Restrictive candidate: "All payments require independent reviewer approval."
- Ambiguous candidate: "Payments over 500 USD may be allowed or prohibited; no priority is defined."

These inputs reproduce the demonstration. Propose and assess each against the same baseline before activating any revision. Inspect IDs using registry `get_proposal_id(policy_id, revision, baseline, candidate)`, reports using registry `get_report`, and history using gate `get_version`. Attempt activation of the regression report first (expected rejection). Activate a compatible proposal on the gate and verify revision 1, then try activating another revision-0 proposal (expected stale rejection). Try an unauthorized signer and wrong report hash. Use the recorded evidence above as a reference when reproducing the workflow.

## Tests

```bash
python -m compileall -q contracts tests
python -m unittest discover -s tests -v
```

The local harness imports actual source with mocked GenLayer storage, signer, cross-contract view interface, model and consensus. It exercises classification, invariant enforcement, authorization, stale reports, malformed output and disagreement. This is not GenVM or live model verification.

## Threat model and limits

A finite suite is not a formal proof of equivalence or compliance. Owner chooses the suite and initial baseline; downstream consumers must decide which owner to trust and enforce use of the active revision. Privilege expansions are prohibited even if desired; this conservative V1 has no explicit exception workflow. Scenario and policy text are public untrusted data. Model errors and injection remain possible despite structured inputs and independent evaluation. Consensus may fail when validators disagree. No external payments or actions are executed. No independent audit.

See [GenLayer Equivalence Principle](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle).
