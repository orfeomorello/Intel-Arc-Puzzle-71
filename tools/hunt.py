"""
Intel Arc Puzzle 71 hunter: chunked scan with several visit orders.

Default mode is random-blocks (a secret permutation of chunks) so this GPU
does not sit on the globally over-scanned prefix. Every mode writes a hunt
state file plus BitCrack's in-chunk --continue checkpoint.
"""
from __future__ import annotations

import argparse
import json
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ROOT / "puzzles" / "targets.json"
EXE = ROOT / "bin" / "clBitCrack.exe"
RESULTS = ROOT / "results"

MODES = ("random-blocks", "start", "end", "outward", "inward")
CHUNK_BITS_DEFAULT = 40


def _load_targets() -> dict:
    return json.loads(TARGETS.read_text(encoding="utf-8"))


def permute_index(i: int, seed: int, bits: int) -> int:
    """Bijective Feistel permutation on `bits` bits (even)."""
    half = bits // 2
    mask = (1 << half) - 1
    left = (i >> half) & mask
    right = i & mask
    for rnd in range(4):
        f = (right * 0x9E3779B1 + seed + rnd * 0x85EBCA6B) & mask
        left, right = right, left ^ f
    return ((left << half) | right) & ((1 << bits) - 1)


def chunk_id_for(mode: str, i: int, n: int, seed: int, perm_bits: int) -> int:
    if i < 0 or i >= n:
        raise IndexError(i)
    if mode == "start":
        return i
    if mode == "end":
        return n - 1 - i
    if mode == "random-blocks":
        return permute_index(i, seed, perm_bits)
    if mode == "outward":
        mid = n // 2
        step = i // 2
        return mid + step if i % 2 == 0 else mid - 1 - step
    if mode == "inward":
        step = i // 2
        return step if i % 2 == 0 else n - 1 - step
    raise ValueError(mode)


def _hex_key(n: int) -> str:
    return format(n, "x")


def hunt_state_path(name: str) -> Path:
    return RESULTS / f"{name}.hunt.json"


