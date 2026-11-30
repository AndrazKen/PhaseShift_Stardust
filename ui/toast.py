"""
Pengelola Notifikasi Toast: Menampilkan banner pesan popup waktu singkat
dengan bingkai 9-slice (assets/ui/panel_gold.png).
"""
from engine.audio import get_audio
from ui.ui_assets import Panel

class ToastManager:
    def __init__(self, font):
        self.font = font
        self.message = ""
        self.timer = 0.0
        self.panel = Panel(
            "panel_gold.png", border=10,
            fallback_fill=(30, 35, 50, 235),
            fallback_border=(255, 210, 100),
        )

    def show(self, message, duration=3.0):
        self.message = message
        self.timer = duration
        get_audio().play("toast", cooldown=0.2)

    def update(self, dt):
        if self.timer > 0.0:
            self.timer = max(0.0, self.timer - dt)

    def draw(self, screen, screen_width):
        if self.timer <= 0.0 or not self.message:
            return

        toast_surf = self.font.render(self.message, True, (255, 255, 255))
        tw, th = toast_surf.get_width() + 36, toast_surf.get_height() + 20
        tx = screen_width // 2 - tw // 2
        ty = 60

        rect = self.panel.draw(screen, tx, ty, tw, th)
        screen.blit(toast_surf, (rect.centerx - toast_surf.get_width() // 2,
                                 rect.centery - toast_surf.get_height() // 2))
