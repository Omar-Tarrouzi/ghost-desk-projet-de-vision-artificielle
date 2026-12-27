import ctypes
import os
import unittest
from unittest.mock import Mock

from live_keyboard import DesktopDraft, Input, unicode_events


class DesktopDraftTests(unittest.TestCase):
    def setUp(self):
        self.pressed = set()
        self.target = (5, os.getpid() + 1)
        self.output = Mock()
        self.output.held.side_effect = self.pressed.__contains__
        self.output.foreground.return_value = self.target, "Éditeur"
        self.output.send.return_value = None
        self.draft = DesktopDraft(self.output)

    def press(self, key, enabled=True):
        self.pressed.clear()
        self.draft.poll("prêt", enabled)
        self.pressed.add(key)
        return self.draft.poll("prêt", enabled)

    def test_only_explicit_send_to_selected_window(self):
        self.assertFalse(self.press(0x78)[0])
        self.press(0x76)
        self.output.foreground.return_value = (6, self.target[1]), "Autre fenêtre"
        self.assertFalse(self.press(0x78)[0])
        self.output.send.assert_not_called()
        self.output.foreground.return_value = self.target, "Éditeur"
        self.assertTrue(self.press(0x78)[0])
        self.assertFalse(self.draft.poll("prêt", True)[0])
        self.output.send.assert_called_once_with(self.target, "prêt")

    def test_own_window_calibration_and_failed_send(self):
        self.output.foreground.return_value = (7, os.getpid()), "GhostDesk"
        self.press(0x76)
        self.assertIsNone(self.draft.target)
        self.output.foreground.return_value = self.target, "Éditeur"
        self.press(0x76)
        self.assertFalse(self.press(0x78, enabled=False)[0])
        self.output.send.assert_not_called()
        self.output.send.return_value = "Envoi bloqué"
        self.assertEqual(self.press(0x78), (False, "Envoi bloqué"))

    @unittest.skipUnless(os.name == "nt", "Windows ABI")
    def test_utf16_event_pairs_and_layout(self):
        self.assertEqual(ctypes.sizeof(Input), 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28)
        encoded = [(e.data.keyboard.scan, e.data.keyboard.flags) for e in unicode_events("é😀")]
        self.assertEqual(encoded, [(u, f) for u in (0xE9, 0xD83D, 0xDE00) for f in (4, 6)])
