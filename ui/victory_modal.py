"""
Modal / Kartu Layar Kemenangan (Level Completed Overlay).
Kartu memakai bingkai 9-slice (assets/ui/panel_cyan.png), ornamen berlian di tepi
atas, dan garis pemisah. Tanpa aset, tampil dengan gaya gambar biasa.
"""
import pygame
from ui.ui_assets import Panel, load_image
from settings import CARD_W, CARD_H


class VictoryModal:

    def __init__(self, font_banner, font_sub, font_main, font_hud):
        self.font_banner = font_banner
        self.font_sub = font_sub
        self.font_main = font_main
        self.font_hud = font_hud

        self.panel = Panel(
            "panel_cyan.png", border=10,
            fallback_fill=(22, 26, 38, 245),
            fallback_border=(100, 220, 255),
            fallback_width=3,
            fallback_radius=12,
        )
        self.ornament_center = load_image("ornament_center.png")
        self.divider = load_image("divider.png")

        self._overlay = None
        self._overlay_size = None

    def _get_overlay(self, w, h):
        # overlay dibuat sekali per ukuran layar, bukan setiap frame
        if self._overlay is None or self._overlay_size != (w, h):
            self._overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            self._overlay.fill((10, 12, 18, 220))
            self._overlay_size = (w, h)
        return self._overlay

    def draw(self, screen, screen_width, screen_height, 
             elapsed_time, death_count, level_name, has_next_level):
        
        screen.blit(self._get_overlay(screen_width, screen_height), (0, 0))

        card_w, card_h = CARD_W, CARD_H
        cx = screen_width // 2 - card_w // 2
        cy = screen_height // 2 - card_h // 2
        self.panel.draw(screen, cx, cy, card_w, card_h)

        if self.ornament_center:
            screen.blit(self.ornament_center,
                        (screen_width // 2 - self.ornament_center.get_width() // 2,
                         cy - self.ornament_center.get_height() // 2 + 1))

        win_title = self.font_banner.render(
            f"{level_name.upper()} BERHASIL DITAMATKAN!", True, (255, 215, 80)
        )
        if death_count > 0:
            win_sub = self.font_sub.render("Tetap Semangat! Jangan Menyerah!", True, (220, 230, 245))
        else:
            win_sub = self.font_sub.render("Kerja Sama Elemen Berjalan Sempurna!", True, (220, 230, 245))
            
        stat_1 = self.font_main.render(f"Waktu Penyelesaian: {int(elapsed_time)} Detik", True, (150, 220, 255))
        death_color = (255, 120, 120) if death_count > 0 else (120, 255, 140)
        stat_2 = self.font_main.render(f"Jumlah Kematian: {death_count} Kali", True, death_color)
        
        if has_next_level:
            hint_text = (f"Tekan [N] Level Berikutnya | [R] Ulangi {level_name} | [ESC] Keluar")
        else:
            hint_text = (f"Tekan [R] Ulangi {level_name} | [ESC] Keluar")
            
        restart_hint = self.font_hud.render(
            hint_text,
            True,
            (255, 240, 160),
        )

        screen.blit(win_title, (screen_width // 2 - win_title.get_width() // 2, cy + 30))
        screen.blit(win_sub, (screen_width // 2 - win_sub.get_width() // 2, cy + 85))
        self._draw_h_divider(screen, screen_width // 2, cy + 120, card_w - 80)
        screen.blit(stat_1, (screen_width // 2 - stat_1.get_width() // 2, cy + 135))
        screen.blit(stat_2, (screen_width // 2 - stat_2.get_width() // 2, cy + 170))
        screen.blit(restart_hint, (screen_width // 2 - restart_hint.get_width() // 2, cy + 235))

    def _draw_h_divider(self, screen, cx, y, width):
        if self.divider:
            # divider.png vertikal 3x16 -> diputar jadi horizontal lalu di-stretch
            line = pygame.transform.scale(
                pygame.transform.rotate(self.divider, 90), (width, self.divider.get_width()))
            screen.blit(line, (cx - width // 2, y))
        else:
            pygame.draw.line(screen, (60, 100, 120), (cx - width // 2, y), (cx + width // 2, y), 2)
