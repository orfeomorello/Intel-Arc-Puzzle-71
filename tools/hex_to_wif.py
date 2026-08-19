"""Convert a mainnet private key hex to compressed WIF. Offline, stdlib only."""
from __future__ import annotations

import argparse
import hashlib
import sys


_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _b58encode(data: bytes) -> str:
    n = int.from_bytes(data, "big")
    out = ""
    while n:
        n, r = divmod(n, 58)
        out = _B58[r] + out
    pad = 0
    for b in data:
        if b == 0:
            pad += 1
        else:
            break
    return "1" * pad + (out or "1")


def hex_to_wif_compressed(hexkey: str) -> str:
    h = hexkey.strip().lower().replace("0x", "")
    if h.startswith("00") and len(h) > 64:
        h = h[-64:]
    if any(c not in "0123456789abcdef" for c in h):
        raise ValueError("key must be hexadecimal")
    key = bytes.fromhex(h.zfill(64))
    if len(key) != 32:
        raise ValueError("need 32 bytes (64 hex digits)")
    if int.from_bytes(key, "big") == 0:
        raise ValueError("null key")
    payload = b"\x80" + key + b"\x01"
    checksum = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    return _b58encode(payload + checksum)


def main() -> int:
    p = argparse.ArgumentParser(
        description="Private key hex → compressed Bitcoin mainnet WIF (fully offline)."
    )
    p.add_argument("hexkey", help="private key hex (second field in results/*.txt)")
    args = p.parse_args()
    try:
        wif = hex_to_wif_compressed(args.hexkey)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(wif)
    print(
        "Import this WIF in Electrum/Sparrow. The address must match the puzzle "
        "(compressed, starts with 1).",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
