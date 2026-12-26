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
`caps: []` and `deps: []`. The compiler checks that declaration
for Blood code. That check is capability enforcement at the
compiler level. It is not operating-system confinement. It
sandboxes no process and walls off no memory. The secp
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
- Secret handling, stated plainly: secret bytes cross into
  native calls. The compiler capability check covers Blood
  code. It does not confine native code at the operating
  system level. Blood does not sandbox foreign C code. The
  wrapper does not wipe Blood-side buffers.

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
the SMT prefix, the signing form with TxnSignature removed,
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
Batch C.1 states the rule in full. DeliverMax is the XRPL
JSON API v2 name for the serialized sfAmount field. It is
not a separate binary field. This package adds no synthetic
DeliverMax field. The adapter rule stands here for any
future API adapter. An adapter that ever accepts DeliverMax
normalizes it to Amount. The adapter rejects input that
carries both names. This batch builds no adapter.

The same bag proves TrustSet, the Clawback form of TrustSet,
AccountSet with its flag and domain fields, SetRegularKey,
SignerListSet, TicketCreate, DepositPreauth, AccountDelete,
OfferCreate with the sell flag, and OfferCancel — each byte
for byte against the oracle. `claim_payload` builds the
payment-channel claim signing bytes, and the package signature
over them matches the oracle's. `account_delete_blockers`
names the blockers it finds among the supplied facts. The
check examines six conditions: the sequence window, open
escrows, open payment channels, open checks, NFT pages, and
trust lines. Batch C.1 pins the sequence window wording and
records the conditions the check does not examine. The
Batch C.1 section below carries both records. An empty
blocker list means no blocker found among the supplied,
supported facts. It never means deletion is safe or
guaranteed.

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

## Batch C.1 — TxBag invariants, checked autofill, multisign hardening

Batch C.1 ran on 2026-12-25. It closes BG-07, BG-08, and
BG-09. It makes three documentation corrections. It freezes
the regression baseline for Batch D in `BASELINE.md`.

### BG-07 — TxBag invariants in two stages

Validation now stands in two stages. Stage 1 is wire
construction. It checks field codes, lengths, ordering,
encoding, and composite structure. Stage 2 is transaction
validation. It checks required fields, permitted fields per
transaction type, transaction-specific constraints, network
rules, and signature state. `bag_validate_wire` runs stage 1.
`bag_validate_tx` runs stage 1 and then stage 2.
`bag_serialize` requires `bag_validate_tx`.

The gate binds every construction path. The `TxBag.fields`
vector stays public. A bag built by writing that vector
directly faces the same gate as a bag built through the
adders. Stage 1 parses every composite value as a strict
field stream. A closing marker alone does not pass. Stage 1
also enforces the AccountID length on every path. An
AccountID value stands at exactly 20 bytes. The raw
`bag_add` path refused a wrong length only through the typed
adder before this batch. It refuses on its own now.

The permitted-field lists cover the Batch C working set.
The types are Payment, TrustSet, Clawback, AccountSet,
SetRegularKey, SignerListSet, TicketCreate, DepositPreauth,
AccountDelete, OfferCreate, and OfferCancel. Stage 2 makes
no permitted-field claim for a type outside that set. The
common checks still bind those types.

Counted results stand in the verdicts below. A duplicate
field inserted directly into the vector refuses. An invalid
AccountID length through the raw API refuses. A malformed
nested object with a valid closing marker refuses. A wrong
wire type through a typed adder refuses. A field known to
the codec but invalid for the transaction type refuses at
stage 2. Canonical serialization and strict decode agree
byte for byte.

One defect fell out of the new stage 1 code during the
batch. The first stage 1 pass treated repeated array
element codes as duplicate fields. Array elements repeat
one field code by structure. The check now scopes the
duplicate rule to field scopes. Array elements validate one
by one. The combine tests caught the defect before the
batch closed.

### BG-08 — Checked arithmetic, network identity, delete blockers

Autofill now checks every arithmetic step before it runs.
The fee step checks the product of the base fee and one
plus the signer count against the u64 bound. The
LastLedgerSequence step checks the ledger index plus 20
against the u32 bound. The blocker check compares the
sequence window in u64. No addition or multiplication in
the fill path runs unchecked.

