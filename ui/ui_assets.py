"""
Helper aset UI bersama (HUD, Toast, Victory Modal):
- load_image(): muat PNG dari assets/ui/ sekali saja (cache), None jika tidak ada
- Panel: bingkai 9-slice yang bisa digambar di ukuran berapa pun; kalau file PNG
  tidak ditemukan, otomatis memakai gaya gambar prosedural lama (tanpa crash)
- load_font(): muat .ttf dari assets/fonts/ dengan fallback ke SysFont
"""
import os
import pygame

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_DIR = os.path.join(_ROOT, "assets", "ui")
FONT_DIR = os.path.join(_ROOT, "assets", "fonts")

_image_cache = {}


def load_image(name):
    """Muat assets/ui/<name> satu kali. Mengembalikan Surface atau None."""
    if name in _image_cache:
        return _image_cache[name]

    path = os.path.join(UI_DIR, name)
    try:
        img = pygame.image.load(path)
        # convert_alpha() butuh display sudah dibuat; kalau belum, pakai apa adanya.
        if pygame.display.get_surface() is not None:
            img = img.convert_alpha()
    except (pygame.error, FileNotFoundError, OSError):
        img = None

    _image_cache[name] = img
    return img


def load_font(filename, size, fallback_name="consolas", bold=False):
    """Muat font .ttf dari assets/fonts/; jika tidak ada, pakai SysFont."""
    path = os.path.join(FONT_DIR, filename)
    if os.path.isfile(path):
        try:
            return pygame.font.Font(path, size)
        except (pygame.error, OSError):
            pass
    return pygame.font.SysFont(fallback_name, size, bold=bold)


class Panel:
    """
    Bingkai 9-slice. Empat sudut disalin apa adanya, empat sisi dan bagian tengah
    di-stretch (nearest neighbour, jadi tetap tajam). Hasil per ukuran di-cache.

    image_name        : nama file di assets/ui/
    border            : lebar sudut pada gambar sumber (px)
    fallback_*        : gaya gambar prosedural jika PNG tidak ada
    """

    def __init__(self, image_name, border=10,
                 fallback_fill=(12, 14, 20, 220),
                 fallback_border=(92, 104, 150),
                 fallback_width=2,
                 fallback_radius=6):
        self.image = load_image(image_name)
        self.border = border
        self.fallback_fill = fallback_fill
        self.fallback_border = fallback_border
        self.fallback_width = fallback_width
        self.fallback_radius = fallback_radius
        self._cache = {}

    @property
    def min_size(self):
        return self.border * 2

    def surface(self, w, h):
        w = max(int(w), self.min_size)
        h = max(int(h), self.min_size)
        key = (w, h)
        surf = self._cache.get(key)
        if surf is None:
            surf = self._build(w, h)
            self._cache[key] = surf
        return surf

    def draw(self, screen, x, y, w, h):
        """Gambar panel di (x, y) berukuran w x h. Mengembalikan pygame.Rect."""
        surf = self.surface(w, h)
        screen.blit(surf, (x, y))
        return pygame.Rect(x, y, *surf.get_size())

    # -- internal ----------------------------------------------------------
    def _build(self, w, h):
        if self.image is None:
            return self._build_fallback(w, h)
        return self._build_nine_slice(w, h)

    def _build_fallback(self, w, h):
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(surf, self.fallback_fill, surf.get_rect(),
                         border_radius=self.fallback_radius)
        pygame.draw.rect(surf, self.fallback_border, surf.get_rect(),
                         width=self.fallback_width, border_radius=self.fallback_radius)
        return surf

    def _build_nine_slice(self, w, h):
        img = self.image
        iw, ih = img.get_size()
        b = min(self.border, iw // 2, ih // 2)

        out = pygame.Surface((w, h), pygame.SRCALPHA)

        src_x = (0, b, iw - b)
        src_w = (b, iw - 2 * b, b)
        dst_x = (0, b, w - b)
        dst_w = (b, w - 2 * b, b)

        src_y = (0, b, ih - b)
        src_h = (b, ih - 2 * b, b)
        dst_y = (0, b, h - b)
        dst_h = (b, h - 2 * b, b)

        for row in range(3):
            for col in range(3):
                sw, sh = src_w[col], src_h[row]
                dw, dh = dst_w[col], dst_h[row]
                if sw <= 0 or sh <= 0 or dw <= 0 or dh <= 0:
                    continue
                piece = img.subsurface(pygame.Rect(src_x[col], src_y[row], sw, sh))
                if (sw, sh) != (dw, dh):
                    piece = pygame.transform.scale(piece, (dw, dh))
                out.blit(piece, (dst_x[col], dst_y[row]))
        return out
