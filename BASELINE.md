# The named XRPL regression baseline

This file freezes the package evidence after Batch C.1.
The evidence was taken at commit
`f07134d` (Batch C.1 — BG-07, BG-08, BG-09, and the
documentation corrections). The parent head before the
batch was `eb2931c`.

This file is the named XRPL regression baseline. Batch D's
Xahau delta must not regress it. A Batch D run that reports
a count below a count in this file has regressed. The delta
must stop and report the regression.

## Package verdicts at the freeze

- `blood check` ok.
- `blood lint` 0 findings.
- One lint allowance stands in `blood-lint.json`. The
  allowance is `clone_in_loop`. Its reason stands recorded
  in that file. No other allowance stands.
- `blood test` 75 of 75 pass at the repo root. The count
  stood at 57 before Batch C.1. Batch C.1 added 18 tests.
- The toolchain is Blood 0.0.23.
- The oracle is xrpl-py 5.2.0. The second oracle is the
  xrpl.js fixture corpus from ripple-binary-codec 2.11.1.

## Cross-check suite counts at the freeze

- RIPEMD-160 (`crosscheck/ripemd160.py`): 9 of 9 vectors
  agree.
- Keys (`crosscheck/keys.py`): 30 of 30 fields agree across
  5 entropies.
- Codec (`crosscheck/codec.py`): 15 of 15 fields agree
  across 5 Payments.
- Sign (`crosscheck/sign.py`): 18 of 18 fields agree.
- secp256k1 (`crosscheck/secp256k1.py`): 40 of 40 fields
  agree.
- Amounts (`crosscheck/amounts.py`): 293 of 293 fields
  agree across 43 encode cases and 33 decode words.
- Types (`crosscheck/types.py`): 81 of 81 fields agree.
- Transaction ID (`crosscheck/txid.py`): 4 of 4 agree.
- X-address (`crosscheck/xaddress.py`): 103 of 103 fields
  agree across 20 encode cases, 3 edge accepts, and 7
  refusals.
- Decode (`crosscheck/decode.py`): 188 of 188 fields agree
  across 20 fixture blobs. Adversarial refusals stand at 5
  of 5.
- xrpl.js fixtures (`crosscheck/jsfixtures.py`): 18 of 18
  encodes agree. The Blood render covers 157 of 157 lines.
  Re-encodes stand at 18 of 18.
- Prepare (`crosscheck/prepare.py`): 70 of 70 AGREE. The
  count stood at 46 before Batch C.1. Batch C.1 added 24
  checks.
- Prepare sweep (`crosscheck/prepare_sweep.py`): 400
  sampled checks with 0 failed. Sampled evidence is not a
  proof.

## Fixture corpus inventory at the freeze

- The decode corpus holds 20 fixture blobs. Five of them
  are Vector256 shapes from the BG-02 repair. Five
  adversarial blobs stand beside the corpus in the same
  script.
- The xrpl.js fixture corpus stands vendored at
  `crosscheck/fixtures-js/data-driven-tests.json`. The file
  is 77,643 bytes. Its provenance stands in
  `crosscheck/fixtures-js/PROVENANCE.md`. The corpus holds
  18 whole objects for the agreement run.
- The keys vector file stands at
  `crosscheck/keys_vectors.json`. It holds 5 fixed
  entropies. The entropies are published fixtures. They
  guard no account.
- The prepare corpus stands inside
  `crosscheck/prepare.py`. Level 1 holds 13 transaction
  cases, the SignerListSet case, 5 autofill cases, the
  multisign build, both per-signer blobs, the combination
  in both input orders, the claim payload and signature,
  and 4 blocker cases. Level 2 holds the Batch C refusal
  set. The Batch C.1 section holds 24 checks.
- The multisign live record stands at
  `crosscheck/multisign_live_record.json`. It records the
  Batch C testnet run. The SignerListSet hash is
  11B30A05F1486F4A9A6C5C7AC7AA1D01737BA094FE8A176781E4C17A2BAE6988.
  The combined payment hash is
  BDE3576BFB535019F13FB177AD1D205D6CF0511D25730CDC4BAC2F95EBC8945D.
  The record stands as evidence for its tested case only.
- The generated definitions file is `fields.blood`. It
  holds 351 field names, 31 types, 82 transaction types,
  and 31 ledger entry types, with 0 collisions. It now also
  holds the generated signing-field table,
  `field_is_signing`, with one entry per serialized field.
- The cross-check driver source stands at
  `crosscheck/driver/main.blood`. The built driver binary
  is a local build artifact. It is not tracked.

## Rules frozen with the counts

- Prepare produces unsigned transactions only. The signing
  boundary does not move.
- Multisign work is assembly and accounting. It never
  collects real signatures. Testnet laboratory material
  only.
- An empty AccountDelete blocker list means no blocker
  found among the supplied, supported facts. It never means
  deletion is safe or guaranteed.
- The AccountDelete sequence window follows the pinned
  current documentation wording. Sequence plus 255 must be
  less than or equal to the current ledger index.
- The signature-state classifier is `signature_state` and
  `signature_state_blob` in `prepare.blood`. Its four words
  are unsigned, single_signed, multisigned, and malformed.
