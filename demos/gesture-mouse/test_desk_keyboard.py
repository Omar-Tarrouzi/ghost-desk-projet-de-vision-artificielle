from types import SimpleNamespace
import unittest
from unittest.mock import patch

import cv2
import numpy as np
from desk_keyboard import Tap, suggest, edit_cost, observe, run_desk, HEADER
from group_keyboard import GroupKeyboard
from overlay_preview import Keyboard


class DeskTests(unittest.TestCase):
    def test_relative_motion_one_event_and_rearm(self):
        tap = Tap()
        stroke = [0]*5 + [.16]*4 + [0]*10
        events = [tap.update("A", y, i*.04) for i,y in enumerate(stroke*2)]
        self.assertEqual([e for e in events if e], ["A","A"])

    def test_hover_loss_and_long_hold(self):
        for seq in ([0,.02]*12, [0]*4+[.18]*4+[None]+[0]*5,
                    [0]*5+[.2]*22+[0]*5):
            tap = Tap()
            self.assertFalse(any(tap.update("Q" if y is not None else None, y, i*.04)
                                 for i,y in enumerate(seq)))

    def test_position_and_palm_translation(self):
        board = Keyboard([(0,0),(550,0),(550,200),(0,200)],550,200)
        hand = [SimpleNamespace(x=.1,y=.4) for _ in range(21)]
        hand[17].x = .23
        hand[8].y = .12
        _, key, before = observe(board,[hand],550,200)
        self.assertEqual(key,"A")
        for p in hand:
            p.y += .01
        self.assertAlmostEqual(observe(board,[hand],550,200)[2],before)
        self.assertIsNone(observe(board,[],550,200)[1])

    def test_correction(self):
        self.assertLess(edit_cost("salit","salut"), edit_cost("salxt","salut"))
        self.assertEqual(suggest("salit")[0],"salut")
        self.assertIn("bonjour", suggest("bonjor"))
        self.assertEqual(suggest("zzzzzz"), ())

    def test_live_path_with_mock_camera_and_one_tap(self):
        state = GroupKeyboard()
        camera = SimpleNamespace(read=lambda: (True,np.zeros((460,960,3),np.uint8)))
        actions = iter([(40,50),(920,50),(920,410),(40,410),ord("t")]+[255]*11+[27])
        callbacks = []
        def wait(delay):
            action = next(actions)
            if isinstance(action,tuple):
                callbacks[0](cv2.EVENT_LBUTTONDOWN,action[0],HEADER+action[1],0,None)
                return 255
            return action
        def sample(y):
            points = [SimpleNamespace(x=.08,y=.38) for _ in range(21)]
            points[17].x = .18
            points[8].y = y/460
            return [points]
        samples = [sample(y) for y in [90]*5+[108]*4+[90]*4]
        with (patch.object(cv2,"setMouseCallback",side_effect=lambda _,f:callbacks.append(f)),
             patch.object(cv2,"imshow"), patch.object(cv2,"waitKey",side_effect=wait),
             patch.object(cv2,"getWindowProperty",return_value=1),
             patch("desk_keyboard.monotonic",side_effect=[i*.04 for i in range(20)]),
             patch("desk_keyboard.landmarks",side_effect=samples)):
            run_desk(state,camera,None,"test")
        self.assertEqual(state.text,"a")

    def test_offline_ui_click_edit_and_accept(self):
        state = GroupKeyboard()
        state.text = "je sali"
        callback = []
        def wait(delay):
            if not callback:
                return 27
            callback.pop()(cv2.EVENT_LBUTTONDOWN,425,HEADER+110,0,None)
            return 255
        with (patch.object(cv2,"setMouseCallback",side_effect=lambda _,f:callback.append(f)),
             patch.object(cv2,"imshow"), patch.object(cv2,"waitKey",side_effect=wait),
             patch.object(cv2,"getWindowProperty",return_value=1)):
            run_desk(state,None,None,"test")
        self.assertEqual(state.text,"je salit")
        with (patch.object(cv2,"setMouseCallback"), patch.object(cv2,"imshow"),
             patch.object(cv2,"waitKey",side_effect=[49,27]), patch.object(cv2,"getWindowProperty",return_value=1)):
            run_desk(state,None,None,"test")
        self.assertEqual(state.text,"je salut ")
