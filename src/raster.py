import freetype as ft
import numpy as np


class Raster:
    def __init__(self, file, size=24, hint=True, mode='mono', threshold=128):
        self.face = ft.Face(str(file))
        self.face.set_pixel_sizes(0, size)
        self.size = size
        self.flags = ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_BITMAP
        self.mode = mode
        self.threshold = threshold
        if not hint:
            self.flags |= ft.FT_LOAD_NO_HINTING
        if mode == 'mono':
            self.flags |= ft.FT_LOAD_TARGET_MONO | ft.FT_LOAD_MONOCHROME
        elif mode != 'gray':
            raise ValueError(mode)

    def pixels(self, gid):
        self.face.load_glyph(gid, self.flags)
        slot = self.face.glyph
        b = slot.bitmap
        if not b.width or not b.rows:
            return np.zeros((0, 0), np.uint8), 0, 0
        arr = np.frombuffer(bytes(b.buffer), np.uint8).reshape(b.rows, b.pitch)
        if self.mode == 'mono':
            arr = np.unpackbits(arr, axis=1)
        else:
            arr = (arr >= self.threshold).astype(np.uint8)
        return arr[:, :b.width], slot.bitmap_left, slot.bitmap_top

    def cell(self, gid, width, dx=0):
        n = self.size
        arr, x, top = self.pixels(gid)
        x += dx
        y = round(n * .88) - top
        result = np.zeros((n, width), np.uint8)
        h, w = arr.shape
        a, b = max(0, x), max(0, y)
        c, d = min(width, x+w), min(n, y+h)
        if c>a and d>b:
            result[b:d,a:c] = arr[b-y:d-y,a-x:c-x]
        return result
