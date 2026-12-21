import unittest
import numpy as np
from group_keyboard import GroupKeyboard, GROUPS, draw
from test_mouse_gestures import hand


class GroupTests(unittest.TestCase):
    def test_all_keys_and_editing(self):
        board = GroupKeyboard()
        for i, letters in enumerate(GROUPS):
            for j, letter in enumerate(letters):
                board.select(i)
                board.select(j)
                self.assertTrue(board.text.endswith(letter.lower()))
        board.select(6)
        board.select(0)
        board.select(8)
        self.assertTrue(board.text.endswith(" "))
        board.select(7)
        self.assertFalse(board.text.endswith(" "))

    def test_completion(self):
        board = GroupKeyboard()
        board.text = "je su"
        board.accept(0)
        self.assertEqual(board.text, "je suis ")

    def test_gaze_aim_and_pinch_only_once(self):
        board = GroupKeyboard()
        for i, pose in enumerate(("open","left","left","left")):
            board.update([hand(pose)], i/10, 1, True, np.array([0.45,0.15]))
        self.assertEqual(board.group, 1)
        self.assertEqual(board.text, "")
        self.assertIsNone(board.update([], .5, 1, True, None)[0])
        board.calibration = (None, None, 3)
        self.assertEqual(draw(board, 1, True).shape, (620,960,3))

    def test_hand_only_and_tracking_loss(self):
        board = GroupKeyboard()
        board.update([hand()], 0, 1, False)
        board.update([hand("left")], .1, 1, False)
        board.update([], .2, 1, False)
        board.update([hand("left")], .3, 1, False)
        self.assertIsNone(board.group)
        for i, pose in enumerate(("open","left","left")):
            board.update([hand(pose)], .4+i/10, 1, False)
        self.assertEqual(board.group, 0)
