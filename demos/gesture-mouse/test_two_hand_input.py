import unittest
from types import SimpleNamespace

from swipe_decoder import KEYS, SwipeDecoder
from swipe_keyboard import Keyboard, direct_key_at, draw
from two_hand_input import TwoHandInput


def hands(key, closed=False):
    target_x, target_y = KEYS[key]
    index_x = 0.53 + 0.39 * target_x / 959
    index_y = 0.16 + 0.68 * target_y / 619
    pointer = [SimpleNamespace(x=0.72, y=0.5) for _ in range(21)]
    pointer[8] = SimpleNamespace(x=index_x, y=index_y)
    trigger = [SimpleNamespace(x=0.3, y=0.5) for _ in range(21)]
    trigger[5].x, trigger[17].x = 0.24, 0.36
    trigger[4].x = 0.2
    trigger[8].x = trigger[12].x = 0.22 if closed else 0.31
    return [trigger, pointer]


class TwoHandTests(unittest.TestCase):
    def test_close_and_hold_enters_one_letter_and_reopen_allows_repeat(self):
        control = TwoHandInput()
        for now in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
            if now == 0:
                entries = []
            closed = now in (0.2, 0.3, 0.4, 0.7, 0.8)
            _, key = control.update(hands("d", closed), now, 1.0, direct_key_at)
            if key:
                entries.append(key)
        self.assertEqual(entries, ["d", "d"])

    def test_loss_disarms_and_closed_hand_cannot_restart(self):
        control = TwoHandInput()
        control.update(hands("d"), 0.0, 1.0, direct_key_at)
        control.update(hands("d"), 0.1, 1.0, direct_key_at)
        self.assertEqual(control.update(hands("d")[:1], 0.2, 1.0, direct_key_at), (None, None))
        for now in (0.3, 0.4):
            _, key = control.update(hands("d", True), now, 1.0, direct_key_at)
            self.assertIsNone(key)

    def test_french_text_does_not_require_dictionary_and_screen_draws(self):
        keyboard = Keyboard(SwipeDecoder(["salut"]))
        for key in "j’espère dragon":
            keyboard.type_key(key)
        self.assertEqual(keyboard.text, "j’espère dragon")
        self.assertEqual(draw(keyboard, None, True, False, TwoHandInput()).shape, (620, 960, 3))
