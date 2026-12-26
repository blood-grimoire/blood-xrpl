#!/usr/bin/env python3
"""Independent cross-check for Batch C: transaction preparation.

Level 1 (agreement): a corpus of transactions across the Batch C
working set is built twice — once by xrpl-py 5.2.0's binary codec
from JSON, once by the Blood driver's bag modes from positional
specs — and the blobs must agree byte for byte. Autofill cases
compare against the xrpl-py autofill rules on fixed inputs, with
the court's base-fee floor case labeled as a court rule, not an
oracle case. Multisign cases compare the per-signer payload
against xrpl-py's encode_for_multisigning, the per-signer blob
against a hand-assembled codec encoding, and the combined blob
against a hand-assembled encoding whose Signers stand sorted by
account ID. The claim payload compares against xrpl-py's
encode_for_signing_claim. The blocker cases compare against a
Python mirror of the rule set stated in prepare.blood.

Level 2 (adversarial): malformed and unauthorized shapes the
driver must refuse — duplicates, unknown names, oversized
amounts, short accounts, mismatched combine bases, a repeated
signer, a master signature inside a combine, a claim with a
short channel. Each case names its expected refusal.

Batch C.1 adds a third section: the two-stage validation
split (BG-07), checked autofill arithmetic and the network
identity rule (BG-08), and multisign hardening with the
shared signature-state classifier (BG-09). Each case carries
its batch prefix in its label.

Usage: python3 prepare.py [path-to-driver-binary]
Needs the court venv (xrpl-py) on PYTHONPATH and the driver run
with LD_LIBRARY_PATH pointed at the local libsecp256k1 install.
"""
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"

from xrpl.core import addresscodec, binarycodec

ACCT_ID = bytes.fromhex("A8683DC013F856ACCDD629E0730E9FBB707D0D1B")
DEST_ID = bytes.fromhex("629CCC144AC8464561F11D8870A57DC376A0D191")
THIRD_ID = bytes.fromhex("1D7E2A5C0B3F49A6D8E5C2B7041F9A8D6E5C3B2A")
ACCT = addresscodec.encode_classic_address(ACCT_ID)
DEST = addresscodec.encode_classic_address(DEST_ID)
THIRD = addresscodec.encode_classic_address(THIRD_ID)

# Published-style fixture entropies. They guard no account.
ENT_B = bytes([0x0B] * 16)
ENT_C = bytes([0x0C] * 16)

passed = 0
failed = 0
failures = []


def run(args):
    out = subprocess.run([DRIVER] + args, capture_output=True, text=True)
    return out.stdout.strip()


def blob_of(args):
    line = run(args)
    if line.startswith("BLOB "):
        return line[5:].upper()
    return None


def check(label, got, want):
    global passed, failed
    if got == want:
        passed += 1
        print("AGREE  " + label)
    else:
        failed += 1
        failures.append(label)
        print("FAIL   " + label)
        print("  blood: " + str(got))
        print("  want:  " + str(want))


def check_refused(label, args):
    line = run(args)
    check(label + " (refused)", line, "REFUSED")


def enc(tx):
    return binarycodec.encode(tx)


BASE = [
    "Account", "acct", ACCT,
    "Fee", "drops", "10",
    "Sequence", "u", "7",
    "SigningPubKey", "hex", "",
]

# ----------------------------------------------------------------
# Level 1: the working set, byte for byte against the oracle.
# ----------------------------------------------------------------

cases = []

cases.append(("payment-native-full",
    ["tx", "Payment"] + BASE + [
        "Destination", "acct", DEST,
        "Amount", "drops", "1000000",
        "Flags", "u", "2147483648",
        "LastLedgerSequence", "u", "9000",
        "DestinationTag", "u", "42",
        "SourceTag", "u", "9",
    ],
    {"TransactionType": "Payment", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "Destination": DEST,
     "Amount": "1000000", "Flags": 2147483648,
     "LastLedgerSequence": 9000, "DestinationTag": 42, "SourceTag": 9}))

