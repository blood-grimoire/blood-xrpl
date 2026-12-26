# std/crypto: add RIPEMD-160

Adds RIPEMD-160 to `std.crypto` in pure Blood (no FFI, no unsafe), following the shape of the neighboring hash files: `ripemd160` / `ripemd160_into` and a `RIPEMD160_LEN` constant.

Why: RIPEMD-160 is the one common hash the std crypto set lacks. Bitcoin and XRPL account IDs are RIPEMD-160(SHA-256(public key)), so any Blood program deriving those addresses currently has to carry its own implementation. This was written for an XRPL package (blood-xrpl, pinned to Blood 0.0.23) and is offered upstream so the next builder does not have to repeat it.

Evidence: `ripemd160_tests.blood` covers all 9 published RIPEMD-160 known-answer vectors, including the empty string and the million-'a' vector. The implementation was also cross-checked against Python `hashlib` on the same vectors (9/9 agree). Local validation with Blood 0.0.23: `blood check` ok, `blood lint` 0 findings, `blood test` 2/2 passed.

Scope notes: the one-shot entry point builds the padded message in memory, so it suits key-sized inputs rather than bulk data; the file claims no constant-time behavior. A `std/crypto/README.md` bullet records the 160-bit collision bound (~2^80 work).