Boundary results stand counted below. The maximum u32
ledger index refuses the fill. A ledger index of
4294967275 fills with a LastLedgerSequence of 4294967295.
A maximum u64 fee input refuses. A fee input of 2^63 with
one signer refuses at the checked multiplication. A native
amount of 2^62 minus 1 drops passes. A native amount of
2^62 drops refuses. A signer count of zero prices the fee
at the base fee. A signer count of 33 refuses. A signer
list holds at most 32 members under the current XRPL
documentation. No multisigned transaction can carry more.

Caller-supplied values keep the standing rule. Autofill
never overwrites a field the caller set. One conflict now
refuses. The network_id argument carries the network
identity of the supplied ledger facts. A bag NetworkID that
conflicts with that identity refuses the fill. A bag
NetworkID that matches stands. A bag with no NetworkID
takes the supplied identity. Autofill never overwrites a
NetworkID.

The AccountDelete blocker audit pins one source. The
source is the Deleting Accounts page on xrpl.org. The page
was read on 2026-12-25. Its sequence wording states that
the account Sequence number plus 255 must be less than or
equal to the current ledger index. This package implements
that wording. The blocker stands when sequence plus 255 is
greater than the ledger index. At sequence 100 the window
opens at ledger index 355. The historical amendment
description in XLS-0007 used a different boundary wording.
It stated that the Sequence must stand at least 256 less
than the current ledger sequence. The two wordings differ
at one ledger. The chapter records both. The code follows
the current documentation.

The blocker check examines six conditions. The sequence
window. Open escrows. Open payment channels. Open checks.
NFToken pages. Trust lines. The current documentation
names further conditions that the check does not examine.
The unexamined conditions are these. The 1000 object
limit. The NFT remint window. Minted NFTs that stand
unburned. Reserve sponsorships in either direction. The
Bridge entry type. The PermissionedDomain entry type. The
MPToken entry type. The MPTokenIssuance entry type. The
Vault entry type. The two XChainOwned claim ID entry
types. The transaction cost condition. Destination-side
conditions. The supplied facts carry no field for any of
those conditions. An empty blocker list means no blocker
found among the supplied, supported facts. It never means
deletion is safe. It never means deletion is guaranteed.

### BG-09 — Multisign hardening and the classifier

The combine path now refuses each defective shape by name.
A missing SigningPubKey refuses. The field must stand
present and empty. A non-empty SigningPubKey refuses. Zero
signer entries refuse. A missing signer account refuses. A
missing signature refuses. A malformed signature refuses at
the entry validation stage. A repeated signer account
refuses. Two blobs over different underlying transactions
refuse. Permutations of a valid signer set give identical
combined bytes. A single-bit class mutation of the signed
base fails signature verification in the cross-check.

The entry validation stage checks signature shape. An
Ed25519 key takes a 64-byte signature. A secp256k1 key
takes a DER signature with a consistent length structure.
Shape is not verification. This package verifies no
multisign signature in the assembly path.

The signing form now reads generated metadata.
`crosscheck/gen_fields.py` emits `field_is_signing` from
the pinned xrpl-py 5.2.0 definitions. Each serialized field
carries an isSigningField flag in those definitions.
`bag_signing_fields` keeps the signing fields only. No
hand-maintained exclusion list exists in the package.
`fields.blood` regenerated at the same counts as Batch C.
The file holds 351 field names, 31 types, 82 transaction
types, and 31 ledger entry types, with 0 collisions.

This batch builds the shared signature-state classifier in
this package. The classifier is `signature_state` over a
bag and `signature_state_blob` over a serialized blob. The
answer is one word: unsigned, single_signed, multisigned,
or malformed. Ward and Covenant consume or mirror this
classifier. The classifier reads byte shape only. Byte
assembly cannot establish signer authorization. Byte
assembly cannot establish that a key belongs to a signer
account. Byte assembly cannot establish that a signer set
meets a quorum. The Batch C live testnet receipt stands as
evidence for its tested case only.

### Documentation corrections

