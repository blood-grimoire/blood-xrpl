# Upstream note: what this repo would send to anomalyco/blood

Status: prepared only. Nothing in this note has been submitted.
The court sends nothing upstream without a separate ruling.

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
