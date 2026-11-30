"""Loader dan pemutar efek visual (VFX) berbasis sprite sheet one-shot."""
import os
import pygame


class VFXSheet:
    """Menyimpan frame sprite sheet VFX beserta metadata pivot dan FPS."""

    def __init__(self, image_path, frame_size, total_frames, cols, fps=30, pivot=(0, 0), support_flip=False):
        self.fw, self.fh = frame_size
        self.total_frames = total_frames
        self.fps = fps
        self.pivot = pivot
        self.frames = []
        self.frames_flip = []

        if not os.path.exists(image_path):
            return

        raw = pygame.image.load(image_path)
        sheet = raw.convert_alpha() if pygame.display.get_surface() is not None else raw

        for i in range(total_frames):
            col = i % cols
            row = i // cols
            rect = (col * self.fw, row * self.fh, self.fw, self.fh)
            frame = sheet.subsurface(rect).copy()
            self.frames.append(frame)
            if support_flip:
                self.frames_flip.append(pygame.transform.flip(frame, True, False))


class VFXManager:
    """Mengelola instance efek visual aktif yang diputar sekali lalu dihapus."""

    def __init__(self):
        self.sheets = {}
        self.active = []

    def register(self, name, sheet):
        """Mendaftarkan VFXSheet dengan nama tertentu."""
        self.sheets[name] = sheet

    def spawn(self, name, world_x, world_y, flip_x=False):
        """Memunculkan efek one-shot pada koordinat dunia (world_x, world_y)."""
        sheet = self.sheets.get(name)
        if sheet is None or not sheet.frames:
            return
        self.active.append({
            "sheet": sheet,
            "x": float(world_x),
            "y": float(world_y),
            "flip_x": flip_x,
            "t": 0.0,
        })

    def update(self, dt):
        """Memajukan timer animasi dan menghapus efek yang sudah selesai."""
        remaining = []
        for fx in self.active:
            sheet = fx["sheet"]
            fx["t"] += dt * sheet.fps
            if int(fx["t"]) < sheet.total_frames:
                remaining.append(fx)
        self.active = remaining

    def draw(self, surface, camera_offset=(0, 0)):
        """Menggambar seluruh efek aktif sesuai pivot dan offset kamera."""
        ox, oy = camera_offset
        for fx in self.active:
            sheet = fx["sheet"]
            idx = int(fx["t"])
            if idx >= sheet.total_frames:
                continue

            if fx["flip_x"] and sheet.frames_flip:
                img = sheet.frames_flip[idx]
                px = sheet.fw - sheet.pivot[0]
            else:
                img = sheet.frames[idx]
                px = sheet.pivot[0]
            py = sheet.pivot[1]

            surface.blit(img, (fx["x"] - px - ox, fx["y"] - py - oy))

    def clear(self):
        """Menghapus seluruh efek yang sedang berjalan."""
        self.active.clear()
