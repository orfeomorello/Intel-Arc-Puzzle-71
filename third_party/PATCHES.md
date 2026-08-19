# Local patches to BitCrack (OpenCL / Intel Arc)

Upstream: https://github.com/brichard19/BitCrack  
Do not expect these to be in a clean clone.

## BitCrack.props
OpenCL include/lib point at Intel oneAPI instead of CUDA 10.1:

- include: `C:\Program Files (x86)\Intel\oneAPI\compiler\latest\opt\oclfpga\host\include`
- lib: `C:\Program Files (x86)\Intel\oneAPI\compiler\latest\lib`

## Directory.Build.props
- `CL_TARGET_OPENCL_VERSION=120` + `CL_USE_DEPRECATED_OPENCL_1_2_APIS` (clCreateCommandQueue)
- `/wd4996`, C++17

## KeyFinder/main.cpp
Named `struct RunConfig` / `struct DeviceParameters` (MSVC C7626).

## clUtil/clUtil.cpp
`clGetDeviceIDs` returning `CL_DEVICE_NOT_FOUND` on an empty platform is skipped (ICD has CPU/FPGA platforms with no usable devices depending on order).

## CLKeySearchDevice.cpp — **critical correctness**
`getNextKey()` multiplied `_points * _threads * _blocks` but `_points` is already `pointsPerThread * threads * blocks`. That made the host think the range was exhausted after a tiny fraction of keys, so later batches (including the real key) were never scanned.

Fixed to:

```
return _start + uint256(_points) * _iterations * _stride;
```

Without this, puzzle 20 on A770 looked like a “kernel miss”. It was a host-side skip.
