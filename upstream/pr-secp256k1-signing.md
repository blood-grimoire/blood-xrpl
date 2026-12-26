# pkg/secp256k1: add secret-key and signing surface

Extends `pkg/secp256k1` with the secret-key/signing surface the package did not bind: `secp256k1_ec_seckey_verify`, `secp256k1_ec_pubkey_create`, and `secp256k1_ecdsa_sign`, plus `secp256k1_context_randomize` as hardening. The FFI allowlist grows from 14 to 18 symbols.

API additions, in the package's existing style:

- `SecretKey` (32 bytes; length checked at construction, curve validity established by `SecretKey.validate` and re-checked at every consuming entry point)
- `Context.open_signing()` — a sign+verify context (0x0301). The signing entry points require the sign bit, and the docs state the illegal-argument caveat for verify-only contexts.
- `Context.randomize(ctx, seed)` — documented for use while the context is exclusively held, before it is shared
- `Context.derive_public_key(ctx, secret)` and `Context.sign(ctx, message, secret)` — sign passes a null nonce function pointer, selecting libsecp256k1's default RFC 6979 deterministic nonce function, and normalizes to lower-S so results always pass this package's strict `Context.verify`
- New error variants `Error.InvalidSecretKey` and `Error.SigningFailed`

One implementation note: the null nonce/entropy arguments to `secp256k1_ecdsa_sign` travel through the nullable-buffer pattern (`@ptr` with `Option<[u8]>`, `.None` at the call site), because a `std.ffi.Ptr.null()` argument traps in the FFI marshalling. A scratch build settled that on 2026-12-25, and the binding carries a comment saying so.

Why: XRPL's second signature curve is secp256k1. The verify/recover side was bound, but a Blood program could not derive a key or sign without carrying its own companion bindings (the author maintains exactly such a companion package downstream, `secp256k1-sign` in blood-xrpl). This folds that surface into the package itself.

Evidence: three new tests in `secp256k1_tests.blood`. Signing reproduces the file's existing RFC 6979 known-answer vectors byte-for-byte for secret keys 1, 2, and n-1 (compact and DER); each result passes `Context.verify`; derivation reproduces the vectors' public keys; zero and curve-order secret keys fail as `Error.InvalidSecretKey`. Local validation with Blood 0.0.23 against a local libsecp256k1 built with the recovery module: `blood check` ok, `blood lint` 0 findings, `blood test` 17/17 passed (14 existing + 3 new).