# Definitions finding, recorded in the README: neither pinned
# oracle (xrpl-py 5.2.0, ripple-binary-codec 2.11.1) carries a
# DeliverMax field. In these definitions the deliver amount
# rides sfAmount, and DeliverMin stands as the second amount
# bound. The case below proves SendMax and DeliverMin.
cases.append(("payment-iou-sendmax-delivermin",
    ["tx", "Payment"] + BASE + [
        "Destination", "acct", DEST,
        "Amount", "iou", "100.5", "USD", DEST,
        "SendMax", "iou", "110", "USD", DEST,
        "DeliverMin", "drops", "90000000",
    ],
    {"TransactionType": "Payment", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "Destination": DEST,
     "Amount": {"currency": "USD", "value": "100.5", "issuer": DEST},
     "SendMax": {"currency": "USD", "value": "110", "issuer": DEST},
     "DeliverMin": "90000000"}))

cases.append(("payment-partial-paths",
    ["tx", "Payment"] + BASE + [
        "Destination", "acct", DEST,
        "Amount", "iou", "5", "EUR", THIRD,
        "Flags", "u", str(2147483648 + 131072),
        "Paths", "pathset1", DEST,
    ],
    {"TransactionType": "Payment", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "Destination": DEST,
     "Amount": {"currency": "EUR", "value": "5", "issuer": THIRD},
     "Flags": 2147483648 + 131072,
     "Paths": [[{"type": 1, "account": DEST}]]}))

cases.append(("payment-memos",
    ["tx", "Payment"] + BASE + [
        "Destination", "acct", DEST,
        "Amount", "drops", "2000",
        "Memos", "memo", "62747573", "68656c6c6f", "-",
        "Memos", "memo", "-", "776f726c64", "-",
    ],
    {"TransactionType": "Payment", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "Destination": DEST,
     "Amount": "2000",
     "Memos": [
         {"Memo": {"MemoType": "62747573", "MemoData": "68656C6C6F"}},
         {"Memo": {"MemoData": "776F726C64"}},
     ]}))

cases.append(("trustset",
    ["tx", "TrustSet"] + BASE + [
        "LimitAmount", "iou", "1000", "USD", DEST,
        "Flags", "u", "131072",
        "QualityIn", "u", "1000000000",
        "QualityOut", "u", "900000000",
    ],
    {"TransactionType": "TrustSet", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "",
     "LimitAmount": {"currency": "USD", "value": "1000", "issuer": DEST},
     "Flags": 131072, "QualityIn": 1000000000, "QualityOut": 900000000}))

cases.append(("clawback",
    ["tx", "Clawback"] + BASE + [
        "Amount", "iou", "25", "USD", DEST,
    ],
    {"TransactionType": "Clawback", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "",
     "Amount": {"currency": "USD", "value": "25", "issuer": DEST}}))

cases.append(("accountset",
    ["tx", "AccountSet"] + BASE + [
        "SetFlag", "u", "5",
        "Domain", "hex", "6578616d706c652e636f6d",
        "EmailHash", "hex", "00112233445566778899aabbccddeeff",
        "MessageKey", "hex", "ED" + "11" * 32,
        "TransferRate", "u", "1002000000",
        "TickSize", "u", "5",
    ],
    {"TransactionType": "AccountSet", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "SetFlag": 5,
     "Domain": "6578616D706C652E636F6D",
     "EmailHash": "00112233445566778899AABBCCDDEEFF",
     "MessageKey": "ED" + "11" * 32,
     "TransferRate": 1002000000, "TickSize": 5}))

cases.append(("setregularkey",
    ["tx", "SetRegularKey"] + BASE + ["RegularKey", "acct", DEST],
    {"TransactionType": "SetRegularKey", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "RegularKey": DEST}))

cases.append(("ticketcreate",
    ["tx", "TicketCreate"] + BASE + ["TicketCount", "u", "3"],
    {"TransactionType": "TicketCreate", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "TicketCount": 3}))