Three corrections land in this batch. The `prepare.blood`
module header now states the DeliverMax rule. DeliverMax
is an XRPL JSON API v2 name for the serialized sfAmount
field. It is not a separate binary field. No synthetic
field exists. The adapter rule stands in the full Payment
section above. The comment above `bag_signing_hash` now
keeps the three digests distinct. The transaction ID
digest uses the TXN prefix, 0x54584E00. The single
signature payload uses the STX prefix, 0x53545800. The
multisignature payload uses the SMT prefix, 0x534D5400.
The multisign section above now reads SMT where it read
STM. A sweep for the CAST verdict phrase found no instance
of "CAST — built and verified" in this repo. The phrase
stands nowhere here, so no line needed that change. A
second sweep corrected every line that blurred compiler
capability enforcement with operating-system confinement.
The layout note, the piece 5 secret handling note, the
read frame header, the secp companion notes, and
`blood-resource.json` now state the boundary in the same
words. The compiler checks the caps declaration for Blood
code. That check is not an operating-system sandbox.

### The verdicts

`blood check` ok. `blood lint` 0 findings. The one recorded
`clone_in_loop` allowance in `blood-lint.json` stands
unchanged. No new allowance stands. `blood test` 75/75.
The count stood at 57 before the batch. This batch adds 18
tests.

The prepare cross-check (`crosscheck/prepare.py`) stands at
70/70 AGREE. The count stood at 46 before the batch. This
batch adds 24 checks. The new checks cover the stage 1 and
stage 2 refusals, the fill boundaries, the network identity
rule, a third signer with a permuted combination, the
mutation verification failure, five classifier states, and
the two new combine refusals. The blocker cases moved to
the pinned wording. One case pins the exact boundary at
sequence 100 and ledger index 355.

The sampled sweep (`crosscheck/prepare_sweep.py`) stands at
400 sampled checks with 0 failed. Sampled evidence is not a
proof, and this chapter calls it sampled.

Every prior suite re-ran and stands at its recorded count:
decode 188/188 with 5/5 adversarial refusals, amounts
293/293, types 81/81, keys 30/30, sign 18/18, secp256k1
40/40, tx-ID 4/4, X-address 103/103, RIPEMD-160 9/9, codec
15/15, and the xrpl.js fixture check at 18/18 encodes,
157/157 rendered lines, 18/18 re-encodes.

`BASELINE.md` freezes this evidence as the named XRPL
regression baseline. Batch D's Xahau delta must not regress
it.

## Batch D.1 — Xahau definitions as a protocol profile

Batch D.1 lands the Xahau definitions as a second protocol
profile beside the XRPL profile. It covers migration stages
1 to 3 of the Batch D reconnaissance. Decode speaks both
profiles. No prepare path accepts the Xahau profile yet;
that is Batch D.2. The signing boundary does not move.

### The manifest and the pins

The generator (`crosscheck/gen_fields.py`) now consumes a
manifest (`crosscheck/manifest.json`). Each profile is a
manifest entry naming its source file, source repo, source
revision, expected file SHA-256, and expected embedded
definitions hash. The generator verifies both digests for
every profile before it writes any output and refuses with
a non-zero exit on any mismatch, for either profile.

The XRPL entry pins the xrpl-py 5.2.0 definitions: file
SHA-256 `dbd5c60a3b0fffa6c88a71414c5a0e8225192c90161886fe552
d70f17e8cf2ff`, embedded hash `0F89957938A9185335A2ACD799ED
DF3965F349E2E482A0CDD97094A1E4DB9FE7`. Stage 1 proof: the
regenerated `fields.blood` is byte-identical to the frozen
file, SHA-256 `f69a825ed9d4782818b3be19ac32187558e2c52fb03
a505efcef43b8ae58ed05` before and after regeneration.

The Xahau entry pins the Xahau definitions at
`crosscheck/definitions-xahau.json`: repo `Xahau/xahau.js`,
branch `main-xahau`, revision `5b8e3904aaa69e0b115fc7a4f120
7f67bc94f5b7`, file SHA-256 `7134778d8fc8022cd3d67a284f820
f0a420d4129cb44a4e6aee61015b545243d`, embedded hash
`AA69AADBA31B840D428278BD98D5EE663F05659AE7E62B713A53471E4
2476C9`. Open question Q1 stands: the pin names the
main-xahau head definitions, not the `xahau@4.3.0` /
`xahau-binary-codec@2.3.1` release definitions. The pin
changes only on a recorded ruling, never silently.

### The Xahau module

The generator emits `fields_xahau.blood` beside
`fields.blood`, with the same table shapes under the
`_xahau` function suffix and its source identity as
constants in the file. The module holds 338 field names,
29 types, 76 transaction types, and 37 ledger entry types,
with 0 collisions. The definitions file itself counts 350
field entries, 29 types, 77 transaction types, and 38
ledger entry types; the tables drop the non-serialized
entries and the `Invalid` entries at code -1, the same rule
the XRPL module follows. The generated signing-field table
is `field_is_signing_xahau`.

