# xahau.js fixture provenance

Fixture files fetched as DATA from the pinned xahau.js head —
no git operation ran inside any clone of that repository.

- Source repo: `Xahau/xahau.js`, branch `main-xahau`.
- Pinned head: `5b8e3904aaa69e0b115fc7a4f1207f67bc94f5b7`
  (the same pin as `crosscheck/manifest.json`).
- Upstream path: `packages/xahau-binary-codec/test/fixtures/`.
- Retrieval: raw file URLs at the pinned head, 2026-12-26.
- Files: `remit-tx.json` + `remit-binary.json` (a Remit
  transaction and its serialized form), `unl-report.json` +
  `unl-report-binary.json` (a UNLReport pseudo-transaction and
  its serialized form).
- SHA-256: remit-tx.json
  `33f40c3935ec23cd5a9b26985257237ddaffeabd292a45fb795bae320adc5f07`;
  remit-binary.json
  `703d68f1c854324c56dee176af7333d5301c63a137d57d6c8ae17392a303bdf6`;
  unl-report.json
  `bd16f91f6dd8cbb3139fea33d3ccdb4c868350a195cea04e6900743a5a28b06e`;
  unl-report-binary.json
  `5b2e06d882ee574d5bf468ae5e8ba71540e219cf703528bf2d6e10636f7b3488`.

The pinned codec fixture corpus (`data-driven-tests.json`,
`codec-fixtures.json` at the same head) carries no SetHook,
CronSet, SetRemarks, or SetManifest transaction fixture. The
SetHook package therefore judges constructed variants against
xahau-py inside its valid surface and against the pinned
definitions, and says so per case in `xahau_sethook.py`.
