"""
Heads-Up Display (HUD) bergaya panel ber-frame (aset dari assets/ui/):
- Header: tiga panel terpisah (Judul, Mode, Statistik waktu/kematian/FPS)
- Footer: satu panel lebar (Petunjuk kontrol dinamis Co-op / Solo)
- Dynamic In-Game Puzzle Hint (panduan langkah puzzle saat ini) dalam panel kecil

Jika file aset tidak ditemukan, Panel otomatis memakai gaya gambar biasa dan
ikon/ornamen dilewati, jadi game tetap jalan.
"""
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_IGNIS_GLOW, COLOR_CRYO_GLOW,
    MARGIN, HEADER_Y, HEADER_H, FOOTER_H, FOOTER_GAP, PAD_X,
    COLOR_TITLE, COLOR_MODE, COLOR_STATS, INITIAL_LIVES
)
from core.state import GameMode
from ui.ui_assets import Panel, load_image
from entities.player import CharacterType

class HUD:
    def __init__(self, font_main, font_title, font_hud):
        self.font_main = font_main
        self.font_title = font_title
        self.font_hud = font_hud

        # --- aset (dimuat sekali) ---
        self.panel = Panel("panel_main.png", border=10)
        self.ornament = load_image("ornament_diamond.png")
        self.ornament_center = load_image("ornament_center.png")
        self.icon_players = load_image("icon_players.png")
        self.icon_info = load_image("icon_info.png")
        self.divider = load_image("divider.png")

        # strip tipis yang menyambung ketiga panel header
        self.header_strip = pygame.Surface((SCREEN_WIDTH, 6), pygame.SRCALPHA)
        self.header_strip.fill((20, 26, 46, 230))

        # --- teks statis (dirender sekali) ---
        self.title_lbl = self.font_title.render(
            "PHASESHIFT - LEVEL 1", True, COLOR_TITLE)
        self.ignis_tag = self.font_main.render("IGNIS:", True, COLOR_IGNIS_GLOW)
        self.ignis_keys = self.font_hud.render(
            "A/D=Jalan | W/Spasi=Lompat | L-Shift=Dash | S=Heat Stance (Bakar)",
            True, COLOR_IGNIS_GLOW)
        self.cryo_tag = self.font_main.render("CRYO:", True, COLOR_CRYO_GLOW)
        self.cryo_keys = self.font_hud.render(
            "Panah=Jalan/Lompat | R-Ctrl=Dash | Bawah=Frost Cast (Bekukan)",
            True, COLOR_CRYO_GLOW)

        # lebar panel judul & statistik tetap, supaya tidak berubah tiap detik
        orn_w = self.ornament.get_width() if self.ornament else 0
        orn_gap = 10 if self.ornament else 0
        self._title_inner_pad = PAD_X + orn_w + orn_gap
        self.title_panel_w = self.title_lbl.get_width() + self._title_inner_pad * 2

        stats_sample = self.font_hud.render(
            "Waktu: 9999s  |  Kematian: 999  |  FPS: 999", True, COLOR_STATS)
        self.stats_panel_w = stats_sample.get_width() + PAD_X * 2

    # ------------------------------------------------------------------
    def draw(self, screen, current_mode, active_solo_char, elapsed_time, death_count, fps, level,
             ignis_lives=INITIAL_LIVES, cryo_lives=INITIAL_LIVES):
        self._draw_header(screen, current_mode, elapsed_time, death_count, fps, level)
        self._draw_lives(screen, ignis_lives, cryo_lives)
        self._draw_footer(screen, current_mode, active_solo_char)
        self._draw_puzzle_hint(screen, level)

    # ------------------------------------------------------------------
    @staticmethod
    def _center_y(panel_rect, surf):
        return panel_rect.y + (panel_rect.height - surf.get_height()) // 2

    def _draw_header(self, screen, current_mode, elapsed_time, death_count, fps, level):
        y, h = HEADER_Y, HEADER_H
        title_lbl = self.font_title.render(
            f"PHASESHIFT - {level.display_name.upper()}", True, COLOR_TITLE
        )

        # strip penyambung di belakang panel
        screen.blit(self.header_strip, (0, y + h // 2 - 3))

        # 1) Panel judul (ornamen berlian di kiri & kanan)
        title_rect = self.panel.draw(screen, MARGIN, y, self.title_panel_w, h)
        screen.blit(title_lbl, (title_rect.x + self._title_inner_pad,
                                self._center_y(title_rect, title_lbl)))
        if self.ornament:
            oy = title_rect.y + (h - self.ornament.get_height()) // 2
            screen.blit(self.ornament, (title_rect.x + PAD_X, oy))
            screen.blit(self.ornament,
                        (title_rect.right - PAD_X - self.ornament.get_width(), oy))

        # posisi panel statistik dihitung dulu agar panel mode bisa menghindarinya
        stats_x = SCREEN_WIDTH - MARGIN - self.stats_panel_w

        # 2) Panel mode (ikon dua pemain + teks): idealnya di tengah layar, tetapi
        #    digeser agar tidak menimpa panel judul (kiri) maupun statistik (kanan)
        mode_lbl = self.font_main.render(f"Mode: {current_mode} [M]", True, COLOR_MODE)
        icon_w = self.icon_players.get_width() + 10 if self.icon_players else 0
        mode_w = mode_lbl.get_width() + icon_w + PAD_X * 2
        gap = 10
        mode_x = SCREEN_WIDTH // 2 - mode_w // 2
        mode_x = min(mode_x, stats_x - gap - mode_w)   # jangan menimpa statistik
        mode_x = max(mode_x, title_rect.right + gap)   # jangan menimpa judul
        mode_rect = self.panel.draw(screen, mode_x, y, mode_w, h)
        if self.icon_players:
            screen.blit(self.icon_players,
                        (mode_rect.x + PAD_X,
                         mode_rect.y + (h - self.icon_players.get_height()) // 2))
        screen.blit(mode_lbl, (mode_rect.x + PAD_X + icon_w,
                               self._center_y(mode_rect, mode_lbl)))

        # 3) Panel statistik di kanan (lebar tetap, teks di tengah)
        stats_lbl = self.font_hud.render(
            f"Waktu: {int(elapsed_time)}s  |  Kematian: {death_count}  |  FPS: {int(fps)}",
            True, COLOR_STATS)
        stats_rect = self.panel.draw(screen, stats_x, y, self.stats_panel_w, h)
        screen.blit(stats_lbl, (stats_rect.centerx - stats_lbl.get_width() // 2,
                                self._center_y(stats_rect, stats_lbl)))

    def _draw_lives(self, screen, ignis_lives, cryo_lives):
        """Menampilkan indikator nyawa Ignis (kiri atas) dan Cryo (kanan atas) di bawah header."""
        y = HEADER_Y + HEADER_H + 8
        h = 30
        pip_size = 12
        pip_gap = 6
        pips_w = INITIAL_LIVES * pip_size + (INITIAL_LIVES - 1) * pip_gap

        # Ignis lives (kiri)
        ignis_lbl = self.font_hud.render("IGNIS", True, COLOR_IGNIS_GLOW)
        ignis_w = PAD_X * 2 + ignis_lbl.get_width() + 10 + pips_w
        ignis_rect = self.panel.draw(screen, MARGIN, y, ignis_w, h)
        screen.blit(ignis_lbl, (ignis_rect.x + PAD_X, self._center_y(ignis_rect, ignis_lbl)))
        self._draw_life_pips(
            screen,
            ignis_rect.x + PAD_X + ignis_lbl.get_width() + 10,
            ignis_rect.centery,
            ignis_lives,
            COLOR_IGNIS_GLOW,
            pip_size,
            pip_gap,
        )

        # Cryo lives (kanan)
        cryo_lbl = self.font_hud.render("CRYO", True, COLOR_CRYO_GLOW)
        cryo_w = PAD_X * 2 + cryo_lbl.get_width() + 10 + pips_w
        cryo_rect = self.panel.draw(screen, SCREEN_WIDTH - MARGIN - cryo_w, y, cryo_w, h)
        screen.blit(cryo_lbl, (cryo_rect.x + PAD_X, self._center_y(cryo_rect, cryo_lbl)))
        self._draw_life_pips(
            screen,
            cryo_rect.x + PAD_X + cryo_lbl.get_width() + 10,
            cryo_rect.centery,
            cryo_lives,
            COLOR_CRYO_GLOW,
            pip_size,
            pip_gap,
        )

    @staticmethod
    def _draw_life_pips(screen, start_x, center_y, current_lives, color, size, gap):
        """Menggambar ikon kristal/permata nyawa (terisi = aktif, redup = hilang)."""
        half = size // 2
        for i in range(INITIAL_LIVES):
            cx = start_x + i * (size + gap) + half
            pts = [
                (cx, center_y - half),
                (cx + half, center_y),
                (cx, center_y + half),
                (cx - half, center_y),
            ]
            if i < current_lives:
                pygame.draw.polygon(screen, color, pts)
                pygame.draw.polygon(screen, (255, 255, 255), pts, width=1)
            else:
                pygame.draw.polygon(screen, (40, 45, 60), pts)
                pygame.draw.polygon(screen, (75, 82, 105), pts, width=1)

    # ------------------------------------------------------------------
    def _footer_rect_args(self):
        x = MARGIN
        w = SCREEN_WIDTH - MARGIN * 2
        y = SCREEN_HEIGHT - FOOTER_H - FOOTER_GAP
        return x, y, w, FOOTER_H

    def _draw_footer(self, screen, current_mode, active_solo_char):
        rect = self.panel.draw(screen, *self._footer_rect_args())

        # ikon info di kiri
        text_x = rect.x + PAD_X
        if self.icon_info:
            screen.blit(self.icon_info,
                        (text_x, rect.y + (rect.height - self.icon_info.get_height()) // 2))
            text_x += self.icon_info.get_width() + 12

        split_x = rect.centerx   # titik tengah untuk ornamen & pemisah

        if current_mode == GameMode.COOP_LOCAL:
            ignis_w = self.ignis_tag.get_width() + 8 + self.ignis_keys.get_width()
            cryo_w = self.cryo_tag.get_width() + 8 + self.cryo_keys.get_width()
            cryo_x = rect.right - PAD_X - cryo_w   # blok CRYO rata kanan

            self._blit_tagged(screen, self.ignis_tag, self.ignis_keys, text_x, rect)
            self._blit_tagged(screen, self.cryo_tag, self.cryo_keys, cryo_x, rect)

            # kalau teks kiri melewati tengah layar, pindahkan pemisah ke tengah
            # celah antara kedua blok supaya tidak memotong teks
            left_end = text_x + ignis_w
            if not (left_end + 14 <= split_x <= cryo_x - 14):
                split_x = (left_end + cryo_x) // 2
            self._draw_divider(screen, split_x, rect)
        else:
            is_ignis = active_solo_char == CharacterType.IGNIS
            active_name = "IGNIS" if is_ignis else "CRYO"
            color = COLOR_IGNIS_GLOW if is_ignis else COLOR_CRYO_GLOW
            solo_info = self.font_hud.render(
                f"SOLO: Mengontrol {active_name} | Tekan [TAB] Ganti Karakter | [R] Reset",
                True, color)
            screen.blit(solo_info, (text_x, self._center_y(rect, solo_info)))

        # ornamen berlian di tepi atas panel, sejajar dengan pemisah
        if self.ornament_center:
            screen.blit(self.ornament_center,
                        (split_x - self.ornament_center.get_width() // 2,
                         rect.y - self.ornament_center.get_height() // 2 + 1))
            
    def _blit_tagged(self, screen, tag, keys, x, rect):
        """Gambar label tebal (IGNIS:/CRYO:) diikuti teks kontrol.
        Label diratakan tengah secara vertikal, sedangkan teks kontrol disejajarkan
        pada baseline yang sama dengan label (font berbeda ukuran tidak akan naik/turun)."""
        tag_y = self._center_y(rect, tag)
        baseline = tag_y + self.font_main.get_ascent()
        keys_y = baseline - self.font_hud.get_ascent()
        screen.blit(tag, (x, tag_y))
        screen.blit(keys, (x + tag.get_width() + 8, keys_y))

    def _draw_divider(self, screen, cx, rect):
        height = rect.height - 16
        top = rect.y + 8
        if self.divider:
            line = pygame.transform.scale(self.divider, (self.divider.get_width(), height))
            screen.blit(line, (cx - line.get_width() // 2, top))
        else:
            pygame.draw.line(screen, (110, 125, 175), (cx, top), (cx, top + height), 2)

    # ------------------------------------------------------------------
    def _draw_puzzle_hint(self, screen, level):
        all_frozen = all(w.is_frozen for w in level.water_tiles)
        any_barrier = any(not b.is_destroyed for b in level.barriers)

        if not all_frozen:
            hint_txt = self.font_hud.render(
                "LANGKAH 1: Cryo tekan [Bawah] (Frost Cast) Bekukan Air! (Ignis [S] bisa mencairkannya lagi!)",
                True,
                (130, 220, 255)
            )
        elif any_barrier:
            hint_txt = self.font_hud.render(
                "LANGKAH 2: Ignis masuk ke lorong & tahan [S] (Heat Stance) untuk Melelehkan Tembok Sulur!",
                True,
                (255, 170, 90)
            )
        elif not level.puzzle_solved:
            hint_txt = self.font_hud.render(
                "LANGKAH 3: Di Altar: Ignis tahan [S] di Altar Merah & Cryo tahan [Bawah] di Altar Biru!",
                True,
                (255, 230, 140)
            )
        else:
            hint_txt = self.font_hud.render(
                "LANGKAH 4: Portal Aktif! Naiki anak tangga di sebelah kanan dan masuk ke Portal bersama!",
                True,
                (120, 255, 150)
            )

        # panel hint tepat di atas footer
        _, footer_y, _, _ = self._footer_rect_args()
        panel_w = hint_txt.get_width() + PAD_X * 2
        panel_h = hint_txt.get_height() + 14
        px = SCREEN_WIDTH // 2 - panel_w // 2
        py = footer_y - 10 - panel_h
        rect = self.panel.draw(screen, px, py, panel_w, panel_h)
        screen.blit(hint_txt, (rect.centerx - hint_txt.get_width() // 2,
                               self._center_y(rect, hint_txt)))
