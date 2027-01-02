"""Synthetic Tk rendering checks, with no database, credentials or network."""
import sys
import tkinter as tk
import unittest

from mansecalendar.windows_hint import SaveHint


@unittest.skipUnless(sys.platform == "win32", "Windows Tk")
class WindowsSaveHint(unittest.TestCase):
    def test_scaled_hint_wraps_and_shrinks_back(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.maxsize(2400, 900)
        message = "명식을 저장한 뒤 ‘저장된 만세력 조회’에서 열면 대운별 세운과 절운을 비교할 수 있습니다."
        for scale in (1, 1.25, 1.5, 2):
            root.tk.call("tk", "scaling", 96 * scale / 72)
            hint = SaveHint(root, message, ("Malgun Gothic", 11, "bold"))
            hint.pack(fill="x")
            label = hint.label
            heights = []
            for width in (1040, 440, 680, 1040):
                with self.subTest(scale=scale, width=width):
                    root.geometry(f"{round(width*scale)}x500")
                    root.update()
                    self.assertEqual(label.get("1.0", "end-1c"), message)
                    self.assertEqual(label.get(*label.tag_ranges("browse")), "‘저장된 만세력 조회’")
                    self.assertEqual(label.tag_cget("browse", "foreground"), "#FFDF73")
                    self.assertEqual(label.cget("bg"), "#163455")
                    self.assertEqual(label.cget("fg"), "white")
                    self.assertEqual(hint.face.actual("weight"), "bold")
                    self.assertEqual(label.yview(), (0.0, 1.0))
                    self.assertIsNotNone(label.bbox("end-2c"))
                    self.assertGreater(label.winfo_y(), 7 * hint.unit)
                    self.assertGreater(hint.winfo_height() - label.winfo_y() - label.winfo_height(),
                                       7 * hint.unit)
                    items = hint.find_all()
                    outlines = [hint.itemcget(i, "outline") for i in items if hint.type(i) == "polygon"]
                    self.assertEqual(outlines[-2:], ["#FFD365", "#F1BC4E"])
                    circle, = (i for i in items if hint.type(i) == "oval")
                    self.assertEqual(hint.itemcget(circle, "fill"), "#FFD66A")
                    self.assertLess(hint.bbox(circle)[2], label.winfo_x())
                    mark, = (i for i in items if hint.type(i) == "text")
                    self.assertEqual(hint.itemcget(mark, "text"), "!")
                    self.assertEqual(hint.itemcget(mark, "fill"), "#163455")
                    heights.append(hint.winfo_height())
            self.assertEqual(heights[0], heights[-1])
            self.assertGreater(heights[1], heights[0])
            hint.destroy()