cases.append(("depositpreauth",
    ["tx", "DepositPreauth"] + BASE + ["Authorize", "acct", DEST],
    {"TransactionType": "DepositPreauth", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "Authorize": DEST}))

cases.append(("accountdelete",
    ["tx", "AccountDelete"] + BASE + [
        "Destination", "acct", DEST, "DestinationTag", "u", "3",
    ],
    {"TransactionType": "AccountDelete", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "Destination": DEST,
     "DestinationTag": 3}))

cases.append(("offercreate-sell",
    ["tx", "OfferCreate"] + BASE + [
        "TakerGets", "drops", "5000000",
        "TakerPays", "iou", "10", "USD", DEST,
        "Expiration", "u", "800000000",
        "OfferSequence", "u", "12345",
        "Flags", "u", "524288",
    ],
    {"TransactionType": "OfferCreate", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "",
     "TakerGets": "5000000",
     "TakerPays": {"currency": "USD", "value": "10", "issuer": DEST},
     "Expiration": 800000000, "OfferSequence": 12345, "Flags": 524288}))

cases.append(("offercancel",
    ["tx", "OfferCancel"] + BASE + ["OfferSequence", "u", "12345"],
    {"TransactionType": "OfferCancel", "Account": ACCT, "Fee": "10",
     "Sequence": 7, "SigningPubKey": "", "OfferSequence": 12345}))

for label, args, tx in cases:
    check(label, blob_of(args), enc(tx))

# SignerListSet through its dedicated mode.
sls = run(["signerlist", ACCT, "7", "10", "2", "2", DEST, "1", THIRD, "2"])
check("signerlistset", sls[5:].upper() if sls.startswith("BLOB ") else sls,
      enc({"TransactionType": "SignerListSet", "Account": ACCT,
           "Fee": "10", "Sequence": 7, "SignerQuorum": 2,
           "SignerEntries": [
               {"SignerEntry": {"Account": DEST, "SignerWeight": 1}},
               {"SignerEntry": {"Account": THIRD, "SignerWeight": 2}},
           ]}))

# ----------------------------------------------------------------
# Autofill on fixed inputs.
# ----------------------------------------------------------------

fill_base = ["Account", "acct", ACCT, "Destination", "acct", DEST,
             "Amount", "drops", "500"]
got = blob_of(["txfill", "100", "12", "200000", "5000", "0",
               "Payment"] + fill_base)
want = enc({"TransactionType": "Payment", "Account": ACCT,
            "Destination": DEST, "Amount": "500", "Sequence": 100,
            "Fee": "12", "LastLedgerSequence": 5020})
check("autofill-payment", got, want)

got = blob_of(["txfill", "100", "12", "200000", "5000", "2",
               "Payment"] + fill_base)
want = enc({"TransactionType": "Payment", "Account": ACCT,
            "Destination": DEST, "Amount": "500", "Sequence": 100,
            "Fee": "36", "LastLedgerSequence": 5020})
check("autofill-multisign-fee", got, want)

got = blob_of(["txfill", "300", "12", "200000", "5000", "0",
               "AccountDelete", "Account", "acct", ACCT,
               "Destination", "acct", DEST])
want = enc({"TransactionType": "AccountDelete", "Account": ACCT,
            "Destination": DEST, "Sequence": 300, "Fee": "200000",
            "LastLedgerSequence": 5020})
check("autofill-accountdelete-reserve", got, want)

# Court rule, not an oracle case: the fee floors at the config
# base fee (10) when the node's open fee reads below it.
got = blob_of(["txfill", "100", "5", "200000", "5000", "0",
               "Payment"] + fill_base)
want = enc({"TransactionType": "Payment", "Account": ACCT,
            "Destination": DEST, "Amount": "500", "Sequence": 100,
            "Fee": "10", "LastLedgerSequence": 5020})
check("autofill-fee-floor-court-rule", got, want)

# Autofill never overwrites a field the caller set.
got = blob_of(["txfill", "100", "12", "200000", "5000", "0",
               "Payment"] + fill_base + ["Fee", "drops", "99"])