Every type the Xahau definitions name stands in the shared
wire table, so no type stopped the generator. The class-8
types (named, refused on the wire) in this profile are
Done, Issue, LedgerEntry, Metadata, NotPresent, Number,
Transaction, Unknown, Validation, and XChainBridge. The
Xahau definitions lack Int32 and Int64, and no Xahau field
references either, so the Xahau wire table emits no entry
for them.

### The profile value

`Profile` in `decode.blood` is an immutable enum value with
two variants, XRPL and Xahau. The decode entry points take
it as an argument: `decode_blob_p`, `reencode_fields_p`,
`render_fields_p`, and `field_is_signing_p` dispatch into
the named profile's generated tables for field names and
codes, transaction type codes, ledger entry types, the
VLEN set, and signing-field classification. No mutable
global profile exists anywhere in the package. The
un-profiled entry points delegate with the XRPL profile,
so existing callers keep their behavior. A top-level
TransactionType or LedgerEntryType code the named profile
does not assign refuses the whole decode under the profile
entry points.

### The inspection decode

`decode_blob_inspect_p` (and its un-profiled form
`decode_blob_inspect`) decodes under a named profile
without the admission gate. A top-level TransactionType or
LedgerEntryType code the profile does not assign does not
refuse the decode on this path. The fields come back for
classification. Structural faults still refuse: a
truncated field, a bad wire class, and trailing bytes
after the object all return None, exactly as the gated
entry points refuse them.

This surface is judge-facing. A strict judge must see the
fields of a blob whose type code the profile does not
assign, because naming that defect is the judge's own
verdict to give. Blood Ward's strict profile is the first
such judge. The rule stands plainly: inspection decode
returns fields for classification; it never makes a blob
valid, and no serialization or prepare path accepts its
output as a validated bag. The gated entry points keep
their refusal unchanged.

The history stands in the Batch D record. Batch D taught
the gated decode to refuse unknown-type blobs whole, and
the refusal took Ward's `strict_unknown_type` verdict
with it. Mike's ruling of 2026-12-25 restored the
classification: strict judges read through the inspection
path.

### The Xahau decode proof

The corpus is seven captured court SetHook transactions
from Xahau testnet, held at `crosscheck/fixtures-xahau/`
with `PROVENANCE.md` recording the source node, capture
date, ledgers, and hashes. `crosscheck/xahau_decode.py`
drives them through the built driver. Under the Xahau
profile, 42/42 checks agree across the 7 blobs: each
decodes as TransactionType SetHook (code 22) with its Hooks
array, Hook objects, and CreateCode, and re-encodes
byte-identical to the captured blob. HookParameters,
HookOn, and HookNamespace lines stand present where the
installs carry them: all three in five blobs, HookOn and
HookNamespace in the S3 and S4 installs. Under the XRPL
profile, 7/7 blobs refuse whole: code 22 stands unassigned
in the XRPL definitions, so the refusal comes from the
profile, not from a blocklist.

### The Xahau network config

`xahau_testnet_config()` now carries the figures from the
Xahau testnet node's own server_info read-back (recon
section 6): reserve_base_drops 1000000,
reserve_increment_drops 200000, base_fee_drops 10,
network_id 21338. The constructor's node field stands as
it was. The values stand in the Xahau constructor only;
no XRPL config value is inherited, even where the numbers
agree today.

### The stage boundary and the verdicts

After D.1, decode speaks both profiles. No prepare path
accepts the Xahau profile yet: prepare, autofill, and the
signing glue remain XRPL-only until D.2. The SetHook
SH-01 to SH-20 evidence package is also D.2 work.

`blood check` ok. `blood lint` 0 findings, the one
recorded `clone_in_loop` allowance unchanged. `blood test`
76/76; the count stood at 75 before the batch, and the
batch adds one profile test. Every cross-check suite
stands at or above its `BASELINE.md` count, and the new
Xahau decode suite stands at 42/42 with 7/7 XRPL refusals.

## Run the checks

- `blood check` and `blood test` at the repo root. Set the secp
  library path first, per the piece 5 note.
- The Python checks sit in `crosscheck/`. Each script names its
  corpus and its oracle. Each one prints AGREE with a count, or
  DISAGREE with the differing fields.
