"""Loader dan pemutar animasi spritesheet pixel-art untuk karakter Ignis & Cryo."""
import json
import os
import pygame


class SpriteAnimator:
    def __init__(self, sheet_path, meta_path, character, scale=1.5):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)

        self.fw, self.fh = meta["frame_size"]
        self.scale = scale
        self.scaled_w = max(1, int(round(self.fw * scale)))
        self.scaled_h = max(1, int(round(self.fh * scale)))
        self.ground_y = int(round(meta.get("ground_y", self.fh) * scale))
        self.anims = meta["characters"][character]["animations"]

        raw_sheet = pygame.image.load(sheet_path)
        if pygame.display.get_surface() is not None:
            sheet = raw_sheet.convert_alpha()
        else:
            sheet = raw_sheet

        self.frames = {}
        self.frames_flip = {}
        for name, anim in self.anims.items():
            row_frames = []
            for i in range(anim["frames"]):
                rect = (i * self.fw, anim["row"] * self.fh, self.fw, self.fh)
                frame = sheet.subsurface(rect).copy()
                if scale != 1:
                    frame = pygame.transform.scale(frame, (self.scaled_w, self.scaled_h))
                row_frames.append(frame)
            self.frames[name] = row_frames
            self.frames_flip[name] = [
                pygame.transform.flip(frame, True, False) for frame in row_frames
            ]

        self.name = "idle"
        self.t = 0.0
        self.index = 0
        self.finished = False

    def play(self, name, restart=False):
        """Mengganti animasi aktif tanpa me-restart jika animasi masih sama."""
        if name not in self.anims:
            name = "idle"
        if name != self.name or restart:
            self.name = name
            self.t = 0.0
            self.index = 0
            self.finished = False

    def update(self, dt):
        """Memajukan frame animasi sesuai fps dan aturan loop pada animations.json."""
        anim = self.anims[self.name]
        self.t += dt * anim["fps"]
        total = anim["frames"]
        idx = int(self.t)
        if anim["loop"]:
            start = anim.get("loop_start", 0)
            if idx >= total:
                idx = start + (idx - start) % (total - start)
                self.t = idx + (self.t - int(self.t))
        else:
            if idx >= total:
                idx = total - 1
                self.finished = True
        self.index = idx

    def image(self, flip=False):
        """Mengembalikan Surface frame aktif sesuai arah hadap."""
        bank = self.frames_flip if flip else self.frames
        return bank[self.name][self.index]

    @staticmethod
    def load_cropped_pose(sheet_path, meta_path, character, anim_name, frame_idx=0, target_h=116):
        """Mengekstrak satu frame pose yang di-crop ke bounding box untuk UI/menu."""
        if not (os.path.exists(sheet_path) and os.path.exists(meta_path)):
            return None
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        fw, fh = meta["frame_size"]
        anim = meta["characters"][character]["animations"][anim_name]
        clamped_idx = max(0, min(frame_idx, anim["frames"] - 1))

        raw_sheet = pygame.image.load(sheet_path)
        sheet = raw_sheet.convert_alpha() if pygame.display.get_surface() is not None else raw_sheet
        frame = sheet.subsurface((clamped_idx * fw, anim["row"] * fh, fw, fh)).copy()
        bbox = frame.get_bounding_rect()
        if bbox.width > 0 and bbox.height > 0:
            frame = frame.subsurface(bbox).copy()

        w, h = frame.get_size()
        scale = target_h / max(1, h)
        return pygame.transform.scale(frame, (max(1, int(round(w * scale))), target_h))
