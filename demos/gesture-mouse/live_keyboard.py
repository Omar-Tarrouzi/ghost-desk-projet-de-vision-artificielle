"""Send a confirmed draft to an explicitly selected Windows window."""

import ctypes as ct
from ctypes import wintypes as wt
import os


class MouseInput(ct.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("data", wt.DWORD),
                ("flags", wt.DWORD), ("time", wt.DWORD), ("extra", ct.c_size_t)]


class KeyboardInput(ct.Structure):
    _fields_ = [("vk", wt.WORD), ("scan", wt.WORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("extra", ct.c_size_t)]


class InputData(ct.Union):
    _fields_ = [("mouse", MouseInput), ("keyboard", KeyboardInput)]


class Input(ct.Structure):
    _fields_ = [("kind", wt.DWORD), ("data", InputData)]


def unicode_events(text):
    encoded = text.encode("utf-16-le")
    return [Input(1, InputData(keyboard=KeyboardInput(0, encoded[i] | encoded[i+1] << 8, flag, 0, 0)))
            for i in range(0, len(encoded), 2) for flag in (4, 6)]


class WindowsTyping:
    def __init__(self):
        api = ct.WinDLL("user32", use_last_error=True)
        api.GetForegroundWindow.restype = wt.HWND
        api.GetWindowThreadProcessId.argtypes = (wt.HWND, ct.POINTER(wt.DWORD))
        api.GetWindowTextW.argtypes = (wt.HWND, wt.LPWSTR, ct.c_int)
        api.GetAsyncKeyState.argtypes = (ct.c_int,)
        api.GetAsyncKeyState.restype = ct.c_short
        api.SendInput.argtypes = (wt.UINT, ct.POINTER(Input), ct.c_int)
        api.SendInput.restype = wt.UINT
        self.api = api

    def held(self, key):
        return bool(self.api.GetAsyncKeyState(key) & 0x8000)

    def foreground(self):
        window = self.api.GetForegroundWindow()
        pid = wt.DWORD()
        if window and self.api.GetWindowThreadProcessId(window, ct.byref(pid)):
            title = ct.create_unicode_buffer(160)
            self.api.GetWindowTextW(window, title, len(title))
            return (window, pid.value), title.value
        return None, ""

    def send(self, target, text):
        events = unicode_events(text)
        batch = (Input * len(events))(*events)
        if any(self.held(key) for key in (0x10, 0x11, 0x12, 0x5B, 0x5C)):
            return "Relâchez les touches de modification puis réessayez."
        if self.foreground()[0] != target:
            return "Revenez dans la fenêtre cible avant l’envoi."
        count = self.api.SendInput(len(batch), batch, ct.sizeof(Input))
        if count != len(batch):
            return "Envoi incomplet ou bloqué. Vérifiez l’application cible avant de réessayer."
        return None


class DesktopDraft:
    def __init__(self, output):
        self.output = output
        self.target = None
        self.title = ""
        self.previous = (output.held(0x76), output.held(0x78))

    @property
    def hint(self):
        target = self.title[:30] if self.target else "Aucune cible"
        return f"F7 Choisir la fenêtre    F9 Envoyer le texte    ·    {target}"

    def poll(self, text, enabled):
        keys = self.output.held(0x76), self.output.held(0x78)
        choose, send = (held and not old for held, old in zip(keys, self.previous))
        self.previous = keys
        if not enabled or not (choose or send):
            return False, ""
        handle, title = self.output.foreground()
        if choose:
            self.target = handle if handle and handle[1] != os.getpid() else None
            self.title = title or "Fenêtre sans titre"
            return False, f"Cible · {self.title[:55]}" if self.target else "Activez l’application cible, puis F7."
        if self.target is None or handle != self.target:
            return False, "Activez la fenêtre sélectionnée avec F7."
        if not text.strip():
            return False, "Le brouillon est vide."
        error = self.output.send(self.target, text)
        return (False, error) if error else (True, "Texte envoyé. Vérifiez l’application cible.")
