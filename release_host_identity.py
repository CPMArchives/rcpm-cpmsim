"""Actual qualification host identity, distinct from the package's target ISA."""
import platform
import sys


def host_identity():
    result=dict(system=platform.system(),machine=platform.machine(),version=platform.version())
    if sys.platform=='win32':
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.GetCurrentProcess.restype=wintypes.HANDLE
        kernel.IsWow64Process2.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.USHORT),ctypes.POINTER(wintypes.USHORT)]
        process=wintypes.USHORT();native=wintypes.USHORT()
        if not kernel.IsWow64Process2(kernel.GetCurrentProcess(),ctypes.byref(process),ctypes.byref(native)):
            raise ctypes.WinError(ctypes.get_last_error())
        result.update(windows_build=sys.getwindowsversion().build,python_process_machine=hex(process.value),native_machine=hex(native.value),package_target_machine='0x8664')
    return result
