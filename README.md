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
- `keys.blood` — piece 2, key derivation and account IDs. Batch A
  adds the X-address codec.
- `codec.blood` — piece 3, Payment serialization, v1 scope.
  Batch A adds memos and the transaction ID hash.
- `sign.blood` — piece 4, Ed25519 signing glue.
- `secp256k1-sign/` — piece 5, the secp256k1 signing companion.
- `amounts.blood` — Batch A, the STAmount forms: native, IOU, and
  the MPT refusal, with the currency codec the oracle defines
  inside its amount code.
- `types.blood` — Batch A, the remaining core types and PathSet.
- `decode.blood` — Batch A, binary decoding back into fields.
- `fields.blood` — generated from the oracle definitions by
  `crosscheck/gen_fields.py`. Do not edit by hand.
- `crosscheck/` — the Python agreement checks and their driver.
- `upstream/NOTE.md` — the two deltas prepared for anomalyco.
  Nothing is submitted.

The pure core is one package. Its `package.blood` declares
`caps: []` and `deps: []`. The compiler holds that line. The secp
companion is a separate package on purpose. Its FFI grant is
package-level, so the pure core stays clean.

## Receipts, piece by piece

One oracle note stands at the head of these receipts.
Pieces 1 to 5 ran against xrpl-py 5.2.2.
Batch A ran against xrpl-py 5.2.0.
This VM carries xrpl-py 5.2.0 today.
Each section names the version its own runs used.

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
  Batch A extends this scope on two points: the IOU amount form
  stands in `amounts.blood`, and memos write. See Batch A below.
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

## Batch A — codec completion core

The exsanguination map's first batch. The codec learns to read,
the amount form completes, and the small codecs land. The oracle
throughout is xrpl-py 5.2.0. The lane boundary stands: no spell
gains a signer from this batch. The Communion battery still
stands at 0 of 12. Blood tests at the repo root: 37 of 37 pass.
Lint reports 0 findings.

### Item 1 — Binary decode

- `decode.blood` reads a serialized blob back into fields for
  every type the codec writes, plus Hash128, Hash192, Int32,
  PathSet, and Vector256. The Number type and the MPT amount form
  refuse, and any fault refuses the whole blob.
- Re-encoding a decoded blob returns the input bytes. The
  claim stands scoped to the decode corpus; the corpus at this
  batch held no top-level Vector256 field, and the claim did
  not cover that shape until the foundation repair grew the
  corpus. See the foundation repair section below.
- Cross-check: 161 of 161 rendered lines agree across 14 fixture
  blobs, re-encodes byte-identical. The corpus covers the native
  Payments, IOU forms, a TrustSet, an OfferCreate, three memo
  shapes, an InvoiceID Payment, a Paths Payment, and both
  capstone blobs.
- One known render divergence, stated plainly: LedgerEntryType
  renders as a number here and as a name in the oracle. Ledger
  entry blobs stand outside this batch's corpus.

### Item 2 — IOU amount form

- `amounts.blood` writes and reads the IOU form: the XRPL float
  (sign bit, exponent biased by 97, 16-digit canonical mantissa),
  the 20-byte currency form, and the 20-byte issuer. Zero,
  negative, and precision edge cases follow the oracle's rules,
  including its refusals.
- Cross-check: 293 of 293 fields agree across 43 encode cases and
  33 decode words.
- The MPT amount form refuses in both directions. It is a
  different instrument and stands outside this batch.

### Item 3 — STArray and nested STObject, with memos

- The Payment gains a Memos array, written through the generic
  array and object machinery. A memo part past the variable
  length limit refuses in scope.
- The memo-bearing fixture matches xrpl-py byte for byte in the
  Blood tests. The decode corpus reads the same fixtures back.

### Item 4 — Remaining core types

- UInt64 writes 8 big-endian bytes and renders as the oracle's
  16-character hex string. Int32 refuses outside the signed
  32-bit range, as the oracle refuses. Hash128, Hash192, and
  Hash256 stand as exact-length rules; no length prefix rides
  them. Currency stands in `amounts.blood`, where the oracle
  defines it.
- PathSet is scoped down on purpose, stated plainly: this batch
  moves the wire shape only — steps, parts, the 0xFF separator
  between paths, the 0x00 set end. Path computation, ordering
  rules, and step semantics stand outside the package. The
  separator names in the wild run the other way; both production
  codecs write the shape this code writes, and the codecs win.
- Cross-check: 81 of 81 fields agree, PathSet round trips
  included.

### Item 5 — Transaction ID hash

- `tx_id` hashes the prefix 0x54584E00 plus the signed blob with
  SHA-512Half.
- Cross-check: 4 of 4 transaction IDs agree. Two are the capstone
  blobs against their ledger-recorded hashes. Two are fresh
  oracle-signed payments against `Transaction.get_hash()`.

