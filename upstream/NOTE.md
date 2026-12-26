# Upstream note: what this repo would send to anomalyco/blood

Status: submission attempted 2026-12-25, on Mike's ruling of the same
day ("Submit both upstream PRs now"). Both deltas stand built,
validated, and pushed as ready-to-open pull request branches on the
fork `terramike/blood`. The final step, opening the pull requests on
`anomalyco/blood`, is blocked: the connector credential can fork,
push branches, and open pull requests inside terramike's own
repositories, but GitHub answers its pull-request creation call on
`anomalyco/blood` with HTTP 404. The branches wait for a human hand
(or a broader credential) at these compare URLs:

- RIPEMD-160: branch `std-crypto-ripemd160` at commit
  `ab1e260f4ce4d9ef6064142e8ae79b67bc8a8971`, based on upstream `dev`
  at `a9d1b3d2cd4162eb693ea637dc5ec530bd9406f1`.
  https://github.com/anomalyco/blood/compare/dev...terramike:std-crypto-ripemd160
  Pull request text: `upstream/pr-ripemd160.md`.
- secp256k1 signing: branch `pkg-secp256k1-signing` at commit
  `cac270f996e7a6701c562c48380df135a8f44dbf`, same base.
  https://github.com/anomalyco/blood/compare/dev...terramike:pkg-secp256k1-signing
  Pull request text: `upstream/pr-secp256k1-signing.md`.

Upstream had not closed either gap itself when checked on 2026-12-25:
`std/crypto` carries no RIPEMD-160, and `pkg/secp256k1` binds only
the verify and recovery side.

## Addendum, 2026-12-25 evening — why the pull requests cannot open

A browser submission attempt on the evening of 2026-12-25 established
the reason the pull requests cannot be opened from this side.
`anomalyco/blood` has limited pull-request creation to repository
collaborators. The repository states the rule in its own words: "An
owner of this repository has limited the ability to open a pull
request to users that are collaborators on this repository."
Terramike is not a collaborator. The earlier HTTP 404 from the API
carries the same meaning.

Both compare pages were verified in a browser signed in as terramike:

- Branch `std-crypto-ripemd160`: 1 commit, 3 files. The page reads
  "Able to merge".
- Branch `pkg-secp256k1-signing`: 1 commit, 5 files. The page reads
  "Able to merge".

The deltas stand ready on the fork. Opening the pull requests now
requires one of three things. An upstream owner grants collaborator
access. An upstream owner lifts the restriction. Or Mike chooses
another route: an issue, or a direct word to the maintainers. No
further submission step stands open to the court until one of those
things happens.

Validation, with the court's pinned Blood 0.0.23: the RIPEMD-160
files check clean, lint at 0 findings, and pass 2 of 2 tests covering
all 9 published vectors. The secp256k1 package, with the delta folded
into upstream's own files, checks clean, lints at 0 findings, and
passes 17 of 17 tests (the 14 upstream tests plus 3 new signing
tests) against a local `libsecp256k1` with the recovery module.

Blood is MIT, copyright Anomaly. The court builds on it under that
license and prefers to hand fixes back. Two deltas in this repo are
upstream-shaped. Each one stands alone. Each one is small.

## Delta 1: RIPEMD-160 for std/crypto

- The file `ripemd160.blood` at the repo root is a pure-Blood
  RIPEMD-160. It uses no FFI. It uses no unsafe code.
- The upstream-shaped form moves the file to `std/crypto/` and
  renames the entry point to the `std.crypto` namespace form the
  neighboring hash files use.
- The test vectors are the published RIPEMD-160 known answers. They
  include the empty string and the million-a vector. The tests sit
  in `ripemd160_tests.blood`.
- The motive is XRPL. An XRPL account ID is
  RIPEMD-160 of SHA-256 of the signing public key. The digest is the
  one common hash the std crypto set lacks.
- The court cross-checked the Blood output three ways. The
  published vectors, Python hashlib, and the Blood driver agree on
  all 9 vectors.

## Delta 2: the secp256k1 signing symbols for pkg/secp256k1

- The upstream package binds the verify and recovery side. It does
  not bind three symbols. The delta adds them to the FFI allowlist:
  `secp256k1_ec_seckey_verify`, `secp256k1_ec_pubkey_create`, and
  `secp256k1_ecdsa_sign`. One more symbol is hardening:
  `secp256k1_context_randomize`.
- The sign context flag is `SECP256K1_CONTEXT_SIGN`. Its value is
  0x0201. The verify flag is 0x0101. A combined context takes
  0x0301. The values come from `secp256k1.h`. Bit 0 is the context
  type bit. Bit 8 is the verify bit. Bit 9 is the sign bit.
- `secp256k1_ecdsa_sign` takes a null nonce function pointer. The
  null selects the library default. The default is the RFC 6979
  deterministic nonce function. XRPL requires deterministic
  signatures, so the default is the correct choice.
- Low-S normalization needs no new symbol.
  `secp256k1_ecdsa_signature_normalize` is already bound upstream.
- The court's companion package `secp256k1-sign/` carries the full
  working form. It mirrors the upstream package structure. An
  upstream pull request would fold the same symbols and wrappers
  into `pkg/secp256k1` instead, in that package's own style.
- One Blood-side finding rides with the delta. A
  `std.ffi.Ptr.null()` argument traps in the FFI marshalling. The
  nullable-buffer pattern carries the null instead: an `@ptr`
  parameter of type `Option<[u8]>`, with `.None` at the call site.
  A scratch build settled the point on 2026-12-25.

## What is not upstream material

- The XRPL layer stays with the court. Key derivation, the codec,
  and the signing glue are XRPL concerns, not language concerns.
  They live in this repo and in `secp256k1-sign/` by design.
- No part of this repo asks upstream to carry XRPL semantics.