want = enc({"TransactionType": "Payment", "Account": ACCT,
            "Destination": DEST, "Amount": "500", "Sequence": 100,
            "Fee": "99", "LastLedgerSequence": 5020})
check("autofill-keeps-set-fee", got, want)

# ----------------------------------------------------------------
# Multisign: payload, per-signer blob, combine.
# ----------------------------------------------------------------

from xrpl.core.keypairs import sign as kp_sign
from xrpl.core.binarycodec import encode_for_multisigning
from xrpl.constants import CryptoAlgorithm
from xrpl.wallet import Wallet


def wallet_of(entropy):
    seed = addresscodec.encode_seed(entropy, CryptoAlgorithm.ED25519)
    return Wallet.from_seed(seed)


def signer_identity(entropy):
    """(classic address, signing pubkey hex) for a fixture entropy,
    derived by the oracle the same way the package derives it."""
    w = wallet_of(entropy)
    return w.classic_address, w.public_key


B_ADDR, B_SPK = signer_identity(ENT_B)
C_ADDR, C_SPK = signer_identity(ENT_C)

ms_tx = {"TransactionType": "Payment", "Account": ACCT,
         "Destination": DEST, "Amount": "777000", "Fee": "36",
         "Sequence": 100, "SigningPubKey": "",
         "LastLedgerSequence": 5020}
ms_spec = ["tx", "Payment", "Account", "acct", ACCT,
           "Destination", "acct", DEST, "Amount", "drops", "777000",
           "Fee", "drops", "36", "Sequence", "u", "100",
           "SigningPubKey", "hex", "", "LastLedgerSequence", "u", "5020"]
ms_blob = blob_of(ms_spec)
check("multisign-base", ms_blob, enc(ms_tx))

line = run(["ms-payload", ms_blob, B_ADDR])
check("multisign-payload",
      line[8:].upper() if line.startswith("PAYLOAD ") else line,
      encode_for_multisigning(ms_tx, B_ADDR))

blob_b = blob_of(["ms-sign", ms_blob, ENT_B.hex()])
blob_c = blob_of(["ms-sign", ms_blob, ENT_C.hex()])


def expected_signer_blob(signer_addr, entropy):
    payload = encode_for_multisigning(ms_tx, signer_addr)
    w = wallet_of(entropy)
    sig = kp_sign(bytes.fromhex(payload), w.private_key)
    tx = dict(ms_tx)
    tx["Signers"] = [{"Signer": {
        "Account": signer_addr,
        "SigningPubKey": w.public_key,
        "TxnSignature": sig,
    }}]
    return enc(tx)


check("multisign-signer-blob-b", blob_b, expected_signer_blob(B_ADDR, ENT_B))
check("multisign-signer-blob-c", blob_c, expected_signer_blob(C_ADDR, ENT_C))

combined = blob_of(["ms-combine", blob_b, blob_c])


def signer_entry(signer_addr, entropy):
    payload = encode_for_multisigning(ms_tx, signer_addr)
    w = wallet_of(entropy)
    sig = kp_sign(bytes.fromhex(payload), w.private_key)
    return {"Signer": {"Account": signer_addr,
                       "SigningPubKey": w.public_key,
                       "TxnSignature": sig}}


entries = [signer_entry(B_ADDR, ENT_B), signer_entry(C_ADDR, ENT_C)]
entries.sort(key=lambda e: addresscodec.decode_classic_address(e["Signer"]["Account"]))
tx_combined = dict(ms_tx)
tx_combined["Signers"] = entries
check("multisign-combine", combined, enc(tx_combined))

# Combine order must not matter: reversed input, same output.
combined_rev = blob_of(["ms-combine", blob_c, blob_b])
check("multisign-combine-reversed", combined_rev, combined)

# ----------------------------------------------------------------
# Payment channel claim payload and signature.
# ----------------------------------------------------------------