### Item 6 — X-address codec

- `keys.blood` gains `xaddress_from_classic` and `xaddress_parts`.
- A finding rides with the item, on the record: the oracle writes
  a 31-byte payload every time — version bytes, account ID, flag
  byte, and an 8-byte tag field with the tag in the low 4 bytes.
  The compact 23 and 27-byte forms in the wild are not what the
  oracle writes. Decode mirrors the oracle's acceptance: flag 1
  ignores bytes past the tag, flag 0 requires the tag field all
  zero, flag 2 or more refuses.
- Cross-check: 103 of 103 fields agree across 20 encode cases,
  3 edge accepts, and 7 refusals. Tag 0 and no tag stay distinct
  in both implementations, on both networks.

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

## Batch B — the definitions-driven codec and the read frame

Batch B ran on 2026-12-25. Its package work has four items. The
batch also cast thirteen read spells in their own repos. The book
(the grimoire repo) carries the roster. This section carries the
package receipts.

### Item 1 — The codec grows definitions-driven

`crosscheck/gen_fields.py` now generates the whole definition
surface from the xrpl-py definitions. It emits field names, type
names, wire classes, and fixed lengths. It emits transaction
type names. It emits ledger entry type names. The generator
refuses loudly when the definitions name a type the wire table
cannot classify. The refusal fired on the first run of the
batch. The classification now stands in the generator, in the
open: fixed-length types carry their lengths; Number and the
pseudo types carry wire class 8, which means named and refused,
with no wire reader.

`fields.blood` regenerated: 351 field names, 31 types, 82
transaction types, 31 ledger entry types, 0 collisions.

`decode.blood` dispatches on the generated tables. The
hand-written per-type code is gone. A LedgerEntryType value now
renders by name. Batch A rendered it as a number, and the
oracle rendered it as a name. The divergence stood confined to
ledger-entry blobs. This item closes it, with proof in item 2.

### Item 2 — The regression, whole

The refactor does not get to break a single proven field. Every
prior suite re-ran after the refactor, at its Batch A count:
ripemd160 9/9, keys 30/30, codec 15/15, sign 18/18, secp256k1
40/40, amounts 293/293, types 81/81, tx-ID 4/4, X-address
103/103, decode 161/161.

The decode corpus then grew. An AccountRoot ledger-entry
fixture joined it. The decode cross-check now stands at 171/171
across 15 blobs. The new fixture carries the LedgerEntryType
name rendering, so the fix of item 1 has a corpus witness.

### Item 3 — A second oracle: the xrpl.js fixtures

From this batch on, cross-checks run against two oracles where
fixtures exist. The second oracle is the xrpl.js fixture corpus
(the data-driven tests of ripple-binary-codec), vendored at
`crosscheck/fixtures-js/` with its provenance file.
`crosscheck/jsfixtures.py` runs it.

The verdict: agreement on all three legs. The xrpl-py encoding
equals the xrpl.js fixture blob on 18/18 whole objects. The
Blood render covers 157/157 lines. The Blood re-encode
reproduces 18/18 blobs. Zero disagreements stand between the
oracles on this corpus.

A definitions diff tool stands beside it
(`crosscheck/gen_diff.py`). Its demonstration run compared the
xrpl-py 5.2.0 definitions against the definitions file shipped
in ripple-binary-codec 2.11.1. The run found 0 differences: 31
types, 361 fields, 83 transaction types, and 32 ledger entry
types on both sides. Batch D's Xahau delta rides this tool: a
definitions swap, proven as a diff before it lands as code.

### Item 4 — The read frame

`readframe.blood` carries the frame the read family shares.

The NetworkConfig struct names a network once: its name, its
network ID, its X-address version, its reserve and fee figures,
and its node. Two configurations stand written. The XRPL
testnet configuration carries values read from that network.
The Xahau testnet configuration carries network ID 21338 and
zeros for its reserve and fee figures. The zeros are a
confession, not a default: the values are not yet read from
that network, and Batch D fills them when it reads them.

The pagination walker carries the marker laws. A page with no
marker ends the walk. A marker equal to the previous page's
marker stops the walk as stuck. A page cap stops the walk as
stuck. The walker's laws stand as pure functions with their own
tests, and Blood Holdings embeds them under identical test
vectors, so the spell and the package cannot drift silently.

`DESIGN.md` carries the batch's design notes: the NetworkConfig
contract for Batch C autofill (no configuration, no autofill),
the formal transport effect (one read operation, a read-method
allowlist as the read-only enforcement, byte cap and timeout
riding the transport, no retries), the pagination note, and the
definitions-driven codec note.

Package verification at the batch's close: `blood check` ok,
`blood lint` 0 findings, `blood test` 43/43. The count stood at
37 before the batch. The read frame added 6.

### The read family

