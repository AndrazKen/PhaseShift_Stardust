"""
Main Menu PhaseShift: Thermodynamic Duo.
Menggunakan sistem Panel 9-slice, ornamen dari assets/ui/, dan pose karakter asli.
"""
import math
import os
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_BG, COLOR_IGNIS_GLOW, COLOR_CRYO_GLOW,
    COLOR_TITLE, COLOR_MODE
)
from core.state import GameMode
from engine.audio import get_audio
from engine.sprite_animator import SpriteAnimator
from ui.ui_assets import Panel, load_image

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT_MUTED = (182, 192, 214)
ACCENT_GOLD = (245, 205, 95)
DANGER_TEXT = (245, 145, 145)

_POSE_MAP = {
    "idle": ("idle", 0),
    "heat_stance": ("special", 5),
    "frost_cast": ("special", 5),
}


def _load_pose(char_name, pose_name, target_h=116):
    sprites_dir = os.path.join(_ROOT, "assets", "sprites")
    sheet_path = os.path.join(sprites_dir, f"spritesheet_{char_name}.png")
    meta_path = os.path.join(sprites_dir, "animations.json")
    anim_name, frame_idx = _POSE_MAP.get(pose_name, (pose_name, 0))
    return SpriteAnimator.load_cropped_pose(
        sheet_path, meta_path, char_name, anim_name, frame_idx, target_h
    )


def _draw_keycap(surface, font, x, y, text, border_color):
    lbl = font.render(text, True, COLOR_TITLE)
    w = max(28, lbl.get_width() + 14)
    h = 25
    rect = pygame.Rect(x, y, w, h)
    pygame.draw.rect(surface, (12, 15, 22), rect.move(0, 2), border_radius=4)
    pygame.draw.rect(surface, (30, 37, 54), rect, border_radius=4)
    pygame.draw.rect(surface, border_color, rect, width=1, border_radius=4)
    surface.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))
    return w


