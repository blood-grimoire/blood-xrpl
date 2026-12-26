# Xahau testnet enablement record — Batch D.2

Definitions do not prove a shared type is enabled on Xahau.
Enablement is an amendment fact. This record is what the
network itself reported, and how the Batch D.2 claims are
scoped from it.

## The query

- Node: `https://xahau-test.net/` (Xahau testnet, network_id
  21338), POST JSON-RPC with a browser User-Agent header (the
  node 403s without one from this VM).
- Commands: `feature` with no feature name (the node's full
  amendment list), and `server_info`.
- Time: 2026-12-26, about 04:42 UTC (node clock
  2026-Dec-26 04:42:55 UTC).
- Node build: `2026.10.16-tmp-dev`. Validated ledger 15247326,
  hash `9D76E79420BB6D75EF9191BE88BB3EE344B3C0A6AAB566401F05BAA63E4C552B`.
- The raw `feature` answer stands at
  `crosscheck/xahau_feature_record.json`: 117 amendments,
  91 reported enabled, 26 reported not enabled.

## Families the network reports enabled

A type family is claimed **enabled on Xahau testnet** only
where a named amendment in the node's answer maps to it:

| Family | Amendment(s) reported enabled |
| --- | --- |
| SetHook, Invoke (Hooks) | Hooks, HooksUpdate1, HooksUpdate2, HookCanEmit, NamedHooks, ExtendedHookState |
| Import | Import, ZeroB2M |
| ClaimReward | BalanceRewards, IOURewardClaim |
| CronSet, Cron | Cron |
| SetRemarks | Remarks |
| Remit | Remit |
| SetManifest | OnChainManifests |
| URIToken (Mint, Burn, Buy, CreateSellOffer, CancelSellOffer) | URIToken |
| OracleSet, OracleDelete | PriceOracle |
| Clawback; AMMClawback | Clawback; AMMClawback |
| CheckCreate, CheckCash, CheckCancel | Checks |
| DepositPreauth | DepositPreauth |
| TrustSet DeepFreeze flag | DeepFreeze |

## Families the network reports NOT enabled

| Family | Amendment reported not enabled |
| --- | --- |
| EscrowCreate, EscrowCancel, EscrowFinish | Escrow |
| PaymentChannelCreate, PaymentChannelFund, PaymentChannelClaim | PayChan |
| NFToken family (Mint, Burn, CreateOffer, AcceptOffer, CancelOffer, Modify) | NonFungibleTokensV1, NonFungibleTokensV1_1 (the base NFT amendments; several fix* NFToken amendments report enabled, but the base amendments do not) |
| Multisign assembly as a network feature | MultiSign |

## Everything else: serialization only

Every other type the Xahau profile prepares — Payment,
AccountSet, AccountDelete, OfferCreate, OfferCancel,
TrustSet (base), SignerListSet, TicketCreate, SetRegularKey,
the AMM family beyond AMMClawback, the DID family, the
Credential family, the MPToken family, the XChain family,
PermissionedDomain, the pseudo-transactions, and the rest —
carries **no enablement claim**. No amendment name in the
node's answer maps to it, so preparation for those types is
claimed as serialization only: prepared does NOT mean
network-accepted. The laboratory prepares; the claims stay
scoped. Preparation is not blocked on enablement either.

This record is a point-in-time testnet read-back. It says
nothing about Xahau mainnet, and it expires as amendments
move; re-read the node before relying on it again.
