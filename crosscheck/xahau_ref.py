"""Independent reference encoder for the Xahau profile.

Written for the Batch D.2 cross-checks (xahau_prepare.py and
xahau_sethook.py). It serializes a transaction JSON dict from
the pinned Xahau definitions (definitions-xahau.json, the same
source the Blood tables generate from) with its own header,
length, and ordering code, borrowing only the Amount and
address primitives from xahau-py. It is an oracle of the
"pinned definitions plus an independent implementation" kind —
the same kind Batch D.1 used for Xahau decode, where no Python
Xahau codec stands pinned for the post-2024 surface. Where
xahau-py's own codec covers a type, the cross-checks prefer it
and name it; this encoder judges the rest.

Run with the xahau venv interpreter (xahau-py cannot share a
site-packages with xrpl-py 5.2.0; see gen_xahau_formats.py).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DEFS = json.load(open(os.path.join(HERE, "definitions-xahau.json")))
FIELDS = {name: info for name, info in DEFS["FIELDS"]}
TYPES = DEFS["TYPES"]
TX_TYPES = DEFS["TRANSACTION_TYPES"]

from xahau.core import addresscodec
from xahau.core.binarycodec.types import Amount

VLEN_TYPES = {"AccountID", "Blob", "Vector256"}


def _header(type_code, field_code):
    if type_code < 16 and field_code < 16:
        return bytes([type_code * 16 + field_code])
    if type_code < 16:
        return bytes([type_code * 16, field_code])
    if field_code < 16:
        return bytes([field_code, type_code])
    return bytes([0, type_code, field_code])


def _vlen(n):
    if n < 193:
        return bytes([n])
    if n <= 12480:
        v = n - 193
        return bytes([193 + v // 256, v % 256])
    v = n - 12481
    return bytes([241 + v // 65536, (v // 256) % 256, v % 256])


def _currency(code):
    if len(code) == 3:
        out = bytearray(20)
        out[12:15] = code.encode()
        return bytes(out)
    raw = bytes.fromhex(code)
    assert len(raw) == 20
    return raw


def encode_value(type_name, value):
    if type_name == "UInt16":
        return int(value).to_bytes(2, "big")
    if type_name == "UInt32":
        return int(value).to_bytes(4, "big")
    if type_name == "UInt64":
        return int(value).to_bytes(8, "big")
    if type_name == "UInt8":
        return int(value).to_bytes(1, "big")
    if type_name in ("Hash128", "Hash160", "Hash192", "Hash256",
                     "Hash384", "Hash512"):
        return bytes.fromhex(value)
    if type_name == "Blob":
        return bytes.fromhex(value)
    if type_name == "AccountID":
        return addresscodec.decode_classic_address(value)
    if type_name == "Amount":
        return bytes(Amount.from_value(value))
    if type_name == "Currency":
        return _currency(value)
    if type_name == "Vector256":
        return b"".join(bytes.fromhex(v) for v in value)
    if type_name in ("STObject", "XChainBridge"):
        return encode_object(value) + b"\xe1"
    if type_name == "STArray":
        out = b""
        for el in value:
            (ename, eobj), = el.items()
            out += encode_field(ename, eobj)
        return out + b"\xf1"
    raise ValueError(f"reference encoder: unhandled type {type_name}")


def encode_field(name, value):
    info = FIELDS[name]
    type_name = info["type"]
    type_code = TYPES[type_name]
    field_code = info["nth"]
    if name == "TransactionType":
        raw = TX_TYPES[value].to_bytes(2, "big")
    else:
        raw = encode_value(type_name, value)
    out = _header(type_code, field_code)
    if type_name in VLEN_TYPES:
        out += _vlen(len(raw))
    return out + raw


def encode_object(obj):
    items = []
    for name, value in obj.items():
        info = FIELDS[name]
        items.append((TYPES[info["type"]], info["nth"], name, value))
    items.sort()
    return b"".join(encode_field(name, value)
                    for _t, _c, name, value in items)


def encode_tx(tx):
    return encode_object(tx).hex().upper()