- The court standard is agreement. A piece is done when the Blood
  tests pass and the independent check agrees.

## Batch D.2 — Xahau transaction preparation and the SetHook evidence package

Batch D.2 lands migration stages 4 and 5 of the Batch D
reconnaissance. Prepare now speaks both profiles. The
SetHook evidence package (SH-01 to SH-20) stands as its own
cross-check suite. The signing boundary does not move:
prepare produces UNSIGNED transactions and signing payloads
only. No submission code stands added, no signer stands
added, no spell changes, no MCP changes.

### Prepare under a profile

`TxBag` carries its `Profile` from construction onward. The
profile is an explicit immutable value in the bag, never a
mutable global, and every prepare lookup — field name, field
code, field type, wire class, fixed length, transaction
type code, signing classification — dispatches on the bag's
profile into that profile's generated tables. No code in
the prepare path reads a profile-blind literal.

The counts, probed through the driver over both
definitions: the XRPL profile carries 82 transaction types
and refuses the 18 Xahau-only types by absence (codes 22,
93, and 99 stand unassigned there). The Xahau profile
carries 76 transaction types and refuses the 24 XRPL-only
types by absence. The shared types prepare under their
profile's codes: 23 of them carry a different code on
Xahau, and the code always comes from the profile's table.
(The recon's count of 59 shared names includes the
`Invalid` placeholder both definitions carry at code -1;
the probe over real types counts 58 shared, 18 Xahau-only,
and 24 XRPL-only, a union of 100.)

One wire shape stands named explicitly in both profiles.
XChainBridge (type 25 in both) carries an object value
exactly as STObject does, but the definitions place it
outside the generated wire table (class 8). `decode.blood`
and `prepare.blood` name that one shape so the XChain types
can prepare; every other class-8 type still refuses. The
bridge's Issue fields (LockingChainIssue, IssuingChainIssue)
remain class 8 and refuse; the cross-check's
XChainCreateClaimID case carries a door-only bridge, and
says so.

### Profile and NetworkConfig agreement

Each profile declares its network identity set: XRPL
admits 0, 1, and 2; Xahau admits 21337 (mainnet) and 21338
(testnet). `autofill` refuses a NetworkConfig whose
network_id stands outside the bag profile's set, before any
field is filled. Under the Xahau profile the config's
network_id is a wire value: a bag that already carries a
conflicting NetworkID refuses the fill, and autofill never
overwrites a NetworkID. This extends the Batch C.1 BG-08
rule and gives SUB-05 its mechanical check: the profile
travels with the bag from preparation onward, so a network
change after evaluation changes the carried value. A label
that names a transaction also names its profile:
`bag_label` renders "SetHook [profile Xahau]".

### Enablement honesty

Preparation under the Xahau profile is a serialization
claim only. Definitions presence is not enablement. The
batch queried the Xahau testnet node directly (the
`feature` command, 2026-12-26 about 04:42 UTC, validated
ledger 15247326): 117 amendments, 91 reported enabled, 26
reported not enabled. The raw answer stands at
`crosscheck/xahau_feature_record.json`; the family mapping
stands at `crosscheck/ENABLEMENT.md`. Families the network
reports enabled (Hooks, Import, ClaimReward, Cron, Remarks,
Remit, OnChainManifests, URIToken, PriceOracle, Clawback,
Checks, DepositPreauth) may be claimed enabled on testnet
with that receipt. Families the network reports NOT enabled
(Escrow, PayChan, the NFToken base amendments, MultiSign)
and every family no amendment name maps to carry no
enablement claim: prepared does NOT mean network-accepted.
Preparation is not blocked on enablement either.

### Q2 — the Xahau formats source, interim derivation

