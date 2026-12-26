# xrpl.js fixture vectors — provenance

`data-driven-tests.json` is the data-driven test fixture file of
`ripple-binary-codec`, the binary codec package of xrpl.js.

- Source: https://raw.githubusercontent.com/XRPLF/xrpl.js/main/packages/ripple-binary-codec/test/fixtures/data-driven-tests.json
- Retrieved: 2026-12-25
- License: the xrpl.js project license (Apache-2.0 / ISC per file).

The file is vendored so the cross-check runs without a network
fetch. `crosscheck/jsfixtures.py` consumes the `whole_objects`
section: 18 transaction JSON documents, each with its unsigned
binary serialization (`blob_with_no_signing`) as produced by the
JavaScript codec.
