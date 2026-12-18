"""
Modal / Kartu Layar Game Over (Ketika nyawa salah satu karakter habis).
Menggunakan gaya visual panel 9-slice yang konsisten dengan VictoryModal.
"""
import pygame
from ui.ui_assets import Panel, load_image
from settings import CARD_W, CARD_H


class GameOverModal:
    def __init__(self, font_banner, font_sub, font_main, font_hud):
        self.font_banner = font_banner
        self.font_sub = font_sub
        self.font_main = font_main
        self.font_hud = font_hud

        self.panel = Panel(
            "panel_main.png", border=10,
            fallback_fill=(28, 18, 24, 245),
            fallback_border=(240, 90, 90),
            fallback_width=3,
            fallback_radius=12,
        )
        self.ornament_center = load_image("ornament_center.png")
        self.divider = load_image("divider.png")

        self._overlay = None
        self._overlay_size = None

    def _get_overlay(self, w, h):
        if self._overlay is None or self._overlay_size != (w, h):
            self._overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            self._overlay.fill((12, 8, 12, 225))
            self._overlay_size = (w, h)
        return self._overlay

    def draw(self, screen, screen_width, screen_height,
             elapsed_time, death_count, level_name, reason_text):
        screen.blit(self._get_overlay(screen_width, screen_height), (0, 0))

        card_w, card_h = CARD_W, CARD_H
        cx = screen_width // 2 - card_w // 2
        cy = screen_height // 2 - card_h // 2
        self.panel.draw(screen, cx, cy, card_w, card_h)

        if self.ornament_center:
            screen.blit(
                self.ornament_center,
                (screen_width // 2 - self.ornament_center.get_width() // 2,
                 cy - self.ornament_center.get_height() // 2 + 1),
            )

        title = self.font_banner.render("GAME OVER!", True, (255, 95, 95))
        sub = self.font_sub.render(
            reason_text or "Salah satu karakter kehabisan nyawa!",
            True, (240, 210, 215),
        )
        stat_1 = self.font_main.render(
            f"Level: {level_name}  |  Waktu: {int(elapsed_time)} Detik",
            True, (200, 215, 235),
        )
        stat_2 = self.font_main.render(
            f"Total Kematian: {death_count} Kali",
            True, (255, 140, 140),
        )
        hint = self.font_hud.render(
            f"Tekan [R] Ulangi {level_name} | [ESC] Keluar",
            True, (255, 230, 150),
        )

        screen.blit(title, (screen_width // 2 - title.get_width() // 2, cy + 32))
        screen.blit(sub, (screen_width // 2 - sub.get_width() // 2, cy + 86))
        self._draw_h_divider(screen, screen_width // 2, cy + 122, card_w - 80)
        screen.blit(stat_1, (screen_width // 2 - stat_1.get_width() // 2, cy + 142))
        screen.blit(stat_2, (screen_width // 2 - stat_2.get_width() // 2, cy + 178))
        screen.blit(hint, (screen_width // 2 - hint.get_width() // 2, cy + 235))

    def _draw_h_divider(self, screen, cx, y, width):
        if self.divider:
            line = pygame.transform.scale(
                pygame.transform.rotate(self.divider, 90),
                (width, self.divider.get_width()),
            )
            screen.blit(line, (cx - width // 2, y))
        else:
            pygame.draw.line(screen, (140, 70, 80), (cx - width // 2, y), (cx + width // 2, y), 2)
