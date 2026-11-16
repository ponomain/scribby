"""
System scanner — detects available hardware and prints the result as JSON.

Launched by the GUI app as a separate process (to avoid pulling the heavy
torch import into the interface itself) and caches the result in settings.

Manual run (from the project folder):
    venv312\\Scripts\\python.exe system_scan.py
"""

import ctypes
import json
import os
import sys


def get_ram_gb():
    """Amount of RAM in GB (Windows, no external dependencies)."""
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return round(stat.ullTotalPhys / (1024 ** 3), 1)
    except Exception:
        return None


def scan():
    info = {
        "torch_available": False,
        "torch_version": None,
        "cuda_available": False,
        "cuda_error": None,
        "gpu_name": None,
        "vram_gb": None,
        "compute_capability": None,
        "ram_gb": get_ram_gb(),
        "cpu_count": os.cpu_count(),
        "python_version": sys.version.split()[0],
        "error": None,
    }

    try:
        import torch
        info["torch_available"] = True
        info["torch_version"] = torch.__version__

        if torch.cuda.is_available():
            try:
                info["gpu_name"] = torch.cuda.get_device_name(0)
                props = torch.cuda.get_device_properties(0)
                info["vram_gb"] = round(props.total_memory / (1024 ** 3), 1)
                info["compute_capability"] = f"{props.major}.{props.minor}"
            except Exception as e:
                info["cuda_error"] = f"Failed to read GPU properties: {e}"

            # IMPORTANT: torch.cuda.is_available() can return True even though
            # the actual computation fails (no compiled kernels for the GPU
            # architecture). So we verify with a real operation, not just the flag.
            try:
                x = torch.randn(256, 256, device="cuda")
                y = x @ x
                torch.cuda.synchronize()
                del x, y
                torch.cuda.empty_cache()
                info["cuda_available"] = True
            except Exception as e:
                info["cuda_available"] = False
                info["cuda_error"] = f"GPU found, but computation doesn't work: {e}"
        else:
            info["cuda_error"] = "No CUDA device detected (torch.cuda.is_available() = False)"

    except ImportError as e:
        info["error"] = f"torch is not installed: {e}"
    except Exception as e:
        info["error"] = f"Error while scanning: {e}"

    return info


if __name__ == "__main__":
    print(json.dumps(scan(), ensure_ascii=False))
