"""List OpenCL platforms/devices. Uses oneAPI sycl-ls if pyopencl is missing."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


def via_sycl_ls() -> list[dict]:
    candidates = [
        Path(r"C:\Program Files (x86)\Intel\oneAPI\compiler\latest\bin\sycl-ls.exe"),
        Path(shutil.which("sycl-ls") or ""),
    ]
    exe = next((p for p in candidates if p and p.exists()), None)
    if exe is None:
        return []
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    devices = []
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("["):
            continue
        devices.append({"raw": line, "arc770": "A770" in line})
    return devices


def via_pyopencl() -> list[dict]:
    import pyopencl as cl  # type: ignore

    out = []
    for i, plat in enumerate(cl.get_platforms()):
        for j, dev in enumerate(plat.get_devices()):
            out.append(
                {
                    "platform_index": i,
                    "platform": plat.name,
                    "device_index": j,
                    "name": dev.name,
                    "type": cl.device_type.to_string(dev.type),
                    "max_compute_units": int(dev.max_compute_units),
                    "global_mem_mb": int(dev.global_mem_size) // (1024 * 1024),
                    "opencl": dev.version,
                    "driver": dev.driver_version,
                    "arc770": "A770" in dev.name,
                }
            )
    return out


def main() -> int:
    report: dict = {"python": sys.version, "devices": []}
    try:
        report["backend"] = "pyopencl"
        report["devices"] = via_pyopencl()
    except Exception as exc:
        report["pyopencl_error"] = str(exc)
        report["backend"] = "sycl-ls"
        report["devices"] = via_sycl_ls()

    print(json.dumps(report, indent=2))
    if not any(d.get("arc770") for d in report["devices"]):
        print("WARNING: Arc A770 not found", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
