# Xahau SetHook fixture provenance

Seven captured court SetHook transactions from Xahau testnet.
These blobs are the Batch D.1 Xahau decode corpus. A fixture that
lives only on the network is a fixture with an expiry date, so the
blobs stand captured in this repo.

- Source node: `https://xahau-test.net/` (Xahau testnet,
  network ID 21338).
- Capture date: 2026-12-26, about 04:34 UTC.
- Response shape note: this node build returns the transaction
  blob as `result.tx` (a hex string) and the metadata as
  `result.meta` (a hex string). The response carries no
  `tx_blob` field. Each `.json` file holds the full node
  response; each `.hex` file holds the blob from `result.tx`.
- Every transaction is a SetHook (transaction type 22 under the
  Xahau profile) with result tesSUCCESS, validated.

| Fixture | Ledger | Transaction hash | Blob bytes | Blob SHA-256 |
| --- | --- | --- | --- | --- |
| s3-install | 15234344 | A9919F3A376C36FF1686624B41EFD09FD0010A92745883E3714BC0AA807DA1EB | 1481 | a8e8c7b04b28a823c3368a5de5cb70c8ff270927816089dddfcfcf58c8e15bfb |
| s4-install | 15234599 | 011017066D6DE6247219E46B091CE6B30766DBB3AB1F46F3179849EB265CB345 | 2154 | f1b5b4c2c3594b6d6ed920edf9d67a4102886d777d8a5ee5d88b9465c08d6000 |
| ribcage-install | 15237857 | CC4C4947589CEC6AE8C61C3690F3FAE8D43EAE44DE1E2D677EB9B9C78F1DC632 | 4531 | 4f4d198eecb5ab0dba998b1d55d829ee4fbfea3c9f1d5ee7529315c1373de11d |
| ribcage-killswitch | 15237869 | C0F77E7D71CFACE6DB7381E43BEA4AF483EFAB132C2524D9CBA06B82A0796F3F | 4545 | a4d9403d070fe916e2bb55a3a1370fba112621f28352cd300c47a76690f963eb |
| pulse-install | 15238160 | 28B18257009F7C6287A3CF7C134EC9E07EC99FAB1CDB39630820A39711A01E1D | 4290 | de99a36e0ad76828fcb4cfe59340bcff0a46d96fdb40b4e8f06cc05da74ab5ef |
| transfusion-install | 15238370 | 64A7FBD3CE5F47E5F3BD2C40A3C2210310758975525B45C802C5811B0C302441 | 6569 | 64de9ad04010f46c5a9c6ffdaa556bcafe79c30894b7533604fea571bf367792 |
| bloodbank-install | 15238503 | A31F16A606AE7FDA3C1E8AEF7239C19D6A3898E6F3313667E7A23E6EF91E24FD | 5070 | f989eebff51370f2ebf89a3cfbf3572590a0bf3dd2c70286cf5ff2c5ab7efb93 |

The hashes in the third column are the node's own transaction
IDs from the captured responses. The blob SHA-256 values are
computed over the raw blob bytes in the `.hex` files.