Thirteen spells cast on this frame and this codec: Beacon,
Toll, Height, Ties, Holdings, Chronicle, Relic, Market, Flow,
Echo, Consensus, Mirror, and Oracle. Each stands in its own repo
with its own receipts. Echo carries this package's codec as
byte-pinned copies, and its cross-check proves the pinning on
every run. The grimoire repo carries the roster and the
coverage matrix.

## Foundation repair — BG-02, the Vector256 length prefix

The SOL audit read the decoder and found a defect the corpus
had not covered. `reencode_fields` restored the variable length
prefix for type codes 7 and 8, named by hand. Vector256 is type
19. It is VL-encoded on the wire. A top-level Vector256 field
lost its length prefix on re-encode, and the re-encoded bytes
differed from the input. The rendered lines stayed correct; the
round trip broke.

The repair removes the hand list. The generator now emits
`type_is_vlen` from the wire table in `gen_fields.py`: the
VL-encoded classes are 2 (Blob, AccountID) and 7 (Vector256).
The re-encoder asks the generated definitions, as the decoder
already does for its dispatch. A definitions swap updates the
answer with the rest of the tables.

The corpus grew to cover the shape. Five fixtures join the
decode cross-check: a top-level Hashes field with zero, one,
three, and seven entries (seven takes the two-byte prefix form),
and an Amendments ledger entry carrying its Vector256 at top
level. Five adversarial fixtures stand beside them: a truncated
value, an over-claimed length, a length that is not a multiple
of 32, a truncated two-byte prefix, and a bad Vector256 tail
after a good field. Each malformed blob refuses whole.

The verdicts after the repair: `blood check` ok, `blood lint`
0 findings, `blood test` 45/45 (the batch added two decode
tests). The decode cross-check stands at 188/188 fields across
20 fixture blobs, with 5/5 adversarial refusals. Every prior
suite re-ran at its recorded count: codec 15/15, amounts
293/293, keys 30/30, types 81/81, tx-ID 4/4, X-address 103/103,
RIPEMD-160 9/9, sign 18/18, secp256k1 40/40, and the xrpl.js
fixture check at 18/18 encodes, 157/157 rendered lines, 18/18
re-encodes.

The round-trip claim now stands at its true scope: re-encoding
a decoded blob returns the input bytes across the whole decode
corpus, the Vector256 shapes included. A shape outside the
corpus carries no claim until a fixture covers it.

## Batch C — preparation completion

Batch C completes the prepare half of the pipeline. The new
module is `prepare.blood`. It builds transactions as a field
bag, serializes them in canonical order, and derives every
representation the signing boundary needs. Prepare produces
unsigned transactions and exact representations for external
approval. Nothing in this batch signs inside a spell. The
package signing functions stand where they stood, inside the
package, under the lab ruling: testnet throwaways only.

### The bag

`bag_new` opens a bag by transaction type name. Typed adders
fill it: integers by width, hashes at their fixed lengths,
blobs, accounts by ID or by classic address, amounts in drops
or IOU form, currencies, path sets, and vector256 lists.
Composite adders build STObject and STArray values from child
field lists. The bag refuses what the wire refuses: an unknown
field name, a duplicate field, a wrong fixed length, a native
amount at or above 2^62 drops, an STObject value without its
end marker, an STArray value without its end marker, a path
set without its closing zero, and a Vector256 whose length is
not a multiple of 32. AccountID values enter by ID bytes only.
The bag never derives an account from text without the
checksum-checked address path.

`bag_serialize` writes the fields in canonical order, type
code first and field code second, whatever order they entered.
Serialization requires a TransactionType and an Account.

### Autofill

`autofill` fills Sequence, Fee, and LastLedgerSequence from
caller-supplied ledger facts and a NetworkConfig. The fee rule
reads the open ledger fee. A multisigned transaction pays the
fee multiplied by one plus the signer count. An AccountDelete
pays the reserve increment instead. LastLedgerSequence stands
at the current ledger index plus 20. Those three rules match
the xrpl-py 5.2.0 autofill source line for line. One court
rule stands on top, and the chapter labels it a court rule:
the fee floors at the config's base fee, and a config with a
zero base fee refuses the fill. A field the caller already set
is never overwritten. NetworkID enters only when the caller
passes it as an explicit argument. The XRPL testnet config's
network ID is a registry label, not a wire value. A Xahau
caller passes 21338 in the open.

### Multisign

`multisign_payload` builds the exact bytes one signer signs:
the STM prefix, the signing form with TxnSignature removed,
and the signer's account ID. The signing form requires an
empty SigningPubKey, as the ledger does. `signer_fields`
builds one Signer entry. `bag_attach_signers` attaches the
Signers array in account ID order and refuses a duplicate
signer. `combine_blobs` merges per-signer blobs: every input
must decode to the same base transaction, no input may carry
a TxnSignature, no input may carry a non-empty SigningPubKey,
and no signer may appear twice. The combination does not
depend on input order.

