"""Local, read-only resource checks for the safety-guarded simulation workers.

This module uses only the Python standard library.  It does not import NumPy,
SciPy, CUDA, or any external Q-Box module.
"""
from __future__ import annotations

import ctypes
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

GIB = 1024 ** 3


@dataclass
class SystemResources:
    total_ram_bytes: int | None
    available_ram_bytes: int | None
    cpu_count: int | None
    free_disk_bytes: int | None


def _windows_memory() -> tuple[int | None, int | None]:
    if os.name != "nt":
        return None, None

    class MemoryStatusEx(ctypes.Structure):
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

    status = MemoryStatusEx()
    status.dwLength = ctypes.sizeof(MemoryStatusEx)
    try:
        ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        if ok:
            return int(status.ullTotalPhys), int(status.ullAvailPhys)
    except Exception:
        pass
    return None, None


def _posix_memory() -> tuple[int | None, int | None]:
    try:
        total_pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        available_pages = os.sysconf("SC_AVPHYS_PAGES")
        return int(total_pages * page_size), int(available_pages * page_size)
    except (ValueError, OSError, AttributeError):
        return None, None


def detect_resources(package_root: Path) -> SystemResources:
    """Measure available memory, CPU count, and free disk space (read-only)."""
    total, available = _windows_memory() if os.name == "nt" else _posix_memory()
    try:
        free_disk = shutil.disk_usage(package_root).free
    except OSError:
        free_disk = None
    return SystemResources(total, available, os.cpu_count(), free_disk)


def set_below_normal_priority() -> bool:
    """Best-effort reduction of this process priority only (no system changes)."""
    if os.name != "nt":
        try:
            os.nice(5)
            return True
        except (AttributeError, OSError):
            return False
    try:
        from ctypes import wintypes

        below_normal_priority_class = 0x00004000
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetCurrentProcess.argtypes = []
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        kernel32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel32.SetPriorityClass.restype = wintypes.BOOL
        handle = kernel32.GetCurrentProcess()
        return bool(kernel32.SetPriorityClass(handle, below_normal_priority_class))
    except Exception:
        return False
