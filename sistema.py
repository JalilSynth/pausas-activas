"""Lo que depende de Windows. En otros sistemas cada función devuelve un valor neutro."""
from __future__ import annotations

import sys
from pathlib import Path

WINDOWS = sys.platform == "win32"
_CLAVE_MIC = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"
_CLAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
_NOMBRE_RUN = "PausasActivas"
_mutex = None

if WINDOWS:
    import ctypes
    import winreg
    import winsound
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _user32.OpenInputDesktop.restype = wintypes.HANDLE
    _user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    _kernel32.CreateMutexW.restype = wintypes.HANDLE


def preparar() -> None:
    """Texto nítido en pantallas con escala y agrupación propia en la barra de tareas."""
    if WINDOWS:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("pausas.activas")
        except (OSError, AttributeError):
            pass


def unica_instancia() -> bool:
    """False si ya hay otra ventana del cronómetro abierta."""
    global _mutex
    if not WINDOWS:
        return True
    _mutex = _kernel32.CreateMutexW(None, False, "PausasActivas_unica")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def bloqueado() -> bool:
    """True con la sesión bloqueada (Win+L)."""
    if not WINDOWS:
        return False
    escritorio = _user32.OpenInputDesktop(0, False, 0x0100)  # DESKTOP_SWITCHDESKTOP
    if not escritorio:
        return True
    _user32.CloseDesktop(escritorio)
    return False


def app_con_microfono() -> str | None:
    """Nombre de una app que usa el micrófono ahora (así se detecta una reunión)."""
    if not WINDOWS:
        return None
    for ruta in (_CLAVE_MIC, _CLAVE_MIC + r"\NonPackaged"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ruta) as clave:
                nombres = [winreg.EnumKey(clave, i) for i in range(winreg.QueryInfoKey(clave)[0])]
                for nombre in nombres:
                    if nombre == "NonPackaged":
                        continue
                    try:
                        with winreg.OpenKey(clave, nombre) as app:
                            inicio = winreg.QueryValueEx(app, "LastUsedTimeStart")[0]
                            fin = winreg.QueryValueEx(app, "LastUsedTimeStop")[0]
                    except OSError:
                        continue
                    if inicio and not fin:
                        return nombre_legible(nombre)
        except OSError:
            continue
    return None


def nombre_legible(clave: str) -> str:
    """'C:#Program Files#Zoom#Zoom.exe' -> 'Zoom'; 'MSTeams_8wekyb3d8bbwe' -> 'MSTeams'."""
    nombre = clave.split("#")[-1]
    return nombre[:-4] if nombre.lower().endswith(".exe") else nombre.split("_")[0]


def sonar() -> None:
    if WINDOWS:
        try:
            winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC)
        except RuntimeError:
            pass


def _comando() -> str:
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    exe = pythonw if pythonw.exists() else Path(sys.executable)
    return f'"{exe}" "{Path(__file__).resolve().with_name("pausas.pyw")}"'


def inicia_con_windows() -> bool:
    if not WINDOWS:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CLAVE_RUN) as clave:
            return winreg.QueryValueEx(clave, _NOMBRE_RUN)[0] == _comando()
    except OSError:
        return False


def poner_inicio_con_windows(activo: bool) -> None:
    if not WINDOWS:
        return
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CLAVE_RUN, 0, winreg.KEY_SET_VALUE) as clave:
        if activo:
            winreg.SetValueEx(clave, _NOMBRE_RUN, 0, winreg.REG_SZ, _comando())
        else:
            try:
                winreg.DeleteValue(clave, _NOMBRE_RUN)
            except FileNotFoundError:
                pass
