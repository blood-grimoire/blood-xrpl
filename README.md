# blood-xrpl

An XRPL crypto package for the Blood language. Court-owned. Built
against Blood 0.0.23. The package derives XRPL accounts, serializes
Payments, and signs them with Ed25519 or secp256k1. It closes the
PREPARE gap the court's crypto spikes opened. Blood now runs the
full pipeline from entropy to a submitted blob.

## The law

- LAB-GRADE ONLY. This package is pre-alpha and unaudited.
- No constant-time claim stands anywhere in this repo.
- No real key goes near this package. Throwaway testnet keys only.
- Every live proof in this repo ran on XRPL TESTNET. No mainnet
  proof exists. No mainnet proof is planned under this ruling.
- Qualification points at the Communion battery, COM-01 to COM-12.
  This package passes 0 of 12. Finished is not qualified.

## Layout

- `ripemd160.blood` — piece 1, RIPEMD-160 in pure Blood.
- `keys.blood` — piece 2, key derivation and account IDs.
- `codec.blood` — piece 3, Payment serialization, v1 scope.
- `sign.blood` — piece 4, Ed25519 signing glue.
- `secp256k1-sign/` — piece 5, the secp256k1 signing companion.
- `crosscheck/` — the Python agreement checks and their driver.
- `upstream/NOTE.md` — the two deltas prepared for anomalyco.
  Nothing is submitted.

The pure core is one package. Its `package.blood` declares
`caps: []` and `deps: []`. The compiler holds that line. The secp
companion is a separate package on purpose. Its FFI grant is
package-level, so the pure core stays clean.

## Receipts, piece by piece

### Piece 1 — RIPEMD-160

- Blood tests: 9 of 9 pass. The suite is the published known-answer
  set. It runs from the empty string to the million-a vector.
- Cross-check: 9 of 9 agree, three ways. The published vectors,
  Python hashlib, and the Blood driver match on every vector.

### Piece 2 — Key derivation and account ID

- Blood tests: 4 of 4 pass.
- Cross-check: 30 of 30 fields agree across 5 fixed entropies.
  xrpl-py 5.2.2 is the oracle. The chain covers the Ed25519 seed
  derivation, the 0xED-prefixed signing key, the account ID, the
  classic address, and both seed encodings.
- The test entropies are published fixtures. They guard no account.

### Piece 3 — Serialization v1

- Scope: Payment only. Native XRP amounts only. IOU amounts,
  memos, and other transaction types are out. The codec returns
  None for out-of-scope input. It refuses loudly. It never mangles.
- Blood tests: 3 of 3 pass. Both refusal cases sit in the suite.
- Cross-check: 15 of 15 fields agree across 5 Payments, byte for
  byte. The comparison covers the full serialization, the signing
  payload, and the signing hash.
- Deviation from the gap spec, on the record: the spec said the
  signing form keeps SigningPubKey present and empty. That is wrong
  in general. xrpl-py keeps the key value as set, and the court's
  ledger proof signed a payload that carried the real key. The
  codec writes the key as set and drops only TxnSignature.

### Piece 4 — Ed25519 glue

- Blood tests: 2 of 2 pass.
- Cross-check: 18 of 18 fields agree. Two entropies meet three
  Payments. Signatures and signed blobs match xrpl-py byte for
  byte. Ed25519 is deterministic, so byte identity is the bar.
- Blood total after piece 4: 18 tests, all passing.

### Piece 5 — secp256k1 signing

- The companion package `secp256k1-sign` mirrors the structure of
  upstream `pkg/secp256k1`. It extends the FFI allowlist with
  `secp256k1_ec_seckey_verify`, `secp256k1_ec_pubkey_create`, and
  `secp256k1_ecdsa_sign`, plus `secp256k1_context_randomize`.
- The nonce function is the library default. The default is
  RFC 6979. A null nonce pointer selects it.
- Every signature is normalized to low-S. The wrapper verifies the
  normalized signature before it returns it. A failed self-check
  fails the call.
- Blood tests: 4 of 4 pass in the companion. The repo total is 22
  of 22. Lint reports 0 findings.
- Cross-check: 40 of 40 fields agree. The chain covers the XRPL
  two-pass derivation over 4 entropies and signed blobs over 3
  Payments. libsecp256k1 and ecpy produce the same RFC 6979 bytes.
  The empirical question the spec left open is answered yes.
