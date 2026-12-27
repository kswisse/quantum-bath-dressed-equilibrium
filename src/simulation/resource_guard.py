"""Local, read-only resource checks for the safety-guarded simulation workers.

This module uses only the Python standard library.  It does not import NumPy,
SciPy, CUDA, or any external Q-Box module.
"""
from __future__ import annotations

import ctypes
import errno
import math
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

GIB = 1024 ** 3
MIN_FREE_RAM_GIB = 8.0
MAX_BATH_MODES_PER_RESERVOIR = 128

# Repository-local, git-ignored runtime directory for the cross-process lock.
RUNTIME_DIR = Path(__file__).resolve().parents[2] / ".runtime"
PROCESS_LOCK_PATH = RUNTIME_DIR / "numerical_job.lock"
PROCESS_LOCK_BUSY_EXIT_CODE = 7


class ProcessLockBusy(RuntimeError):
    """Raised when another process already owns the numerical job lock."""


class ProcessLock:
    """Non-blocking, process-wide exclusive lock on one byte of a lock file.

    Windows: an exclusive byte-range lock through ``msvcrt.locking`` with
    ``LK_NBLCK``.
    POSIX: an exclusive ``fcntl.flock`` with ``LOCK_EX | LOCK_NB``.

    The lock is taken on an open file handle that stays open for the whole
    numerical job.  The operating system releases the lock automatically when
    the process exits or crashes.  The lock file is never deleted, because
    deleting a lock file can introduce race conditions between processes.
    """

    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path is not None else PROCESS_LOCK_PATH
        self._handle = None

    def acquire(self) -> "ProcessLock":
        if self._handle is not None:
            raise RuntimeError("this process lock handle is already acquired")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self.path, "a+b")
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0, os.SEEK_END)
                if handle.tell() == 0:
                    handle.write(b"\0")
                    handle.flush()
                handle.seek(0)
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError as exc:
                    raise ProcessLockBusy(
                        f"another numerical job already owns the lock file {self.path}; "
                        "refusing to start a second numerical workload"
                    ) from exc
            else:
                import fcntl

                try:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError as exc:
                    if exc.errno in (errno.EACCES, errno.EAGAIN):
                        raise ProcessLockBusy(
                            f"another numerical job already owns the lock file {self.path}; "
                            "refusing to start a second numerical workload"
                        ) from exc
                    raise
        except BaseException:
            handle.close()
            raise
        self._handle = handle
        return self

    def release(self) -> None:
        handle = self._handle
        if handle is None:
            return
        self._handle = None
        try:
            if os.name == "nt":
                import msvcrt

                try:
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            else:
                import fcntl

                try:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                except OSError:
                    pass
        finally:
            handle.close()

    def __enter__(self) -> "ProcessLock":
        return self.acquire()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()


def acquire_process_lock(path: Path | str | None = None) -> ProcessLock:
    """Acquire the shared numerical job lock or raise ProcessLockBusy."""
    return ProcessLock(path).acquire()


def _is_finite_number(value) -> bool:
    """Return True only for a non-boolean real number with a finite value."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def validate_case_spec(spec: dict) -> None:
    """Fail-closed validation of a simulation specification without NumPy.

    This uses only the Python standard library.  The worker calls it before
    importing NumPy/SciPy, and the solver calls it before allocating the full
    stiffness matrix.  It rejects boolean and non-integer bath-mode counts,
    out-of-range bath modes, and invalid or non-finite physical parameters.
    """
    if not isinstance(spec, dict):
        raise ValueError("specification must be a JSON object")

    if "bath_modes" not in spec:
        raise ValueError("missing bath_modes")
    bath_modes = spec["bath_modes"]
    if type(bath_modes) is not int:
        raise ValueError(
            f"bath_modes must be an integer, not {type(bath_modes).__name__}: {bath_modes!r}"
        )
    if bath_modes < 1 or bath_modes > MAX_BATH_MODES_PER_RESERVOIR:
        raise ValueError(
            f"bath_modes must be between 1 and {MAX_BATH_MODES_PER_RESERVOIR}; got {bath_modes}"
        )

    topology = spec.get("topology")
    if topology not in ("chain", "triangle"):
        raise ValueError("topology must be 'chain' or 'triangle'")

    beta = spec.get("beta")
    if not _is_finite_number(beta) or float(beta) <= 0.0:
        raise ValueError(f"beta must be finite and positive; got {beta!r}")

    eta = spec.get("eta")
    if not isinstance(eta, (list, tuple)) or len(eta) != 3:
        raise ValueError("eta must be a list of three nonnegative finite numbers")
    for value in eta:
        if not _is_finite_number(value) or float(value) < 0.0:
            raise ValueError(f"eta values must be nonnegative and finite; got {value!r}")

    omega0 = spec.get("omega0", 1.0)
    if not _is_finite_number(omega0) or float(omega0) <= 0.0:
        raise ValueError(f"omega0 must be finite and positive; got {omega0!r}")

    spring = spec.get("spring", 0.15)
    if not _is_finite_number(spring) or float(spring) < 0.0:
        raise ValueError(f"spring must be finite and nonnegative; got {spring!r}")

    cutoff = spec.get("cutoff", 6.0)
    if not _is_finite_number(cutoff) or float(cutoff) <= 0.0:
        raise ValueError(f"cutoff must be finite and positive; got {cutoff!r}")

    nu_max = spec.get("nu_max", 60.0)
    if not _is_finite_number(nu_max) or float(nu_max) <= 0.0:
        raise ValueError(f"nu_max must be finite and positive; got {nu_max!r}")

    onsite = spec.get("onsite_detuning", (0.0, 0.0, 0.0))
    if not isinstance(onsite, (list, tuple)) or len(onsite) != 3:
        raise ValueError("onsite_detuning must contain exactly three values")
    for value in onsite:
        if not _is_finite_number(value):
            raise ValueError(f"onsite_detuning values must be finite; got {value!r}")
        if float(omega0) + float(value) <= 0.0:
            raise ValueError("all bare oscillator frequencies must be positive")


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
