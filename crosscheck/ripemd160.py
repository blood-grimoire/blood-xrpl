#!/usr/bin/env python3
"""Independent cross-check for piece 1: RIPEMD-160.

Computes the standard RIPEMD-160 known-answer suite with Python's
hashlib (OpenSSL) and compares three values per vector: the published
KAT digest, the hashlib digest, and the Blood package's digest as
printed by the cross-check driver. All three must agree.

Usage: python3 ripemd160.py [path-to-driver-binary]
Build the driver with: blood build xrpl_driver.main -o crosscheck/driver-bin
"""
import hashlib
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"

VECTORS = [
    (b"", "9c1185a5c5e9fc54612808977ee8f548b2258d31"),
    (b"a", "0bdc9d2d256b3ee9daae347be6f4dc835a467ffe"),
    (b"abc", "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc"),
    (b"message digest", "5d0689ef49d2fae572b881b123a85ffa21595f36"),
    (b"abcdefghijklmnopqrstuvwxyz", "f71c27109c692c1b56bbdceb5b9d2865b3708dbc"),
    (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
     "12a053384a9c0c88e405a06c27dcf49ada62eb2b"),
    (b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
     "b0e20b6e3116640286ed3a87a5713079b21f5189"),
    (b"1234567890" * 8, "9b752e45573d4b39f4dbd3323cab82bf63326bfb"),
    (b"a" * 1000000, "52783243c1697bdbe16d37f97f68f08325dc1528"),
]


def blood_digest(msg: bytes) -> str:
    if msg == b"a" * 1000000:
        out = subprocess.run([DRIVER, "ripemd160-fill", "1000000"],
                             capture_output=True, text=True, check=True)
    else:
        out = subprocess.run([DRIVER, "ripemd160", msg.hex()],
                             capture_output=True, text=True, check=True)
    return out.stdout.strip()


def main() -> int:
    agree = 0
    for msg, kat in VECTORS:
        py = hashlib.new("ripemd160", msg).hexdigest()
        blood = blood_digest(msg)
        ok = (py == kat == blood)
        agree += ok
        label = msg[:20].decode("ascii", "replace") or "(empty)"
        print(f"{'AGREE' if ok else 'MISMATCH'} len={len(msg):>7} "
              f"kat={kat[:16]}... py={py[:16]}... blood={blood[:16]}... [{label}]")
        if not ok:
            print(f"  kat={kat}\n  py={py}\n  blood={blood}")
    print(f"ripemd160 cross-check: {agree}/{len(VECTORS)} vectors agree "
          f"(published KAT == hashlib == Blood)")
    return 0 if agree == len(VECTORS) else 1


if __name__ == "__main__":
    sys.exit(main())
