# Third-party software

This repository includes or depends on other work. Each piece keeps its own license.

## Bundled (in this repo)

### BitCrack (OpenCL `clBitCrack`)

- Upstream: https://github.com/brichard19/BitCrack
- Author: Ben Richard
- License: **MIT** — see `third_party/BitCrack/LICENSE.MIT`
- Copyright: Copyright (c) 2018 Ben Richard
- How we use it: vendored under `third_party/BitCrack/`, compiled to `bin/clBitCrack.exe`
- Our changes: listed in `third_party/PATCHES.md` (build fixes for Intel OpenCL / MSVC, `getNextKey` correctness). Those patches are also under the MIT terms of BitCrack; keep Ben Richard’s notice when you copy that tree.

You must retain `third_party/BitCrack/LICENSE.MIT` in any redistribution that includes BitCrack source or the `clBitCrack` binary.

## Not bundled (must already be on the machine)

These are **not** shipped in the GitHub tree. Users install them themselves.

| Component | Role | Typical license |
| --- | --- | --- |
| Intel Graphics / NEO OpenCL driver | runs the kernels on Arc GPUs | Intel end-user / redistributable driver terms |
| Intel oneAPI (OpenCL headers, `OpenCL.lib`) | **build only** | Intel oneAPI EULA |
| Microsoft Visual C++ Build Tools | **build only** | Microsoft terms |
| Python 3 | `tools/hunt.py`, `tools/hex_to_wif.py` | PSF License |

Do not copy Intel or Microsoft SDK files into this repo.

## Why this project is MIT

BitCrack is MIT. MIT code can be used in MIT, Apache-2.0, or GPL projects. Shipping our launcher and docs under **MIT** matches upstream, stays simple, and does not conflict with the vendored solver.
