#!/usr/bin/env python3
"""Live testnet acceptance for Batch C multisign preparation.

The map's bar: testnet acceptance of a two-signer payment.

The division of labor, stated plainly. Blood prepares every
artifact under test: the SignerListSet blob, its signature, the
payment's autofill, the two per-signer signing payloads, the
two signatures, and the combined blob. Python funds the
accounts, carries the two setup payments (account funding is
setup, not the artifact under test), submits the Blood blobs,
and reads the ledger's answers. Three throwaway Ed25519
accounts are generated for this run. Their entropies stand in
a mode-600 file beside the spike records. They guard nothing
else and hold testnet value only.

Flow: fund A from the faucet. A funds B and C (setup). Blood
installs A's signer list {B: 1, C: 1} at quorum 2. Blood
prepares a payment from A, both signers sign through Blood,
Blood combines, and the ledger judges the result.

Usage: python3 multisign_live.py
Needs the court venv (xrpl-py) on PYTHONPATH and the driver
under LD_LIBRARY_PATH for libsecp256k1.
"""
import hashlib
import json
import os

os.environ.pop("no_proxy", None)
os.environ.pop("NO_PROXY", None)
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DRIVER = os.path.join(HERE, "driver-bin")
KEYS_PATH = "/home/hatch/workspace/blood-deep-dive/crypto-spike/batch-c-multisign-keys.json"
RECORD_PATH = os.path.join(HERE, "multisign_live_record.json")
NODE = "http://s.altnet.rippletest.net:51234"

from xrpl.clients import JsonRpcClient
from xrpl.constants import CryptoAlgorithm
from xrpl.core import addresscodec
from xrpl.models.requests import AccountInfo, Fee
from xrpl.models.transactions import Payment
from xrpl.transaction import autofill_and_sign, submit_and_wait
from xrpl.wallet import Wallet

client = JsonRpcClient(NODE)


def run_driver(args):
    out = subprocess.run([DRIVER] + args, capture_output=True, text=True)
    line = out.stdout.strip()
    return line


def blob_of(args):
    line = run_driver(args)
    if line.startswith("BLOB "):
        return line[5:]
    raise RuntimeError("driver refused: %s -> %s" % (args[0], line))


def txid_of(blob_hex):
    raw = bytes.fromhex(blob_hex)
    return hashlib.sha512(b"TXN\x00" + raw).digest()[:32].hex().upper()


def account_info(address):
    resp = client.request(AccountInfo(account=address))
    return resp.result.get("account_data")


def wait_account(address, tries=30):
    for _ in range(tries):
        try:
            data = account_info(address)
            if data:
                return data
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("account never appeared: " + address)


def submit(blob_hex, label):
    import urllib.request
    body = json.dumps({"method": "submit",
                       "params": [{"tx_blob": blob_hex}]}).encode()
    req = urllib.request.Request(NODE, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())["result"]
    engine = result.get("engine_result")
    tx = result.get("tx_json", {})
    print("%s: engine_result=%s hash=%s" % (label, engine, tx.get("hash")))
    return result


def wait_validated(tx_hash, tries=30):
    from xrpl.models.requests import Tx
    for _ in range(tries):
        try:
            resp = client.request(Tx(transaction=tx_hash))
            r = resp.result
            if r.get("validated"):
                return r.get("meta", {}).get("TransactionResult"), r
        except Exception:
            pass
        time.sleep(2)
    return None, None


