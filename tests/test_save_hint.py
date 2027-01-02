"""Synthetic Tk rendering checks, with no database, credentials or network."""
import sys
import tkinter as tk
import unittest

from mansecalendar.save_hint import SaveHint


def contrast(widget, foreground, background):
    """Relative luminance of the actual Tk colors (sRGB)."""
    def linear(value):
        x = value / 65535
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    def luminance(color):
        r, g, b = map(linear, widget.winfo_rgb(color))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    light, dark = sorted(map(luminance, (foreground, background)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


@unittest.skipUnless(sys.platform in ("win32", "darwin"), "Desktop Tk")
class DesktopSaveHint(unittest.TestCase):
    def test_scaled_hint_wraps_and_shrinks_back(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.maxsize(2400, 900)
        message = "명식을 저장한 뒤 ‘저장된 만세력 조회’에서 열면 대운별 세운과 절운을 비교할 수 있습니다."
        mac = sys.platform == "darwin"
        if mac:
            from mansecalendar.macos.ui import family
            self.assertEqual(root.tk.call("tk", "windowingsystem"), "aqua")
            face = family(root)
        for scale in (1, 1.25, 1.5, 2):
            if mac:
                # Aqua uses logical points. Enlarge the type, not the window,
                # to exercise wrapping independently of the runner's display.
                bold = (face, round(13 * scale), "bold")
            else:
                root.tk.call("tk", "scaling", 96 * scale / 72)
                bold = ("Malgun Gothic", 11, "bold")
            hint = SaveHint(root, message, bold)
            hint.pack(fill="x")
            label = hint.label
            heights = []
            lines = []
            for width in (1040, 440, 680, 1040):
                with self.subTest(scale=scale, width=width):
                    root.geometry(f"{width if mac else round(width*scale)}x500")
                    root.update()
                    self.assertEqual(label.get("1.0", "end-1c"), message)
                    self.assertEqual(label.get(*label.tag_ranges("browse")), "‘저장된 만세력 조회’")
                    self.assertEqual(label.tag_cget("browse", "foreground"), "#FFDF73")
                    self.assertEqual(label.cget("bg"), "#163455")
                    self.assertEqual(label.cget("fg"), "white")
                    self.assertEqual(hint.face.actual("weight"), "bold")
                    self.assertEqual(label.yview(), (0.0, 1.0))
                    self.assertIsNotNone(label.bbox("end-2c"))
                    for index, char in enumerate(message):
                        if char.isspace():
                            continue
                        box = label.bbox(f"1.0+{index}c")
                        self.assertIsNotNone(box, index)
                        x, y, w, h = box
                        self.assertTrue(0 <= x < x+w <= label.winfo_width(), (index, box))
                        self.assertTrue(0 <= y < y+h <= label.winfo_height(), (index, box))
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
                    navy = label.cget("bg")
                    white = contrast(label, label.cget("fg"), navy)
                    gold = contrast(label, label.tag_cget("browse", "foreground"), navy)
                    icon = contrast(hint, hint.itemcget(mark, "fill"), hint.itemcget(circle, "fill"))
                    self.assertGreaterEqual(min(white, gold, icon), 4.5)
                    self.assertTrue(all(contrast(hint, color, navy) >= 3 for color in outlines[-2:]))
                    heights.append(hint.winfo_height())
                    lines.append(label.cget("height"))
            print(f"Save tip: {bold[0]} {bold[1]}pt, scale {scale}, lines {lines}, "
                  f"contrast (text/gold/mark) {white:.2f}/{gold:.2f}/{icon:.2f}")
            self.assertEqual(heights[0], heights[-1])
            self.assertGreater(heights[1], heights[0])
            hint.destroy()
