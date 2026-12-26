# Design notes — Batch B and Batch C

This file holds the two design notes the adoption addendum
(`grimoire/research/exsanguination-map-addendum-2026-12-25.md`)
ruled into existence for Batches B and C: the `NetworkConfig`
struct and the transport effect. Both notes are design. The code
that exists today is named as code. The code that does not exist
yet is named as design.

## NetworkConfig

**The ruling.** Address prefixes, network IDs, and reserve and
fee defaults live in one config struct. No autofill path bakes
XRPL mainnet constants into code. The Xahau NetworkID field makes
the struct necessary, not decorative.

**The state today.** `readframe.blood` carries the struct:
`name`, `network_id`, `xaddress_version`, `reserve_base_drops`,
`reserve_increment_drops`, `base_fee_drops`, `node`. Two
constructors stand: `xrpl_testnet_config()` with the testnet's
own published parameters, and `xahau_testnet_config()` with its
network ID confirmed. Batch D.1 filled the Xahau reserve and
fee fields from the Xahau node's own read-backs (reserve base
1000000 drops, reserve increment 200000 drops, base fee 10
drops, network ID 21338). The values stand in the Xahau
constructor only; no XRPL value is inherited.

**The Batch C consequence.** Autofill, when Batch C builds it,
takes a `NetworkConfig` as an argument. The fee cushion policy
reads `base_fee_drops` from the config and the node's live fee
read-back, never from a literal in the autofill code. A network
the court has no config for is a network autofill refuses.

## The transport effect

**The ruling.** The read frame design names a formal transport
interface. Petition serves live calls through it. Mock serves
deterministic tests through it. The interface gets defined when
Batch B gets designed. This note is that definition.

**The interface.** A transport is one operation:

```
read(method, params_json) -> envelope | error_word
```

- `method` is a ledger read method name. The frame's allowlist
  holds read methods only: `account_info`, `account_lines`,
  `account_objects`, `account_tx`, `account_nfts`, `book_offers`,
  `amm_info`, `tx`, `ledger`, `fee`, `server_info`,
  `server_state`, and their read kin. No submission-shaped
  method name exists in the allowlist, so no caller of the frame
  can express a submission. The frame's read-only nature is a
  property of the allowlist, not of caller discipline.
- `params_json` is the method's parameter object as JSON text.
- The envelope carries the node's own facts: `status`,
  `ledger_index` where the method reports one, `validated`, and
  the result body. An error carries the node's own error word
  (`actNotFound`, `amMalformed`, and their kin) or one of the
  frame's words: `transport`, `bad_response`, `denied`.
- Operations classify by semantics, not by HTTP method. XRPL
  reads ride POST and stay read-only (Communion law).

**The two servings.**

- *Live.* Blood Petition's chain serves live calls: a Blood Gate
  policy judges the destination first, the parsed policy becomes
  the `pkg/http` fetch configuration, and the request rides the
  first-party HTTP package. A DENY ends the run before any wire
  contact. The Batch B spells ride this serving.
- *Deterministic.* Blood Mock serves recorded responses to the
  same operation shape, so a spell's render logic tests without
  a network. The recorded fixture in each spell's repo is its
  regression anchor. The fixture is never the headline proof;
  the headline proof is the live read against an independent
  control.

**The Blood form of the effect.** Blood 0.0.23 expresses the seam
as `needs { http.Client }` on the fetch function, with the host
`provide`-ing `http.ClientFetch(cfg)` at the call site — the
shape Census, Petition, and every Batch B spell use. A named,
user-defined effect type for transports waits on the language's
effect surface; the design does not pretend the named type
exists today. When the language grows one, the seam moves and
this note is rewritten.

**Limits that ride the transport.** A response byte cap and a
timeout bind every read. Census set the pattern: 262,144 bytes
and 20 seconds. A spell that reads pages (Holdings, Chronicle)
raises its own cap in its own chapter and says so. Retries do
not ride the transport: one read per run is the frame's shape,
and Reliable Transaction Submission discipline — which governs
writes — has no object here.

## Pagination

Marker pagination is a pure state machine in `readframe.blood`
(`walk_begin`, `walk_step`). Its laws stand in that file's
header. A spell drives the walker with the markers its reads
return and renders the walk's totals in its witness. Blood
Holdings is the first driver; its live walk over a testnet
account's objects is the walker's end-to-end proof.

## The definitions-driven codec

`fields.blood` is generated from a definitions source by
`crosscheck/gen_fields.py`. Batch B grew the generator: field
names, type names, wire classes, fixed lengths, transaction type
names, and ledger entry type names all generate from the one
source. The decoder's hand code keeps only the wire shapes.
`crosscheck/gen_diff.py` diffs two definitions sources and
reports added, removed, and changed entries, so the Batch D
Xahau delta arrives as a diff and a regeneration, not a
rewrite. A type a definitions source names but the wire table
does not stops the generator loudly.

Batch D.1 grew the generator again: it now consumes a manifest
(`crosscheck/manifest.json`) of protocol profiles, verifies
each profile's file SHA-256 and embedded definitions hash
before writing anything, and refuses on any mismatch. It emits
one module per profile: `fields.blood` for XRPL (byte-identical
to the frozen file) and `fields_xahau.blood` for Xahau, each
carrying its source identity. The profile is an explicit
immutable value (`Profile` in `decode.blood`), never a mutable
global, and the decode entry points dispatch on it. Prepare
accepts no Xahau profile yet; that is Batch D.2.

Batch D.2 threaded the same value through prepare: `TxBag`
carries its `Profile`, and bag construction, serialization,
validation, autofill, and the signing-payload paths all
dispatch on it. The agreement rule is mechanical: each
profile declares its network identity set, and autofill
refuses a NetworkConfig outside the bag profile's set and a
bag NetworkID that conflicts with the supplied identity.
Stage-2 validation under the Xahau profile derives its
required and permitted fields from the xahau-py 3.0.0
transaction models (`formats_xahau.blood`, generated; Q2
stays OPEN for SOL as an interim derivation). Enablement is
not a definitions fact: the batch's claims rest on the
testnet node's own `feature` answer, recorded in
`crosscheck/ENABLEMENT.md`. The signing boundary does not
move.
