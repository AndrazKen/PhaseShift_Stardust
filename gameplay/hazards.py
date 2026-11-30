"""
Sistem Bahaya Lingkungan (Hazards):
- Air cair memadamkan Ignis seketika (harus dibekukan dulu oleh Cryo).
- Duri tajam mengeliminasi karakter apapun yang menyentuhnya.
"""
from engine.audio import get_audio
from settings import COLOR_IGNIS_GLOW, COLOR_CRYO_GLOW

class HazardSystem:
    @staticmethod
    def check_hazards(level, ignis, cryo, on_death_callback):
        """
        Memeriksa kontak pemain dengan bahaya lingkungan.
        on_death_callback(character, color, reason_text)
        """
        # 1. Cek apakah Ignis tercebur ke air cair (belum membeku)
        for water in level.water_tiles:
            if not water.is_frozen:
                if ignis.physics.rect.colliderect(water.rect):
                    get_audio().play("death_water")
                    on_death_callback(
                        ignis,
                        COLOR_IGNIS_GLOW,
                        "IGNIS PADAM! AIR HARUS DIBEKUKAN CRYO DULU!"
                    )
                    break

        # Lava mematikan bagi kedua karakter; lava hanya aktif jika ada di map.
        for lava in level.lava_tiles:
            # if ignis.physics.rect.colliderect(lava.rect):
            #     on_death_callback(
            #         ignis,
            #         COLOR_IGNIS_GLOW,
            #         "IGNIS TERJATUH KE LAVA!",
            #     )
            if cryo.physics.rect.colliderect(lava.rect):
                get_audio().play("death_lava")
                on_death_callback(
                    cryo,
                    COLOR_CRYO_GLOW,
                    "CRYO TERJATUH KE LAVA!",
                )
                break

        # Cek tabrakan duri tajam.
        for spike in level.spike_tiles:
            if ignis.physics.rect.colliderect(spike):
                get_audio().play("death_spike")
                on_death_callback(
                    ignis,
                    COLOR_IGNIS_GLOW,
                    "IGNIS TERKENA DURI!"
                )
                break
            if cryo.physics.rect.colliderect(spike):
                get_audio().play("death_spike")
                on_death_callback(
                    cryo,
                    COLOR_CRYO_GLOW,
                    "CRYO TERKENA DURI!"
                )
                break