Live acceptance stands on the XRPL testnet. Blood built the
SignerListSet for a throwaway account, signed it, and the
ledger accepted it (hash
11B30A05F1486F4A9A6C5C7AC7AA1D01737BA094FE8A176781E4C17A2BAE6988).
Blood then prepared a payment from that account, produced
both per-signer payloads and both Ed25519 signatures, and
combined the blobs. The ledger validated the combination at
tesSUCCESS (hash
BDE3576BFB535019F13FB177AD1D205D6CF0511D25730CDC4BAC2F95EBC8945D).
Python funded the accounts and submitted the Blood blobs.
Funding is setup, not the artifact under test, and the record
says so. The run's record stands in
`crosscheck/multisign_live_record.json`. The three throwaway
entropies stand in a mode-600 file in the spike records. They
guard nothing else.

### The full Payment, and the rest of the family

The cross-check proves the full Payment form byte for byte:
SendMax, DeliverMin, paths in both the computed wire shape and
the explicit path list form, and memos. One finding stands on
the record. Neither pinned oracle carries a DeliverMax field.
In the xrpl-py 5.2.0 definitions and in the
ripple-binary-codec 2.11.1 definitions, the deliver amount
rides sfAmount. The exsanguination map named DeliverMax. Both
oracles agree with each other. The divergence is between the
map and the definitions, not between Blood and an oracle, and
this chapter records it rather than papering over it.

The same bag proves TrustSet, the Clawback form of TrustSet,
AccountSet with its flag and domain fields, SetRegularKey,
SignerListSet, TicketCreate, DepositPreauth, AccountDelete,
OfferCreate with the sell flag, and OfferCancel — each byte
for byte against the oracle. `claim_payload` builds the
payment-channel claim signing bytes, and the package signature
over them matches the oracle's. `account_delete_blockers`
names the conditions that bar an AccountDelete: the 256-ledger
sequence window, open escrows, open payment channels, open
checks, NFT pages, and trust lines.

### The verdicts

`blood check` ok. `blood lint` 0 findings. One lint allowance
stands recorded in `blood-lint.json`: `clone_in_loop` is
allowed because the signer sort rebuilds an owned vector to
insert in order, and the copy is the algorithm. `blood test`
57/57, with 12 tests new in this batch.

The prepare cross-check (`crosscheck/prepare.py`) stands at
46/46 AGREE. Level 1 covers 13 transaction cases, the
SignerListSet case, 5 autofill cases, the multisign build,
both per-signer blobs, the combination in both input orders,
the claim payload and signature, and 4 blocker cases. Level 2
stands itemized in the script: a duplicate field, an unknown
field, an unknown type, an amount at 2^62, a short account, a
short hash, a bad IOU currency, an AccountDelete fill with a
zero reserve increment, a bad signer address, a short channel
ID, a combine over mismatched bases, a duplicate signer, a
master-signed input to combine, a multisign payload over a
keyed blob, and a truncated combine input. Each one refuses.

A sampled sweep (`crosscheck/prepare_sweep.py`) adds breadth:
200 seeded random transactions across Payment, TrustSet, and
OfferCreate, each checked for oracle agreement and for order
freedom — 400 sampled checks, 0 failed. Sampled evidence is
not a proof, and this chapter calls it sampled.

pkg/verify stands in the court's toolkit and this batch did
not use it. The property surface it would check already stands
covered by the deterministic oracle corpora at Levels 1 and 2,
and wiring pkg/verify into this package solely for tests would
change the shipped package's dependency surface: package.blood
carries no test-only dependency form. The integration question
stands recorded for a later batch. Where a property must be
proved rather than sampled, pkg/verify is the named tool.

Every prior suite re-ran after the fields regeneration and
stands at its recorded count: decode 188/188 with 5/5
adversarial refusals, amounts 293/293, types 81/81, keys
30/30, sign 18/18, secp256k1 40/40, tx-ID 4/4, X-address
103/103, RIPEMD-160 9/9, codec 15/15, and the xrpl.js fixture
check at 18/18 encodes, 157/157 rendered lines, 18/18
re-encodes.

Reliable Transaction Submission binds the next batch, not
this one: nothing in Batch C submits. The prepare and
reconcile states stay distinct in the design notes, and an
unknown outcome will never trigger an automatic replacement
when submission arrives.

## Run the checks

- `blood check` and `blood test` at the repo root. Set the secp
  library path first, per the piece 5 note.
- The Python checks sit in `crosscheck/`. Each script names its
  corpus and its oracle. Each one prints AGREE with a count, or
  DISAGREE with the differing fields.
- The court standard is agreement. A piece is done when the Blood
  tests pass and the independent check agrees.