The Xahau definitions carry no TRANSACTION_FORMATS, so
stage-2 required-field and permitted-field validation
under the Xahau profile needed a formats source from
elsewhere. The derivation stands in
`crosscheck/gen_xahau_formats.py`, run against xahau-py
3.0.0's transaction models: the models' dataclass fields
give each type's permitted set, and the fields the models
mark required give the required set. It covers 55 of the
77 Xahau definitions types. The generated table is
`formats_xahau.blood`; the derivation record is
`crosscheck/xahau_formats.json`. (Two counts in the recon
materials name different xahau-py surfaces, and this
chapter keeps them distinct: xahau-py's codec definitions
name 43 transaction types — its encoding surface — while
its transaction models cover 55 of the Xahau definitions
types. The formats derivation uses the models; the
cross-check oracles use the codec only inside its 43-type
surface.) Types the derivation does not cover — CronSet,
SetRemarks, SetManifest, the Credential family, the
MPToken family, NFTokenModify, PermissionedDomain, the
pseudo-transactions, and the rest of the 22 — carry stage-1
wire validation plus profile type and field existence only,
with this limitation named beside them here. Q2 stays OPEN
for SOL; the derivation is the interim answer, not a
silent decision. xahau-py is an oracle, never a runtime
dependency; it also cannot share a site-packages with
xrpl-py 5.2.0 (websockets below 12 against 15 and above),
so it stands installed in its own venv at
`~/workspace/tools/xahau-venv`, read through PYTHONPATH by
the system interpreter.

### The SetHook evidence package

`crosscheck/xahau_sethook.py` runs SH-01 to SH-20, each
case with its expected result named before the run and its
fixture source named in the script. All 20 cases pass, 50
checks counted per case. The court blobs judge SH-01,
SH-05, and the court halves of SH-07 and SH-08. Constructed
variants judge against xahau-py inside its valid surface
(SetHook stands in it, code 22 in both sources); the
wrong-length and oversize shapes judge against the
reference encoder in `crosscheck/xahau_ref.py` (pinned
definitions, own implementation). The pinned xahau.js
fixture corpus carries no SetHook fixture at the pinned
head; `crosscheck/fixtures-xahau-js/PROVENANCE.md` records
that, and the Remit and UNLReport fixtures vendored there
judge their cases in the prepare cross-check instead.

The size boundaries stand named before construction.
CreateCode: 65,535 bytes, from the Xahau Hooks
documentation (maxHookWasmSize returns 0xFFFF, checked in
preflight; docs.xahau.tools, CreateCode field page, read
2026-12-26). Hooks array: 10 entries, from the Xahau
documentation of Hook chains. SH-14's total boundary is
the largest total constructible under those two caps
together — 10 Hook entries each carrying a 65,535-byte
CreateCode, about 655 kilobytes of transaction — because
no separate documented total-transaction byte cap stands
in the sources read; the package names the composed
boundary under its true name rather than inventing one.
The stage-2 SetHook rules in `prepare.blood` implement
exactly the package's refusals: both CreateCode and
HookHash refuse, neither refuses, a HookHash off 32 bytes
refuses, a HookApiVersion other than 0 refuses, a
CreateCode past 65,535 bytes refuses, an eleventh Hook
refuses.

SH-16 records one nuance in the open. The pinned Xahau
definitions flag the EmittedTxn field itself
isSigningField true. The exclusion the case proves stands
at the prepare layer: the signature carriers (TxnSignature,
Signers, Signature, MasterSignature) are non-signing in
the generated Xahau table, and an EmittedTxn field cannot
enter a prepared SetHook at all — stage 2 refuses it — so
it can never reach a signing payload.

Serialization evidence only. A correctly serialized
SetHook transaction does NOT establish that its Hook code
is safe to deploy (SOL section 8.2). No safety claim
stands anywhere in this package.

### The prepare cross-check growth

`crosscheck/xahau_prepare.py` stands at 127/127 AGREE. It
covers one preparable case per Xahau-only type family
(SetHook, Invoke, Import, ClaimReward, CronSet, SetRemarks,
Remit, SetManifest, URITokenMint, URITokenBurn,
URITokenBuy), the shared types under shifted codes (DIDSet
58, OracleSet 60, MPTokenIssuanceCreate 63,
CredentialCreate 67, XChainCreateClaimID 50), refusal cases
in both directions, a bag-opening probe over every Xahau
definitions type, and the agreement-check refusals and the
matching fill. Each case names its oracle: xahau-py inside
its valid surface, the xahau.js fixtures at the pinned
head (Remit, UNLReport), or the reference encoder.

### The verdicts

`blood check` ok. `blood lint` 0 findings, the one
recorded `clone_in_loop` allowance unchanged, no new
allowance. `blood test` 83/83; the count stood at 76 after
Batch D.1, and this batch adds 7 tests. Every
`BASELINE.md` suite stands at or above its frozen count,
and the D.1 Xahau decode suite stands at 42/42 with 7/7
XRPL refusals. The full regression table stands in the
batch's closing report.
