"""Manajer audio & SFX terpusat untuk PhaseShift."""
import os
import time
import pygame


_DEFAULT_VOLUMES = {
    "step": 0.35,
    "step_ice": 0.40,
    "land": 0.55,
    "jump": 0.60,
    "dash_ignis": 0.70,
    "dash_cryo": 0.70,
    "heat_stance": 0.50,
    "frost_cast": 0.50,
    "freeze": 0.65,
    "melt": 0.65,
    "barrier_crack": 0.55,
    "barrier_break": 0.80,
    "charge_ignis": 0.45,
    "charge_cryo": 0.45,
    "altar_full": 0.85,
    "portal_on": 0.85,
    "portal_loop": 0.30,
    "shockwave": 0.90,
    "death_water": 0.80,
    "death_lava": 0.80,
    "death_spike": 0.75,
    "death_burst": 0.70,
    "respawn": 0.60,
    "ui_click": 0.55,
    "ui_confirm": 0.70,
    "toast": 0.55,
    "swap": 0.65,
    "reset": 0.65,
    "victory": 0.85,
}


class AudioManager:
    """Memuat dan memutar SFX dari assets/sfx/ dengan cooldown dan kontrol loop."""

    def __init__(self, sfx_dir=None):
        self.enabled = False
        self.sounds = {}
        self._last_played = {}
        self._loop_channels = {}

        if sfx_dir is None:
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            sfx_dir = os.path.join(root, "assets", "sfx")
        self.sfx_dir = sfx_dir

        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(24)
            self.enabled = True
        except pygame.error:
            self.enabled = False
            return

        self._load_all()

    def _load_all(self):
        if not os.path.isdir(self.sfx_dir):
            return
        for fname in os.listdir(self.sfx_dir):
            if not fname.lower().endswith(".wav"):
                continue
            name = os.path.splitext(fname)[0]
            path = os.path.join(self.sfx_dir, fname)
            try:
                sound = pygame.mixer.Sound(path)
                sound.set_volume(_DEFAULT_VOLUMES.get(name, 0.7))
                self.sounds[name] = sound
            except pygame.error:
                pass

    def play(self, name, volume=1.0, cooldown=0.0):
        """Memutar SFX satu kali jika tersedia dan tidak dalam masa cooldown."""
        if not self.enabled:
            return None
        sound = self.sounds.get(name)
        if sound is None:
            return None

        now = time.monotonic()
        if cooldown > 0.0 and (now - self._last_played.get(name, 0.0)) < cooldown:
            return None
        self._last_played[name] = now

        channel = sound.play()
        if channel is not None and volume != 1.0:
            base_vol = _DEFAULT_VOLUMES.get(name, 0.7)
            channel.set_volume(max(0.0, min(1.0, base_vol * volume)))
        return channel

    def set_loop(self, key, active, sound_name=None, fadeout_ms=80):
        """Menyalakan atau mematikan SFX loop berdasarkan state boolean."""
        if not self.enabled:
            return
        channel = self._loop_channels.get(key)
        is_playing = bool(channel is not None and channel.get_busy())

        if active:
            if not is_playing:
                name = sound_name or key
                sound = self.sounds.get(name)
                if sound is not None:
                    new_ch = sound.play(loops=-1)
                    if new_ch is not None:
                        self._loop_channels[key] = new_ch
        else:
            if is_playing:
                channel.fadeout(fadeout_ms)
                self._loop_channels.pop(key, None)

    def stop_all_loops(self, fadeout_ms=80):
        """Menghentikan semua SFX loop aktif (misal saat reset atau ganti level)."""
        for key, channel in list(self._loop_channels.items()):
            if channel is not None and channel.get_busy():
                channel.fadeout(fadeout_ms)
        self._loop_channels.clear()


_AUDIO = None


def get_audio():
    """Mengembalikan singleton AudioManager."""
    global _AUDIO
    if _AUDIO is None:
        _AUDIO = AudioManager()
    return _AUDIO
