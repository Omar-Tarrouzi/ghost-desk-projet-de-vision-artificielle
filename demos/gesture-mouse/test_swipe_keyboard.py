import unittest
from pathlib import Path

import numpy as np

from swipe_decoder import KEYS, SwipeDecoder, fold
from swipe_keyboard import CHOICES, Keyboard, draw


class SwipeTests(unittest.TestCase):
    def setUp(self):
        self.decoder = SwipeDecoder(Path(__file__).with_name("words_fr.txt")
                                    .read_text(encoding="utf-8").splitlines())

    def test_reference_paths_rank_first(self):
        for word in ("salut", "bonjour", "merci", "café"):
            with self.subTest(word=word):
                path = [KEYS[c] for c in fold(word)]
                guesses = self.decoder.suggest([p for p in path for _ in range(4)])
                self.assertLessEqual(len(guesses), 3)
                self.assertEqual(guesses[0], word)

    def test_long_word_and_phrase_with_off_center_traces(self):
        keyboard = Keyboard(self.decoder)
        for word in ("autodidacte", "je", "suis"):
            path = np.array([KEYS[c] for c in word], dtype=float)
            path += [(10 if i % 2 else -8, 8 if i % 3 else -12) for i in range(len(path))]
            keyboard.start(path[0], "mouse")
            for point in path[1:-1]:
                keyboard.move(point, "mouse")
            keyboard.finish(path[-1], "mouse")
            self.assertEqual(keyboard.suggestions[0], word)
            keyboard.accept(0)
        self.assertEqual(keyboard.text.strip(), "autodidacte je suis")

    def test_unrelated_trace_leaves_suggestions_empty(self):
        decoder = SwipeDecoder(["alors", "salut", "merci"])
        self.assertEqual(decoder.suggest([KEYS[c] for c in "autodidacte"]), ())

    def test_same_decoder_for_mouse_and_camera_and_select_word(self):
        results = []
        for source in ("mouse", "pinch", "space"):
            keyboard = Keyboard(self.decoder)
            path = [KEYS[c] for c in "merci"]
            keyboard.start(path[0], source)
            for p in path[1:-1]:
                keyboard.move(p, source)
            keyboard.finish(path[-1], source)
            results.append(keyboard.suggestions)
            x, y, _, _ = CHOICES[0]
            keyboard.start((x + 10, y + 10), source)
            keyboard.finish((x + 10, y + 10), source)
            self.assertEqual(keyboard.text, "merci ")
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[1], results[2])

    def test_click_types_one_letter_and_tracking_loss_discards_trace(self):
        keyboard = Keyboard(self.decoder)
        keyboard.start(KEYS["a"], "mouse")
        keyboard.finish(KEYS["a"], "mouse")
        self.assertEqual(keyboard.text, "a")
        keyboard.start(KEYS["s"], "pinch")
        keyboard.move(KEYS["t"], "pinch")
        keyboard.cancel()
        keyboard.finish(KEYS["a"], "pinch")
        self.assertFalse(keyboard.suggestions)
        self.assertEqual(keyboard.text, "a")

    def test_display_handles_french_suggestions(self):
        keyboard = Keyboard(self.decoder)
        keyboard.suggestions = ("café", "école", "thé")
        self.assertEqual(draw(keyboard, KEYS["a"], False, False).shape, (620, 960, 3))
