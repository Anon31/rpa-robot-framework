"""
Agent RPA GUI côté Windows exposant des mots-clés Robot Framework via le protocole
Remote Library (XML-RPC).

À lancer depuis un terminal Windows (PowerShell / CMD) :
    python windows_agent\\gui_agent.py
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes

import pyautogui
from robotremoteserver import RobotRemoteServer

# Sécurité PyAutoGUI : déplacer la souris dans le coin supérieur gauche stoppe le script
pyautogui.FAILSAFE = True

# --- Injection clavier Unicode via Win32 SendInput (compatible AZERTY / accents) ---
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", _INPUT_UNION),
    ]


def _send_unicode_char(char: str) -> None:
    """Envoie un caractère Unicode directement à la fenêtre Windows active."""
    code = ord(char)
    extra = ctypes.c_ulong(0)

    key_down = INPUT(
        type=INPUT_KEYBOARD,
        union=_INPUT_UNION(
            ki=KEYBDINPUT(
                wVk=0,
                wScan=code,
                dwFlags=KEYEVENTF_UNICODE,
                time=0,
                dwExtraInfo=ctypes.pointer(extra),
            )
        ),
    )
    key_up = INPUT(
        type=INPUT_KEYBOARD,
        union=_INPUT_UNION(
            ki=KEYBDINPUT(
                wVk=0,
                wScan=code,
                dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP,
                time=0,
                dwExtraInfo=ctypes.pointer(extra),
            )
        ),
    )
    inputs = (INPUT * 2)(key_down, key_up)
    ctypes.windll.user32.SendInput(2, ctypes.byref(inputs), ctypes.sizeof(INPUT))


CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002


def _set_clipboard_unicode(text: str) -> None:
    """Copie une chaîne Unicode (accents + emojis) dans le presse-papiers Windows."""
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL

    data = str(text).encode("utf-16-le") + b"\x00\x00"
    h_mem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
    if not h_mem:
        raise MemoryError("GlobalAlloc a échoué pour le presse-papiers.")
    ptr = kernel32.GlobalLock(h_mem)
    if not ptr:
        raise MemoryError("GlobalLock a échoué pour le presse-papiers.")
    ctypes.memmove(ptr, data, len(data))
    kernel32.GlobalUnlock(h_mem)

    for _ in range(5):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("Impossible d'ouvrir le presse-papiers Windows.")

    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(CF_UNICODETEXT, h_mem):
            raise RuntimeError("SetClipboardData a échoué.")
    finally:
        user32.CloseClipboard()


class WindowsGuiLibrary:
    """Mots-clés RPA GUI exposés à Robot Framework (WSL) via Remote Library."""

    def open_application(self, executable: str, wait_seconds: float = 1.5) -> str:
        """Lance une application Windows visible à l'écran (ex: notepad.exe ou 'code --new-window')."""
        subprocess.Popen(executable, shell=True)
        time.sleep(float(wait_seconds))
        return f"Application lancée : {executable}"

    def set_clipboard_text(self, text: str) -> str:
        """Copie du texte Unicode dans le presse-papiers Windows (pour Ctrl+V propre)."""
        _set_clipboard_unicode(text)
        return f"Presse-papiers mis à jour ({len(str(text))} caractères)"

    def open_file_on_windows(self, file_path: str, wait_seconds: float = 2.5) -> str:
        """Ouvre un fichier Windows (ex: .html, .txt) dans son application par défaut."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Fichier introuvable côté Windows : {file_path}")
        os.startfile(file_path)
        time.sleep(float(wait_seconds))
        return f"Fichier ouvert côté Windows : {file_path}"

    def wait_and_focus_window(
        self, title_keywords: str = "Bloc-notes,Notepad", timeout: float = 10.0
    ) -> str:
        """Attend qu'une fenêtre visible contenant un des mots-clés apparaisse et la met au premier plan."""
        keywords = [k.strip().lower() for k in str(title_keywords).split(",") if k.strip()]
        deadline = time.time() + float(timeout)
        user32 = ctypes.windll.user32

        while time.time() < deadline:
            found_hwnd = None
            found_title = ""

            @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            def _enum_proc(hwnd, _lparam):
                nonlocal found_hwnd, found_title
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length == 0:
                    return True
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value
                if any(k in title.lower() for k in keywords):
                    found_hwnd = hwnd
                    found_title = title
                    return False
                return True

            user32.EnumWindows(_enum_proc, 0)
            if found_hwnd:
                user32.ShowWindow(found_hwnd, 9)  # SW_RESTORE
                user32.SetForegroundWindow(found_hwnd)
                time.sleep(1.0)
                return f"Fenêtre active : {found_title}"
            time.sleep(0.25)

        raise TimeoutError(
            f"Aucune fenêtre trouvée correspondant à {keywords} après {timeout}s."
        )

    def type_text_live(self, text: str, interval: float = 0.05) -> str:
        """Tape du texte caractère par caractère en direct (compatible AZERTY et accents)."""
        delay = float(interval)
        for char in str(text):
            if char == "\n":
                pyautogui.press("enter")
            else:
                _send_unicode_char(char)
            if delay > 0:
                time.sleep(delay)
        return f"Texte saisi ({len(str(text))} caractères)"

    def press_hotkey(self, *keys: str) -> str:
        """Exécute un raccourci clavier Windows (ex: ctrl, s ou alt, f4)."""
        pyautogui.hotkey(*keys)
        time.sleep(0.4)
        return f"Raccourci envoyé : {'+'.join(keys)}"

    def press_key(self, key: str, wait_seconds: float = 0.5) -> str:
        """Appuie sur une touche unique (ex: enter, esc, tab)."""
        pyautogui.press(key)
        time.sleep(float(wait_seconds))
        return f"Touche envoyée : {key}"

    def sleep_windows(self, seconds: float = 1.0) -> None:
        """Pause côté Windows pour rendre l'automatisation lisible à l'écran."""
        time.sleep(float(seconds))

    def take_screenshot(self, output_path: str) -> str:
        """Prend une capture d'écran Windows et l'enregistre au chemin Windows fourni."""
        parent = os.path.dirname(output_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        image = pyautogui.screenshot()
        image.save(output_path)
        return f"Capture enregistrée : {output_path}"


if __name__ == "__main__":
    host = sys.argv[1] if len(sys.argv) > 1 else "0.0.0.0"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8270
    print(f"[Windows GUI Agent] Démarrage sur http://{host}:{port} (Ctrl+C pour arrêter)")
    RobotRemoteServer(WindowsGuiLibrary(), host=host, port=port)