class _MenuButton:
    """Tombol 9-slice dengan efek lift halus saat hover atau fokus keyboard."""

    def __init__(self, rect, label, action_id, panel_idle, panel_hot, text_color=COLOR_TITLE):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action_id = action_id
        self.panel_idle = panel_idle
        self.panel_hot = panel_hot
        self.text_color = text_color
        self.hovered = False
        self.focused = False
        self.pressed = False
        self.lift = 0.0

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.pressed = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self.pressed
            self.pressed = False
            if was_pressed and self.rect.collidepoint(event.pos):
                return self.action_id
        return None

    def update(self, dt):
        target = 1.0 if (self.hovered or self.focused) else 0.0
        self.lift += (target - self.lift) * min(1.0, 14.0 * dt)

    def draw(self, surface, font, ornament=None):
        is_hot = self.hovered or self.focused
        panel = self.panel_hot if is_hot else self.panel_idle
        dy = 1 if self.pressed else -int(round(self.lift * 2))
        draw_rect = self.rect.move(0, dy)
        panel.draw(surface, draw_rect.x, draw_rect.y, draw_rect.width, draw_rect.height)

        if self.focused:
            pygame.draw.rect(surface, ACCENT_GOLD, draw_rect.inflate(6, 6), width=2, border_radius=8)

        lbl = font.render(self.label, True, self.text_color)
        surface.blit(lbl, (draw_rect.centerx - lbl.get_width() // 2, draw_rect.centery - lbl.get_height() // 2))

        if ornament and is_hot:
            oy = draw_rect.centery - ornament.get_height() // 2
            surface.blit(ornament, (draw_rect.x + 14, oy))
            surface.blit(ornament, (draw_rect.right - 14 - ornament.get_width(), oy))


class _ModeSelector:
    """Pemilih mode dua kolom (Co-op vs Solo Swap)."""

    def __init__(self, rect, options, labels, panel_idle, panel_active, selected_idx=0):
        self.rect = pygame.Rect(rect)
        self.options = options
        self.labels = labels
        self.panel_idle = panel_idle
        self.panel_active = panel_active
        self.selected_idx = selected_idx
        self.hovered_idx = -1
        self.focused = False

    def _item_rect(self, idx):
        gap = 10
        w = (self.rect.width - gap) // 2
        return pygame.Rect(self.rect.x + idx * (w + gap), self.rect.y, w, self.rect.height)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered_idx = -1
            for i in range(2):
                if self._item_rect(i).collidepoint(event.pos):
                    self.hovered_idx = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(2):
                if self._item_rect(i).collidepoint(event.pos):
                    self.selected_idx = i
                    return True
        return False

    def toggle(self):
        self.selected_idx = 1 - self.selected_idx

    @property
    def selected_mode(self):
        return self.options[self.selected_idx]

    def draw(self, surface, font):
        if self.focused:
            pygame.draw.rect(surface, ACCENT_GOLD, self.rect.inflate(8, 8), width=2, border_radius=8)

        for i, label in enumerate(self.labels):
            r = self._item_rect(i)
            is_sel = (i == self.selected_idx)
            is_hov = (i == self.hovered_idx)
            panel = self.panel_active if is_sel else self.panel_idle
            panel.draw(surface, r.x, r.y, r.width, r.height)
            col = COLOR_MODE if is_sel else (COLOR_TITLE if is_hov else TEXT_MUTED)
            txt = font.render(label, True, col)
            surface.blit(txt, (r.centerx - txt.get_width() // 2, r.centery - txt.get_height() // 2))


class MainMenu:
    def __init__(self, font_main, font_title, font_hud, font_sub, current_mode=GameMode.COOP_LOCAL):
        self.font_hero = pygame.font.SysFont("Segoe UI, Arial", 54, bold=True)
        self.font_title = font_title
        self.font_main = font_main
        self.font_sub = font_sub
        self.font_hud = font_hud
        self.font_key = pygame.font.SysFont("Consolas, Courier", 12, bold=True)

        self.panel_main = Panel("panel_main.png", border=10)
        self.panel_gold = Panel(
            "panel_gold.png", border=10,
            fallback_fill=(44, 36, 22, 235),
            fallback_border=ACCENT_GOLD,
        )
        self.panel_cyan = Panel(
            "panel_cyan.png", border=10,
            fallback_fill=(22, 34, 48, 235),
            fallback_border=COLOR_CRYO_GLOW,
        )
        self.ornament_diamond = load_image("ornament_diamond.png")
        self.ornament_center = load_image("ornament_center.png")
        self.icon_players = load_image("icon_players.png")
        self.icon_info = load_image("icon_info.png")
        self.divider = load_image("divider.png")

        self.ignis_idle = _load_pose("ignis", "idle", 114)
        self.ignis_action = _load_pose("ignis", "heat_stance", 118)
        self.cryo_idle = _load_pose("cryo", "idle", 114)
        self.cryo_action = _load_pose("cryo", "frost_cast", 118)

        self.anim_time = 0.0
        self.ignis_hovered = False
        self.cryo_hovered = False
        self.diorama_frozen = False

        self.embers = [{"x": 70 + i * 38, "y": 190 - (i % 4) * 28, "vy": 26 + (i % 3) * 10} for i in range(7)]
        self.frosts = [{"x": 360 + i * 38, "y": 50 + (i % 4) * 30, "vy": 20 + (i % 3) * 8} for i in range(7)]

        self.btn_start = _MenuButton(
            (80, 300, 396, 50), "Mulai Level 1", "START",
            self.panel_gold, self.panel_gold, ACCENT_GOLD,
        )
        self.btn_levels = _MenuButton(
            (80, 360, 396, 44), "Pilih Level", "LEVEL_SELECT",
            self.panel_main, self.panel_cyan, COLOR_TITLE,
        )
        sel_idx = 0 if current_mode == GameMode.COOP_LOCAL else 1
        self.mode_selector = _ModeSelector(
            (80, 414, 396, 44),
            [GameMode.COOP_LOCAL, GameMode.SOLO_SWAP],
            ["2-Player Co-op", "1-Player Solo Swap"],
            self.panel_main,
            self.panel_cyan,
            selected_idx=sel_idx,
        )
        self.btn_quit = _MenuButton(
            (80, 468, 396, 44), "Keluar", "QUIT",
            self.panel_main, self.panel_main, DANGER_TEXT,
        )
        self.controls = [self.btn_start, self.btn_levels, self.mode_selector, self.btn_quit]
        self.focus_idx = 0
        self._sync_focus()

    @property
    def selected_mode(self):
        return self.mode_selector.selected_mode

    def _sync_focus(self):
        self.focus_idx %= len(self.controls)
        for i, ctrl in enumerate(self.controls):
            ctrl.focused = (i == self.focus_idx)

    def handle_events(self, events):
        """Memproses input menu. Mengembalikan 'START', 'QUIT', atau None."""
        self._sync_focus()
        diorama_ignis = pygame.Rect(582, 138, 290, 214)
        diorama_cryo = pygame.Rect(886, 138, 290, 214)

        for event in events:
            if event.type == pygame.QUIT:
                return "QUIT"

            if event.type == pygame.MOUSEMOTION:
                self.ignis_hovered = diorama_ignis.collidepoint(event.pos)
                self.cryo_hovered = diorama_cryo.collidepoint(event.pos)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if diorama_cryo.collidepoint(event.pos):
                    if not self.diorama_frozen:
                        get_audio().play("freeze")
                    self.diorama_frozen = True
                elif diorama_ignis.collidepoint(event.pos):
                    if self.diorama_frozen:
                        get_audio().play("melt")
                    self.diorama_frozen = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    get_audio().play("ui_confirm")
                    return "QUIT"
                if event.key in (pygame.K_DOWN, pygame.K_TAB):
                    self.focus_idx = (self.focus_idx + 1) % len(self.controls)
                    self._sync_focus()
                    get_audio().play("ui_click")
                elif event.key == pygame.K_UP:
                    self.focus_idx = (self.focus_idx - 1) % len(self.controls)
                    self._sync_focus()
                    get_audio().play("ui_click")
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT) and self.controls[self.focus_idx] is self.mode_selector:
                    self.mode_selector.toggle()
                    get_audio().play("ui_click")
                elif event.key == pygame.K_m:
                    self.mode_selector.toggle()
                    get_audio().play("ui_click")
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    ctrl = self.controls[self.focus_idx]
                    if isinstance(ctrl, _ModeSelector):
                        ctrl.toggle()
                        get_audio().play("ui_click")
                    else:
                        get_audio().play("ui_confirm")
                        return ctrl.action_id

            if self.mode_selector.handle_event(event):
                get_audio().play("ui_click")
            for btn in (self.btn_start, self.btn_levels, self.btn_quit):
                res = btn.handle_event(event)
                if res:
                    get_audio().play("ui_confirm")
                    return res
        return None

    def update(self, dt):
        self.anim_time += dt
        self.btn_start.update(dt)
        self.btn_levels.update(dt)
        self.btn_quit.update(dt)

        for e in self.embers:
            e["y"] -= e["vy"] * dt
            if e["y"] < 34:
                e["y"] = 196
        for f in self.frosts:
            f["y"] += f["vy"] * dt
            if f["y"] > 196:
                f["y"] = 34

    def _draw_backdrop_world(self, screen):
        screen.fill(COLOR_BG)
        glow_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (255, 100, 35, 18), (260, 260), 280)
        pygame.draw.circle(glow_surf, (50, 175, 255, 20), (980, 270), 300)
        screen.blit(glow_surf, (0, 0))

        pygame.draw.rect(screen, (36, 40, 52), (0, 648, SCREEN_WIDTH, 72))
        pygame.draw.line(screen, (68, 76, 98), (0, 648), (SCREEN_WIDTH, 648), 2)

        lake_rect = pygame.Rect(580, 648, 220, 44)
        if self.diorama_frozen:
            pygame.draw.rect(screen, (150, 215, 250), lake_rect, border_radius=2)
            pygame.draw.rect(screen, (215, 245, 255), lake_rect, width=2, border_radius=2)
        else:
            pygame.draw.rect(screen, (28, 95, 195), lake_rect)
            wave_y = lake_rect.y + 4 + int(math.sin(self.anim_time * 4.0) * 2)
            pygame.draw.line(screen, (130, 195, 255), (lake_rect.x, wave_y), (lake_rect.right, wave_y), 2)

        pygame.draw.rect(screen, (60, 30, 24), (480, 622, 36, 26), border_radius=3)
        pygame.draw.rect(screen, COLOR_IGNIS_GLOW, (480, 622, 36, 26), width=2, border_radius=3)
        pygame.draw.rect(screen, (22, 42, 62), (864, 622, 36, 26), border_radius=3)
        pygame.draw.rect(screen, COLOR_CRYO_GLOW, (864, 622, 36, 26), width=2, border_radius=3)

    def _draw_h_divider(self, screen, cx, y, width):
        if self.divider:
            line = pygame.transform.scale(
                pygame.transform.rotate(self.divider, 90),
                (width, self.divider.get_width()),
            )
            screen.blit(line, (cx - width // 2, y))
        else:
            pygame.draw.line(screen, (80, 95, 130), (cx - width // 2, y), (cx + width // 2, y), 2)

    def _draw_keycap_row(self, screen, x, y, items, border_color):
        cx = x
        for key_txt, desc_txt in items:
            kw = _draw_keycap(screen, self.font_key, cx, y, key_txt, border_color)
            cx += kw + 6
            lbl = self.font_hud.render(desc_txt, True, TEXT_MUTED)
            screen.blit(lbl, (cx, y + 4))
            cx += lbl.get_width() + 14

    def draw(self, screen):
        self._draw_backdrop_world(screen)

        # Kolom Kiri
        kicker = self.font_hud.render("THERMODYNAMIC DUO PLATFORMER  |  LEVEL 1", True, TEXT_MUTED)
        screen.blit(kicker, (80, 118))

        p1 = self.font_hero.render("PHASE", True, COLOR_IGNIS_GLOW)
        p2 = self.font_hero.render("SHIFT", True, COLOR_CRYO_GLOW)
        screen.blit(p1, (80, 144))
        screen.blit(p2, (80 + p1.get_width() + 2, 144))

        pygame.draw.rect(screen, COLOR_IGNIS_GLOW, (80, 212, 132, 3), border_radius=2)
        pygame.draw.rect(screen, ACCENT_GOLD, (218, 210, 6, 7), border_radius=1)
        pygame.draw.rect(screen, COLOR_CRYO_GLOW, (230, 212, 132, 3), border_radius=2)

        sub1 = self.font_sub.render("Padukan panas Ignis dan dingin Cryo untuk membuka", True, TEXT_MUTED)
        sub2 = self.font_sub.render("jalur dan mengisi kedua altar reaktor.", True, TEXT_MUTED)
        screen.blit(sub1, (80, 232))
        screen.blit(sub2, (80, 256))

        self.btn_start.draw(screen, self.font_main, self.ornament_diamond)
        self.btn_levels.draw(screen, self.font_main, self.ornament_diamond)
        self.mode_selector.draw(screen, self.font_main)
        self.btn_quit.draw(screen, self.font_main, self.ornament_diamond)

        info_y = 528
        if self.icon_players:
            screen.blit(self.icon_players, (80, info_y))
            ix = 80 + self.icon_players.get_width() + 10
        else:
            ix = 80
        mode_note = self.font_hud.render(
            "2 pemain lokal (keyboard terpisah)" if self.selected_mode == GameMode.COOP_LOCAL
            else "1 pemain kendalikan Ignis dan Cryo bergantian [Tab]",
            True, COLOR_MODE,
        )
        screen.blit(mode_note, (ix, info_y + 2))
        nav_note = self.font_hud.render("Atas/Bawah: pilih | Kiri/Kanan: mode | Enter: konfirmasi", True, TEXT_MUTED)
        screen.blit(nav_note, (80, 558))

        # Kolom Kanan: Diorama Karakter & Kontrol
        panel_rect = self.panel_main.draw(screen, 558, 106, 642, 502)
        if self.ornament_center:
            screen.blit(
                self.ornament_center,
                (panel_rect.centerx - self.ornament_center.get_width() // 2,
                 panel_rect.y - self.ornament_center.get_height() // 2 + 1),
            )

        d_w, d_h = 290, 214
        ignis_box = pygame.Rect(panel_rect.x + 24, panel_rect.y + 32, d_w, d_h)
        cryo_box = pygame.Rect(panel_rect.right - 24 - d_w, panel_rect.y + 32, d_w, d_h)

        pygame.draw.rect(screen, (34, 21, 22), ignis_box, border_radius=6)
        pygame.draw.rect(screen, COLOR_IGNIS_GLOW if self.ignis_hovered else (92, 50, 38), ignis_box, width=2 if self.ignis_hovered else 1, border_radius=6)
        for e in self.embers:
            pygame.draw.rect(screen, COLOR_IGNIS_GLOW, (ignis_box.x + (e["x"] % (d_w - 24)) + 12, ignis_box.y + int(e["y"]), 3, 3))

        pygame.draw.rect(screen, (18, 28, 42), cryo_box, border_radius=6)
        pygame.draw.rect(screen, COLOR_CRYO_GLOW if self.cryo_hovered else (40, 82, 114), cryo_box, width=2 if self.cryo_hovered else 1, border_radius=6)
        for f in self.frosts:
            pygame.draw.rect(screen, COLOR_CRYO_GLOW, (cryo_box.x + (f["x"] % (d_w - 24)) + 12, cryo_box.y + int(f["y"]), 3, 3))

        bob = int(math.sin(self.anim_time * 3.2) * 2)
        i_pose = self.ignis_action if self.ignis_hovered and self.ignis_action else self.ignis_idle
        c_pose = self.cryo_action if self.cryo_hovered and self.cryo_action else self.cryo_idle

        if i_pose:
            screen.blit(i_pose, (ignis_box.centerx - i_pose.get_width() // 2, ignis_box.y + 24 + bob))
        if c_pose:
            screen.blit(c_pose, (cryo_box.centerx - c_pose.get_width() // 2, cryo_box.y + 24 - bob))

        i_lbl = self.font_title.render("IGNIS", True, COLOR_IGNIS_GLOW)
        i_sub = self.font_hud.render("Klik: cairkan danau bawah", True, TEXT_MUTED)
        screen.blit(i_lbl, (ignis_box.centerx - i_lbl.get_width() // 2, ignis_box.bottom - 56))
        screen.blit(i_sub, (ignis_box.centerx - i_sub.get_width() // 2, ignis_box.bottom - 28))

        c_lbl = self.font_title.render("CRYO", True, COLOR_CRYO_GLOW)
        c_sub = self.font_hud.render("Klik: bekukan danau bawah", True, TEXT_MUTED)
        screen.blit(c_lbl, (cryo_box.centerx - c_lbl.get_width() // 2, cryo_box.bottom - 56))
        screen.blit(c_sub, (cryo_box.centerx - c_sub.get_width() // 2, cryo_box.bottom - 28))

        self._draw_h_divider(screen, panel_rect.centerx, panel_rect.y + 266, panel_rect.width - 56)

        ctrl_x = panel_rect.x + 28
        if self.icon_info:
            screen.blit(self.icon_info, (ctrl_x, panel_rect.y + 288))
            screen.blit(self.font_main.render("Kontrol Pemain", True, COLOR_TITLE), (ctrl_x + self.icon_info.get_width() + 10, panel_rect.y + 286))
        else:
            screen.blit(self.font_main.render("Kontrol Pemain", True, COLOR_TITLE), (ctrl_x, panel_rect.y + 286))

        screen.blit(self.font_hud.render("IGNIS", True, COLOR_IGNIS_GLOW), (ctrl_x, panel_rect.y + 328))
        self._draw_keycap_row(screen, ctrl_x + 64, panel_rect.y + 324, [("A/D", "Jalan"), ("W/Spasi", "Lompat"), ("L-Shift", "Dash"), ("S", "Heat")], COLOR_IGNIS_GLOW)

        screen.blit(self.font_hud.render("CRYO", True, COLOR_CRYO_GLOW), (ctrl_x, panel_rect.y + 370))
        self._draw_keycap_row(screen, ctrl_x + 64, panel_rect.y + 366, [("Panah", "Jalan/Lompat"), ("R-Ctrl", "Dash"), ("Bawah", "Frost")], COLOR_CRYO_GLOW)

        screen.blit(self.font_hud.render("UMUM", True, TEXT_MUTED), (ctrl_x, panel_rect.y + 414))
        self._draw_keycap_row(screen, ctrl_x + 64, panel_rect.y + 410, [("M", "Mode"), ("Tab", "Swap Solo"), ("R", "Reset"), ("Esc", "Keluar")], (110, 125, 175))