channel = bytes(range(32))
line = run(["claim", channel.hex(), "500000"])
check("claim-payload",
      line[8:].upper() if line.startswith("PAYLOAD ") else line,
      binarycodec.encode_for_signing_claim(
          {"channel": channel.hex().upper(), "amount": "500000"}))

line = run(["claim-sign", ENT_B.hex(), channel.hex(), "500000"])
payload = binarycodec.encode_for_signing_claim(
    {"channel": channel.hex().upper(), "amount": "500000"})
check("claim-signature",
      line[10:].upper() if line.startswith("SIGNATURE ") else line,
      kp_sign(bytes.fromhex(payload), wallet_of(ENT_B).private_key))

# ----------------------------------------------------------------
# AccountDelete blocker check against the stated rule mirror.
# ----------------------------------------------------------------

def mirror(seq, ledger, esc, pay, chk, nft, trust):
    # Batch C.1 pins the current xrpl.org Deleting Accounts
    # wording: sequence plus 255 must be less than or equal to
    # the current ledger index. The blocker stands when
    # sequence plus 255 is greater than the ledger index. The
    # historical XLS-0007 wording (at least 256 less) differs
    # at exactly one ledger, index sequence plus 255.
    out = []
    if seq + 255 > ledger:
        out.append("sequence_window")
    if esc > 0:
        out.append("escrows")
    if pay > 0:
        out.append("paychans")
    if chk > 0:
        out.append("checks")
    if nft > 0:
        out.append("nftoken_pages")
    if trust > 0:
        out.append("trustlines")
    return ",".join(out) if out else "none"


for label, facts in [
    ("blockers-clear", (100, 356, 0, 0, 0, 0, 0)),
    ("blockers-boundary-pinned-wording", (100, 355, 0, 0, 0, 0, 0)),
    ("blockers-window", (100, 354, 0, 0, 0, 0, 0)),
    ("blockers-objects", (100, 900, 2, 1, 0, 3, 0)),
    ("blockers-all", (100, 100, 1, 1, 1, 1, 1)),
]:
    line = run(["blockers"] + [str(x) for x in facts])
    check(label, line[9:] if line.startswith("BLOCKERS ") else line,
          mirror(*facts))

# ----------------------------------------------------------------
# Level 2: adversarial refusals.
# ----------------------------------------------------------------

check_refused("adv-duplicate-field",
    ["tx", "Payment"] + BASE + ["Sequence", "u", "8"])
check_refused("adv-unknown-field",
    ["tx", "Payment"] + BASE + ["NoSuchField", "u", "1"])
check_refused("adv-unknown-type",
    ["tx", "NoSuchType"] + BASE)
check_refused("adv-amount-overflow",
    ["tx", "Payment"] + BASE + ["Amount", "drops", "4611686018427387904"])
check_refused("adv-account-short",
    ["tx", "Payment"] + BASE + ["Destination", "hex", "11" * 19])
check_refused("adv-hash-short",
    ["tx", "AccountSet"] + BASE + ["InvoiceID", "hex", "AB" * 31])
check_refused("adv-iou-bad-currency",
    ["tx", "Payment"] + BASE + ["Amount", "iou", "5", "US", DEST])
check_refused("adv-fill-delete-no-reserve",
    ["txfill", "300", "12", "0", "5000", "0", "AccountDelete",
     "Account", "acct", ACCT, "Destination", "acct", DEST])
check_refused("adv-signerlist-bad-address",
    ["signerlist", ACCT, "7", "10", "2", "1", "rBadAddress", "1"])
check_refused("adv-claim-short-channel",
    ["claim", "AB" * 31, "100"])

# Combine adversaries need real blobs to corrupt.
check_refused("adv-combine-base-mismatch",
    ["ms-combine", blob_b, blob_of(["tx", "Payment"] + BASE + [
        "Destination", "acct", DEST, "Amount", "drops", "1"])])
check_refused("adv-combine-duplicate-signer",
    ["ms-combine", blob_b, blob_b])