- Deviation from the gap spec, on the record: the spec named
  0x0102 as the sign context flag. That value is
  `SECP256K1_EC_COMPRESSED`. The header `secp256k1.h` gives SIGN
  as 0x0201 and VERIFY as 0x0101. A combined context takes 0x0301.
  A C control run settles it. Flags 0x0103 abort with
  "Invalid flags". Flags 0x0301 run clean.
- A second finding rides with the piece. A `std.ffi.Ptr.null()`
  argument traps in the FFI marshalling. The null nonce travels as
  an `@ptr` parameter of type `Option<[u8]>`, with `.None` at the
  call. A scratch build settled the point.
- Library note for this lab: no system libsecp256k1 exists here.
  The lab build comes from the secp256k1 0.14.0 source tarball on
  PyPI. Its vendored libsecp256k1 builds with the recovery module
  on. The install sits at `~/workspace/tools/secp/install`. Builds
  and runs need `LIBRARY_PATH` and `LD_LIBRARY_PATH` to name its
  lib dir. Downstream packages grant the FFI by hand with
  `allow_ffi: true` on the Dep.
- Secret handling, stated plainly: secret bytes leave the Blood
  capability jail inside native calls. Blood does not sandbox
  foreign C code. The wrapper does not wipe Blood-side buffers.

## Capstone — Blood runs the whole pipeline

Two end-to-end runs close the package. Each run starts from a
fresh throwaway entropy in a mode-600 file outside this repo. The
entropy never prints. Two Blood programs run the steps, and a
Python script orchestrates.

- Blood derives the account (the repo driver, file modes).
- Blood reads the node state (a `pkg/http` probe program).
- Blood serializes and signs (the repo driver again).
- Blood submits the blob (the probe program, from a blob file).
- Python funds the account at the faucet. Python carries public
  numbers between the Blood programs. Python reads the outcome
  back. Python never builds, signs, or alters a transaction byte.

The single-binary form hit a wall, and the wall is on the record.
Grants for a `.Blood` dependency cannot sit in a non-root
workspace member, and the root package declares `caps: []` by
design. The two-program shape is the honest shape under that rule.

### Ed25519 run — PASS

- Account `rng64EKTrc5EUPFbYdHrZL9Ek1cteP6c5E`, sequence 793002.
- Paid 1,000,000 drops to `rGCgaN7YS9w6m1f7RYa2Adn1jSDkFfiXoz`.
  Fee 10 drops. Blob 182 bytes.
- Tx `EBEB9BD78C3AD57A2B6A114AC1508637F3476A7F1FD027AC21FCD329E7594763`.
- Validated in ledger 793004. Result tesSUCCESS. Delivered amount
  matches to the drop. Sender math and destination math reconcile
  exactly: 100,000,000 in, 98,999,990 after.

### secp256k1 run — PASS

- Account `rJLmH8xTfeHq4zVDeXDqiSyHSRJ9wY3uox`, sequence 793007.
- Paid 1,000,000 drops to the same destination. Fee 10 drops.
  Blob 188 bytes.
- Tx `718C5F1309E210CFDE5A7D606657A9E8CCA8E34568E577039650DC2A1641D291`.
- Validated in ledger 793010. Result tesSUCCESS. Delivered amount
  matches to the drop. Both balances reconcile exactly.

### Failures on the way, logged

- The first Ed25519 attempt died in the Python read-back. The
  xrpl-py HTTPS client choked on this VM's proxy variables. The
  Blood steps had already run clean. The read-back now runs over
  plain HTTP through urllib.
- The same attempt taught a field lesson. This rippled build
  carries no `validated_ledger_index` in server_info. The run now
  takes the ledger index from the fee response.
- One earlier funded account stands unused. The rerun generated a
  fresh seed by design. The account is a throwaway. Its 100 XRP is
  testnet faucet money and stays where it sits.

## Run the checks

- `blood check` and `blood test` at the repo root. Set the secp
  library path first, per the piece 5 note.
- The Python checks sit in `crosscheck/`. Each script names its
  corpus and its oracle. Each one prints AGREE with a count, or
  DISAGREE with the differing fields.
- The court standard is agreement. A piece is done when the Blood
  tests pass and the independent check agrees.
