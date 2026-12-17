import ctypes
import os
import subprocess
import sys
import time
import webbrowser
from ctypes import wintypes
from contextlib import contextmanager


def get_primary_work_area() -> tuple[int, int, int, int] | None:
    rect = wintypes.RECT()
    SPI_GETWORKAREA = 0x0030
    if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
        return rect.left, rect.top, rect.right, rect.bottom
    return None


def get_window_size(hwnd: int) -> tuple[int, int] | None:
    rect = wintypes.RECT()
    if ctypes.windll.user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect)):
        return rect.right - rect.left, rect.bottom - rect.top
    return None


def foreground_window() -> int | None:
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = wintypes.HWND
    return user.GetForegroundWindow()


def window_pid(hwnd: int) -> int:
    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    return pid.value


def foreground_game(process_name: str) -> int | None:
    """Resolve the foreground executable without spawning tasklist on the hook thread."""
    hwnd = foreground_window()
    if not hwnd:
        return None
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = wintypes.HANDLE
    handle = kernel.OpenProcess(0x1000, False, window_pid(hwnd))  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        path = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(path))
        if kernel.QueryFullProcessImageNameW(wintypes.HANDLE(handle), 0, path, ctypes.byref(size)):
            if os.path.basename(path.value).casefold() == process_name.casefold():
                return hwnd
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))
    return None


def open_web(url: str) -> None:
    webbrowser.open(url)


@contextmanager
def instance_event(name: str = r"Local\LOLauncher.Show"):
    """Yield a nonblocking show-request check, or signal the first instance."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.SetEvent.argtypes = [wintypes.HANDLE]
    kernel.SetEvent.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL

    # Auto-reset keeps a request pending even while the first window initializes.
    handle = kernel.CreateEventW(None, False, False, name)
    error = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(error)
    try:
        if error == 183:  # ERROR_ALREADY_EXISTS
            if not kernel.SetEvent(handle):
                raise ctypes.WinError(ctypes.get_last_error())
            yield None
            return

        def show_requested() -> bool:
            result = kernel.WaitForSingleObject(handle, 0)
            if result == 0xFFFFFFFF:  # WAIT_FAILED
                raise ctypes.WinError(ctypes.get_last_error())
            return result == 0  # WAIT_OBJECT_0

        yield show_requested
    finally:
        kernel.CloseHandle(handle)


def is_elevated() -> bool:
    """Return whether this process already runs with administrator privileges."""
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def relaunch_as_admin() -> bool:
    """Restart the current command elevated. Returns False when UAC is declined."""
    shell32 = ctypes.windll.shell32
    shell32.ShellExecuteW.restype = ctypes.c_void_p
    if getattr(sys, "frozen", False):
        parameters = subprocess.list2cmdline(sys.argv[1:])
    else:
        parameters = subprocess.list2cmdline(sys.argv)
    result = shell32.ShellExecuteW(None, "runas", sys.executable, parameters, os.getcwd(), 1)
    return result is not None and result > 32


def send_text(text: str, game: int) -> None:
    # keyboard.write releases all held keys, including the panel trigger.
    # Use its Windows Unicode backend directly so physical releases stay observable.
    from keyboard import _winkeyboard as keys

    current = foreground_window()
    if current != game:
        # A click on our list may have moved focus. Never take it from another app.
        if not current or window_pid(current) != os.getpid():
            return
        ctypes.windll.user32.SetForegroundWindow(wintypes.HWND(game))
        if foreground_window() != game:
            return

    def enter():
        keys.press(0x1C)
        keys.release(0x1C)

    enter()
    time.sleep(0.05)
    for character in text:
        if foreground_window() != game:
            return
        keys.type_unicode(character)
    if foreground_window() == game:
        enter()