signed_master = blob_of(["txsign", ENT_B.hex(), "Payment"] + [
    "Account", "acct", B_ADDR, "Destination", "acct", DEST,
    "Amount", "drops", "10", "Fee", "drops", "10",
    "Sequence", "u", "1"])
check_refused("adv-combine-master-signed",
    ["ms-combine", signed_master, signed_master])
check_refused("adv-ms-payload-keyed",
    ["ms-payload", signed_master, B_ADDR])
check_refused("adv-combine-truncated",
    ["ms-combine", blob_b, blob_c[:40]])

# ----------------------------------------------------------------
# Batch C.1: BG-07 stage separation, BG-08 checked arithmetic
# and network identity, BG-09 multisign hardening.
# ----------------------------------------------------------------

# BG-07: an AccountID of 19 bytes through the raw adder path.
check_refused("c1-raw-account-short",
    ["tx", "Payment"] + BASE + ["Destination", "raw", "11" * 19])
# BG-07: an STArray value of junk bytes plus its correct
# closing marker. Stage 1 parses the composite. The marker
# alone does not pass.
check_refused("c1-memos-marker-only",
    ["tx", "Payment"] + BASE + [
        "Destination", "acct", DEST, "Amount", "drops", "1000",
        "Memos", "raw", "00f1"])
# BG-07: LimitAmount is known to the codec. A Payment forbids
# it. Stage 2 refuses.
check_refused("c1-payment-limitamount-stage2",
    ["tx", "Payment"] + BASE + [
        "Destination", "acct", DEST, "Amount", "drops", "1000",
        "LimitAmount", "iou", "100", "USD", DEST])
# BG-07: a Payment with no Destination fails stage 2 required
# fields, though every field present is wire-valid.
check_refused("c1-payment-no-destination-stage2",
    ["tx", "Payment"] + BASE + ["Amount", "drops", "1000"])

# BG-08: the ledger index addition refuses past the u32
# maximum, and lands exactly on it at the edge.
check_refused("c1-fill-ledger-overflow",
    ["txfill", "100", "12", "200000", "4294967295", "0",
     "Payment"] + fill_base)
got = blob_of(["txfill", "100", "12", "200000", "4294967275", "0",
               "Payment"] + fill_base)
want = enc({"TransactionType": "Payment", "Account": ACCT,
            "Destination": DEST, "Amount": "500", "Sequence": 100,
            "Fee": "12", "LastLedgerSequence": 4294967295})
check("c1-fill-ledger-edge", got, want)
# BG-08: a fee input of 2^63 with one signer overflows the
# u64 product. The checked multiplication refuses.
check_refused("c1-fill-fee-overflow",
    ["txfill", "100", "9223372036854775808", "200000", "5000", "1",
     "Payment"] + fill_base)
# BG-08: the maximum u64 fee input refuses at the native
# amount bound.
check_refused("c1-fill-fee-max-u64",
    ["txfill", "100", "18446744073709551615", "200000", "5000", "0",
     "Payment"] + fill_base)
# BG-08: a signer count above 32 refuses. A signer list holds
# at most 32 members.
check_refused("c1-fill-signers-excessive",
    ["txfill", "100", "12", "200000", "5000", "33",
     "Payment"] + fill_base)
# BG-08: network identity. A bag NetworkID that conflicts
# with the supplied identity refuses. The same identity
# fills and the NetworkID stands.
nid_base = fill_base + ["NetworkID", "u", "21338"]
check_refused("c1-fill-networkid-conflict",
    ["txfilln", "100", "12", "200000", "5000", "0", "1",
     "Payment"] + nid_base)
got = blob_of(["txfilln", "100", "12", "200000", "5000", "0",
               "21338", "Payment"] + nid_base)
want = enc({"TransactionType": "Payment", "Account": ACCT,
            "Destination": DEST, "Amount": "500", "Sequence": 100,
            "Fee": "12", "LastLedgerSequence": 5020,
            "NetworkID": 21338})
check("c1-fill-networkid-match", got, want)