def load_state(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def new_state(name: str, mode: str, device: int, blocks: int, threads: int, points: int, target: dict) -> dict:
    start = int(target["range_start"], 16)
    end = int(target["range_end"], 16)
    span = end - start + 1
    bits = span.bit_length() - 1
    chunk_bits = CHUNK_BITS_DEFAULT
    if bits <= chunk_bits:
        chunk_bits = max(bits, 1)
    n_chunks = span // (1 << chunk_bits)
    if n_chunks == 0:
        n_chunks = 1
        chunk_bits = bits
    perm_bits = n_chunks.bit_length() - 1
    if (1 << perm_bits) != n_chunks:
        # span not a power-of-two chunk count: fall back to identity-sized n
        # still a power of two by construction for puzzle 71.
        raise SystemExit(f"range does not split into 2^k chunks (span={span}, chunk_bits={chunk_bits})")
    return {
        "name": name,
        "mode": mode,
        "seed": secrets.randbits(32),
        "i": 0,
        "n_chunks": n_chunks,
        "chunk_bits": chunk_bits,
        "perm_bits": perm_bits,
        "range_start": _hex_key(start),
        "range_end": _hex_key(end),
        "address": target["address"],
        "device": device,
        "blocks": blocks,
        "threads": threads,
        "points": points,
        "current_chunk_id": None,
    }


def chunk_bounds(start: int, chunk_id: int, chunk_bits: int, end_incl: int) -> tuple[int, int]:
    size = 1 << chunk_bits
    lo = start + chunk_id * size
    hi = min(lo + size - 1, end_incl)
    return lo, hi


def announce_hit(out_file: Path) -> None:
    print()
    print("=" * 72)
    print("FOUND THE KEY")
    print("=" * 72)
    print("The private key is in this file (one line: address, hex key, pubkey):")
    print(f"  {out_file}")
    print()
    print("Open that file on this PC. Do not paste it into chat, email, or a website.")
    print("Next steps: README.md section \"If you find the key\" (hex -> WIF, then wallet).")
    print("=" * 72)


def run_chunk(exe: Path, state: dict, chunk_id: int, out_file: Path, ckpt_file: Path) -> int:
    start = int(state["range_start"], 16)
    end = int(state["range_end"], 16)
    lo, hi = chunk_bounds(start, chunk_id, state["chunk_bits"], end)
    args = [
        str(exe),
        "-d",
        str(state["device"]),
        "-c",
        "-b",
        str(state["blocks"]),
        "-t",
        str(state["threads"]),
        "-p",
        str(state["points"]),
        "--keyspace",
        f"{_hex_key(lo)}:{_hex_key(hi)}",
        "--continue",
        str(ckpt_file),
        "--out",
        str(out_file),
        state["address"],
    ]
    print(
        f"chunk {state['i'] + 1}/{state['n_chunks']} id={chunk_id} "
        f"keyspace={_hex_key(lo)}:{_hex_key(hi)} mode={state['mode']}",
        flush=True,
    )
    proc = subprocess.run(args, cwd=str(ROOT))
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Chunked Puzzle 71 hunter for Intel Arc.")
    parser.add_argument("--name", required=True, help="puzzle20 | puzzle32 | puzzle71")
    parser.add_argument("--mode", choices=MODES, default="random-blocks")
    parser.add_argument("--device", type=int, default=0)
    parser.add_argument("--blocks", type=int, default=256)
    parser.add_argument("--threads", type=int, default=256)
    parser.add_argument("--points", type=int, default=16)
    parser.add_argument("--reset", action="store_true", help="ignore existing hunt state")
    args = parser.parse_args()

    targets = _load_targets()
    if args.name not in targets:
        print(f"unknown puzzle {args.name}", file=sys.stderr)
        return 2
    if not EXE.exists():
        print(f"missing {EXE} — run scripts\\build_clbitcrack.cmd", file=sys.stderr)
        return 2

    RESULTS.mkdir(parents=True, exist_ok=True)
    state_path = hunt_state_path(args.name)
    out_file = RESULTS / f"{args.name}.txt"
    chunk_dir = RESULTS / "chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)

    state = None if args.reset else load_state(state_path)
    if state is None:
        state = new_state(
            args.name, args.mode, args.device, args.blocks, args.threads, args.points, targets[args.name]
        )
        save_state(state_path, state)
        print(f"new hunt seed={state['seed']} mode={state['mode']} n_chunks={state['n_chunks']}")
    else:
        if args.mode != state["mode"]:
            print(
                f"state file is mode={state['mode']}; pass --mode {state['mode']} "
                f"or --reset to start a new hunt",
                file=sys.stderr,
            )
            return 2
        print(
            f"resume i={state['i']}/{state['n_chunks']} mode={state['mode']} seed={state['seed']}"
        )

    try:
        while state["i"] < state["n_chunks"]:
            if out_file.exists():
                announce_hit(out_file)
                return 0
            cid = chunk_id_for(
                state["mode"], state["i"], state["n_chunks"], state["seed"], state["perm_bits"]
            )
            state["current_chunk_id"] = cid
            save_state(state_path, state)
            ckpt = chunk_dir / f"{args.name}_c{cid}.ckpt"
            code = run_chunk(EXE, state, cid, out_file, ckpt)
            if out_file.exists():
                announce_hit(out_file)
                return 0
            if code != 0:
                print(f"clBitCrack exit {code}; state kept at i={state['i']}", file=sys.stderr)
                return code
            state["i"] += 1
            state["current_chunk_id"] = None
            save_state(state_path, state)
            if ckpt.exists():
                ckpt.unlink()
        print("range fully scanned with this seed/mode; no hit")
        return 0
    except KeyboardInterrupt:
        save_state(state_path, state)
        print(f"\nstopped. resume with the same command (i={state['i']})")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