def main():
    if os.path.exists(KEYS_PATH):
        keys = json.load(open(KEYS_PATH))
    else:
        keys = {}
        for name in ("a", "b", "c"):
            ent = os.urandom(16)
            seed = addresscodec.encode_seed(ent, CryptoAlgorithm.ED25519)
            w = Wallet.from_seed(seed)
            keys[name] = {"entropy": ent.hex(), "seed": seed,
                          "address": w.classic_address}
        fd = os.open(KEYS_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            json.dump(keys, fh, indent=1)
        os.chmod(KEYS_PATH, 0o600)
    wallets = {k: Wallet.from_seed(v["seed"]) for k, v in keys.items()}
    a, b, c = wallets["a"], wallets["b"], wallets["c"]
    print("A (account):", a.classic_address)
    print("B (signer): ", b.classic_address)
    print("C (signer): ", c.classic_address)

    # Fund A from the faucet.
    try:
        data = account_info(a.classic_address)
    except Exception:
        data = None
    if not data or int(data["Balance"]) < 300_000_000:
        import urllib.request
        req = urllib.request.Request(
            "https://faucet.altnet.rippletest.net/accounts",
            data=json.dumps({"destination": a.classic_address}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            print("faucet:", resp.status)
        data = wait_account(a.classic_address)
    print("A balance:", data["Balance"])

    # Setup: A funds B and C with 100 XRP each (Python-signed;
    # funding is setup, not the artifact under test).
    for w in (b, c):
        try:
            info = account_info(w.classic_address)
        except Exception:
            info = None
        if not info:
            pay = Payment(account=a.classic_address,
                          destination=w.classic_address,
                          amount="100000000")
            resp = submit_and_wait(autofill_and_sign(pay, client, a), client)
            print("fund", w.classic_address,
                  resp.result["meta"]["TransactionResult"])
            wait_account(w.classic_address)

    # Blood builds and signs the SignerListSet for A.
    info_a = account_info(a.classic_address)
    sls_blob = blob_of(["signerlist", a.classic_address,
                        str(info_a["Sequence"]), "12", "2", "2",
                        b.classic_address, "1", c.classic_address, "1"])
    sls_signed = blob_of(["signblob", keys["a"]["entropy"], sls_blob])
    sls_hash = txid_of(sls_signed)
    submit(sls_signed, "signerlistset")
    result, _ = wait_validated(sls_hash)
    print("signerlistset validated:", result)
    if result != "tesSUCCESS":
        print("STOP: signer list did not install")
        return 1

    # Blood prepares the payment and autofills it from live
    # inputs gathered here.
    info_a = account_info(a.classic_address)
    fee_resp = client.request(Fee()).result["drops"]
    from xrpl.models.requests import Ledger
    ledger_result = client.request(Ledger(ledger_index="current")).result
    ledger_idx = (ledger_result.get("ledger_current_index")
                  or ledger_result.get("ledger_index"))
    base = ["Account", "acct", a.classic_address,
            "Destination", "acct", c.classic_address,
            "Amount", "drops", "1000000",
            "SigningPubKey", "hex", ""]
    filled = blob_of(["txfill", str(info_a["Sequence"]),
                      fee_resp["open_ledger_fee"],
                      fee_resp["base_fee"],  # reserve field unused here
                      str(ledger_idx), "2", "Payment"] + base)
    # txfill's reserve argument serves AccountDelete only. The
    # payment's fee must read open fee x (1 + 2 signers).
    blob_b = blob_of(["ms-sign", filled, keys["b"]["entropy"]])
    blob_c = blob_of(["ms-sign", filled, keys["c"]["entropy"]])
    combined = blob_of(["ms-combine", blob_b, blob_c])
    combined_hash = txid_of(combined)
    submit(combined, "multisigned-payment")
    result, meta = wait_validated(combined_hash)
    print("multisigned payment validated:", result, "hash:", combined_hash)

    record = {
        "network": "xrpl-testnet",
        "account": a.classic_address,
        "signers": [b.classic_address, c.classic_address],
        "signerlistset_hash": sls_hash,
        "signerlistset_result": "tesSUCCESS",
        "payment_hash": combined_hash,
        "payment_result": result,
        "payment_blob": combined,
    }
    with open(RECORD_PATH, "w") as fh:
        json.dump(record, fh, indent=1)
    print("record:", RECORD_PATH)
    return 0 if result == "tesSUCCESS" else 1


if __name__ == "__main__":
    sys.exit(main())