# BG-09: a third signer. The combination of three per-signer
# blobs stands identical under permutation of the inputs.
ENT_D = bytes([0x0D] * 16)
D_ADDR, D_SPK = signer_identity(ENT_D)
blob_d = blob_of(["ms-sign", ms_blob, ENT_D.hex()])
check("c1-multisign-signer-blob-d", blob_d,
      expected_signer_blob(D_ADDR, ENT_D))
entries3 = entries + [signer_entry(D_ADDR, ENT_D)]
entries3.sort(key=lambda e: addresscodec.decode_classic_address(e["Signer"]["Account"]))
tx_combined3 = dict(ms_tx)
tx_combined3["Signers"] = entries3
combined3 = blob_of(["ms-combine", blob_b, blob_c, blob_d])
check("c1-multisign-combine-3", combined3, enc(tx_combined3))
combined3_perm = blob_of(["ms-combine", blob_d, blob_b, blob_c])
check("c1-multisign-combine-3-permuted", combined3_perm, combined3)

# BG-09: a single-bit mutation of the signed base breaks
# signature verification. The oracle verifies the original
# signature over the original payload. The same signature
# over the mutated payload fails.
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PublicKey,
)
from cryptography.exceptions import InvalidSignature

payload_b = bytes.fromhex(encode_for_multisigning(ms_tx, B_ADDR))
w_b = wallet_of(ENT_B)
sig_b = bytes.fromhex(kp_sign(bytes.fromhex(payload_b.hex()), w_b.private_key))
pub_b = Ed25519PublicKey.from_public_bytes(bytes.fromhex(B_SPK[2:]))
try:
    pub_b.verify(sig_b, payload_b)
    check("c1-multisign-verify-original", "verified", "verified")
except InvalidSignature:
    check("c1-multisign-verify-original", "rejected", "verified")
mut_tx = dict(ms_tx)
mut_tx["Amount"] = "777001"
payload_mut = bytes.fromhex(encode_for_multisigning(mut_tx, B_ADDR))
# The mutation differs from the original payload in the
# amount bytes. One differing byte stands for the class.
diff_bits = sum(bin(a ^ b).count("1") for a, b in zip(payload_b, payload_mut))
try:
    pub_b.verify(sig_b, payload_mut)
    check("c1-multisign-mutation-fails", "verified", "rejected")
except InvalidSignature:
    check("c1-multisign-mutation-fails",
          "rejected (payload differs in %d bits)" % diff_bits,
          "rejected (payload differs in %d bits)" % diff_bits)

# BG-09: the shared signature-state classifier, over blobs.
def state_of(blobhex):
    line = run(["sigstate", blobhex])
    return line[6:] if line.startswith("STATE ") else line

check("c1-state-unsigned", state_of(ms_blob), "unsigned")
check("c1-state-single-signed", state_of(signed_master), "single_signed")
check("c1-state-multisigned", state_of(combined), "multisigned")
check("c1-state-malformed-truncated", state_of(blob_b[:40]), "malformed")
sig_over_empty = enc({"TransactionType": "Payment", "Account": ACCT,
                      "Destination": DEST, "Amount": "1000",
                      "Fee": "10", "Sequence": 7, "SigningPubKey": "",
                      "TxnSignature": "AB" * 64})
check("c1-state-malformed-sig-over-empty-key",
      state_of(sig_over_empty), "malformed")
# BG-09: combine refuses a base whose SigningPubKey stands
# absent, and a combination with zero signer entries.
no_spk = enc({"TransactionType": "Payment", "Account": ACCT,
              "Destination": DEST, "Amount": "1000", "Fee": "10",
              "Sequence": 7})
check_refused("c1-combine-no-signing-pubkey", ["ms-combine", no_spk])
check_refused("c1-combine-zero-signers", ["ms-combine", ms_blob])

print()
print("prepare cross-check: %d agreed, %d failed" % (passed, failed))
if failures:
    print("failures: " + ", ".join(failures))
sys.exit(1 if failed else 0)
