"""
Game Engine Utama PhaseShift:
Mengatur siklus hidup aplikasi, inisialisasi subsistem, update game loop, dan rendering.
"""
import os
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE,
    COLOR_BG, TILE_SIZE, MUSIC_VOLUME
)
from engine.audio import get_audio
from engine.camera import DynamicCamera
from engine.particles import ParticleManager
from engine.vfx import VFXManager, VFXSheet
from entities.player import Player, CharacterType
from levels.level_render import Level
from levels.level_load import LEVEL_1_MAP_PATH, LEVEL_2_MAP_PATH, LEVEL_3_MAP_PATH, LEVEL_4_MAP_PATH, LEVEL_5_MAP_PATH
from core.state import GameMode, GameStats, ScreenState
from core.input_handler import InputHandler
from gameplay.hazards import HazardSystem
from gameplay.mechanics import SynergySystem
from ui.hud import HUD
from ui.main_menu import MainMenu
from ui.level_select import LevelSelectMenu
from ui.toast import ToastManager
from ui.victory_modal import VictoryModal
from ui.game_over_modal import GameOverModal

class Game:
    def __init__(self):
        pygame.init()
        pygame.font.init()

        self.screen = pygame.display.set_mode(
            (SCREEN_WIDTH, SCREEN_HEIGHT),
            pygame.RESIZABLE | pygame.SCALED    
        )

        # Game Icon
        icon = pygame.image.load(os.path.join("assets", "sprites", "ignis", "walk.png"))
        pygame.display.set_icon(icon)

        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = False

        # Inisialisasi Font
        self.font_main = pygame.font.SysFont("Segoe UI, Arial", 18, bold=True)
        self.font_title = pygame.font.SysFont("Segoe UI, Arial", 22, bold=True)
        self.font_hud = pygame.font.SysFont("Consolas, Courier", 14)
        self.font_banner = pygame.font.SysFont("Segoe UI, Arial", 32, bold=True)
        self.font_sub = pygame.font.SysFont("Segoe UI, Arial", 18)

        # Inisialisasi Level, Entitas dan Music
        self.level_paths = [LEVEL_1_MAP_PATH, LEVEL_2_MAP_PATH, LEVEL_3_MAP_PATH, LEVEL_4_MAP_PATH, LEVEL_5_MAP_PATH]

        music_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets",
            "musics",
        )
        self.level_music = {
            LEVEL_1_MAP_PATH: os.path.join(music_dir, "580898__bloodpixelhero__in-game.wav"),
            LEVEL_2_MAP_PATH: os.path.join(music_dir, "580898__bloodpixelhero__in-game.wav"),
            LEVEL_3_MAP_PATH: os.path.join(music_dir, "250754__cebuana__one.mp3"),
            LEVEL_4_MAP_PATH: os.path.join(music_dir, "476893__bloodpixelhero__chiptune-music.wav"),
            LEVEL_5_MAP_PATH: os.path.join(music_dir, "434856__emceeciscokid__retro-last-level-video-game-loop.wav")
        }
        
        self.current_level_index = 0
        self.level_map_path = self.level_paths[self.current_level_index]

        self.level = Level(self.level_map_path)
        self.ignis = Player(self.level.spawn_ignis[0], self.level.spawn_ignis[1], CharacterType.IGNIS)
        self.cryo = Player(self.level.spawn_cryo[0], self.level.spawn_cryo[1], CharacterType.CRYO)
        self.camera = DynamicCamera(
            self.level.tilemap.world_width,
            self.level.tilemap.world_height,
        )

        # Subsistem & Manajer
        self.particle_manager = ParticleManager()
        self.vfx_manager = VFXManager()
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.vfx_manager.register(
            "thermal_shockwave",
            VFXSheet(
                os.path.join(root_dir, "assets", "sprites", "thermal-shockwave-sheet.png"),
                frame_size=(288, 288),
                total_frames=49,
                cols=7,
                fps=30,
                pivot=(144, 144),
            ),
        )
        self.input_handler = InputHandler()
        self.stats = GameStats()
        self.hud = HUD(self.font_main, self.font_title, self.font_hud)
        self.toast = ToastManager(self.font_main)
        self.victory_modal = VictoryModal(self.font_banner, self.font_sub, self.font_main, self.font_hud)
        self.game_over_modal = GameOverModal(self.font_banner, self.font_sub, self.font_main, self.font_hud)

        # Status Gameplay
        self.screen_state = ScreenState.MENU
        self.current_mode = GameMode.COOP_LOCAL
        self.active_solo_char = CharacterType.IGNIS
        self.shockwave_flash = 0.0
        self.game_over = False
        self.game_over_reason = ""
        self.main_menu = MainMenu(
            self.font_main,
            self.font_title,
            self.font_hud,
            self.font_sub,
            self.current_mode,
        )
        self.level_select_menu = LevelSelectMenu(
            self.level_paths,
            self.font_main,
            self.font_title,
            self.font_hud,
            self.font_sub,
        )

    def play_level_music(self, map_path):
        track_path = self.level_music.get(map_path)
        if not track_path or pygame.mixer.get_init() is None:
            return
        try:
            pygame.mixer.music.load(track_path)
            pygame.mixer.music.set_volume(MUSIC_VOLUME)  # Volume music
            pygame.mixer.music.play(-1)  # Looping Music sampai track lain ke-load
        except pygame.error:
            pass

    def _reset_character(self, character, spawn_pos):
        """Mengembalikan posisi dan status aksi karakter ke kondisi awal."""
        character.physics.rect.x, character.physics.rect.y = spawn_pos
        character.physics.vx, character.physics.vy = 0.0, 0.0
        # Bersihkan status fisika lama agar tidak terbawa setelah respawn.
        character.physics.on_ground = False
        character.physics.on_ice = False
        character.physics.hit_ceiling = False
        character.physics.hit_wall = False
        character.physics.coyote_timer = 0.0
        character.physics.jump_buffer_timer = 0.0
        character.dash_timer = 0.0
        character.dash_cooldown_timer = 0.0
        character.is_acting = False
        character.action_timer = 0.0
        character.dash_ghosts.clear()
        character.dash_trails.clear()

    def trigger_death(self, character, particles_color, reason_text):
        """Menangani eliminasi karakter, pengurangan nyawa, dan respawn atau Game Over."""
        self.stats.record_death()
        remaining_lives = character.lose_life()
        get_audio().play("death_burst")

        self.particle_manager.spawn_death_burst(
            character.physics.rect.centerx,
            character.physics.rect.centery,
            particles_color,
            count=25
        )

        if remaining_lives <= 0:
            char_name = "IGNIS" if character.char_type == CharacterType.IGNIS else "CRYO"
            self.game_over = True
            self.game_over_reason = f"{char_name} KEHABISAN NYAWA!"
            get_audio().stop_all_loops()
            return

        self.toast.show(f"{reason_text} (Sisa Nyawa: {remaining_lives})", 3.0)
        spawn_pos = (
            self.level.spawn_ignis
            if character.char_type == CharacterType.IGNIS
            else self.level.spawn_cryo
        )
        self._reset_character(character, spawn_pos)
        get_audio().play("respawn")

    def load_level(self, map_path):
        """Memuat map Tiled lain dengan sistem level dan gameplay yang sama."""
        get_audio().stop_all_loops()
        self.level_map_path = map_path
        self.play_level_music(map_path)

        self.level = Level(self.level_map_path)
        
        self.ignis.reset_lives()
        self.cryo.reset_lives()

        self._reset_character(self.ignis, self.level.spawn_ignis)
        self._reset_character(self.cryo, self.level.spawn_cryo)

        self.camera.world_width = self.level.tilemap.world_width
        self.camera.world_height = self.level.tilemap.world_height

        self.camera.x = self.camera.y = 0.0
        self.camera.target_x = self.camera.target_y = 0.0

        self.particle_manager.clear()

        self.vfx_manager.clear()

        self.shockwave_flash = 0.0
        self.game_over = False
        self.game_over_reason = ""

    def reset_level(self):
        """Mereset level aktif dan mengembalikan pemain ke titik spawn."""
        # Reset memuat ulang map yang sedang dimainkan, bukan selalu Level 1.
        self.load_level(self.level_map_path)
        self.stats.reset()
        get_audio().play("reset")

    def update(self, dt, ignis_cmd, cryo_cmd):
        """Memperbarui fisika, level, interaksi bahaya, dan kamera."""
        self.stats.update_time(dt)

        solid_tiles = self.level.get_solid_tiles()
        ice_tiles = self.level.get_ice_tiles()
        one_way = self.level.get_one_way_platforms()

        # Update Karakter
        self.ignis.update(
            dt,
            ignis_cmd.move,
            ignis_cmd.jump_pressed,
            ignis_cmd.jump_released,
            ignis_cmd.dash_pressed,
            ignis_cmd.action_pressed,
            solid_tiles,
            ice_tiles,
            one_way
        )

        self.cryo.update(
            dt,
            cryo_cmd.move,
            cryo_cmd.jump_pressed,
            cryo_cmd.jump_released,
            cryo_cmd.dash_pressed,
            cryo_cmd.action_pressed,
            solid_tiles,
            ice_tiles,
            one_way
        )

        # Update Level Termodinamika
        old_solved = self.level.puzzle_solved
        old_completed = self.level.level_completed
        self.level.update(dt, self.ignis, self.cryo)
        if not old_solved and self.level.puzzle_solved:
            self.toast.show("KEDUA ALTAR TERISI PENUH! PORTAL KELUAR AKTIF!", 4.0)
            get_audio().play("portal_on")

        get_audio().set_loop(
            "portal_loop",
            self.level.puzzle_solved and not self.level.level_completed,
            "portal_loop",
        )
        if not old_completed and self.level.level_completed:
            get_audio().stop_all_loops()
            get_audio().play("victory")

        # Cek Bahaya Lingkungan (Air cair & Duri)
        HazardSystem.check_hazards(self.level, self.ignis, self.cryo, self.trigger_death)

        # Sinergi Karakter (Thermal Shockwave High-Five)
        if SynergySystem.check_thermal_shockwave(self.ignis, self.cryo):
            self.level.destroy_obsidian_in_shockwave(
                self.ignis.physics.rect,
                self.cryo.physics.rect
            )
            mid_x = (self.ignis.physics.rect.centerx + self.cryo.physics.rect.centerx) * 0.5
            mid_y = (self.ignis.physics.rect.centery + self.cryo.physics.rect.centery) * 0.5
            self.vfx_manager.spawn("thermal_shockwave", mid_x, mid_y)
            self.shockwave_flash = 0.25
            get_audio().play("shockwave")

        if self.shockwave_flash > 0.0:
            self.shockwave_flash = max(0.0, self.shockwave_flash - dt)

        # Update Partikel, VFX & UI Toast
        self.particle_manager.update(dt)
        self.vfx_manager.update(dt)
        self.toast.update(dt)

        # Update Kamera
        self.camera.update(dt, [self.ignis.physics.rect, self.cryo.physics.rect])

    def render(self):
        """Menggambar seluruh komponen game ke layar."""
        self.screen.fill(COLOR_BG)

        # Gambar Grid Halus
        cam_ox, cam_oy = self.camera.offset
        grid_size = TILE_SIZE
        for gx in range(0, SCREEN_WIDTH + grid_size, grid_size):
            offset_x = (gx - (cam_ox % grid_size))
            pygame.draw.line(self.screen, (25, 28, 40), (offset_x, 0), (offset_x, SCREEN_HEIGHT), 1)
        for gy in range(0, SCREEN_HEIGHT + grid_size, grid_size):
            offset_y = (gy - (cam_oy % grid_size))
            pygame.draw.line(self.screen, (25, 28, 40), (0, offset_y), (SCREEN_WIDTH, offset_y), 1)

        # Gambar Level & Karakter
        self.level.draw(self.screen, self.camera.offset)
        self.ignis.draw(self.screen, self.camera.offset)
        self.cryo.draw(self.screen, self.camera.offset)
        self.level.draw_liquid(self.screen, self.camera.offset)

        # Gambar Partikel & VFX
        self.particle_manager.draw(self.screen, self.camera.offset)
        self.vfx_manager.draw(self.screen, self.camera.offset)

        # Efek Kilatan Shockwave
        if self.shockwave_flash > 0.0:
            flash_alpha = int((self.shockwave_flash / 0.25) * 140)
            flash_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            flash_surf.fill((255, 255, 255, flash_alpha))
            self.screen.blit(flash_surf, (0, 0))

        # Gambar HUD & Toast
        self.hud.draw(
            self.screen,
            self.current_mode,
            self.active_solo_char,
            self.stats.elapsed_time,
            self.stats.death_count,
            self.clock.get_fps(),
            self.level,
            self.ignis.lives,
            self.cryo.lives,
        )
        self.toast.draw(self.screen, SCREEN_WIDTH)

        # Layar Kemenangan (Overlay)
        if self.level.level_completed:
            self.victory_modal.draw(
                self.screen,
                SCREEN_WIDTH,
                SCREEN_HEIGHT,
                self.stats.elapsed_time,
                self.stats.death_count,
                self.level.display_name,

                # Tampilkan jika ada next level
                self.current_level_index + 1 < len(self.level_paths)
            )
        elif self.game_over:
            self.game_over_modal.draw(
                self.screen,
                SCREEN_WIDTH,
                SCREEN_HEIGHT,
                self.stats.elapsed_time,
                self.stats.death_count,
                self.level.display_name,
                self.game_over_reason,
            )

        pygame.display.flip()

    def run(self):
        """Game loop utama."""
        self.running = True
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)

            if self.screen_state == ScreenState.MENU:
                action = self.main_menu.handle_events(pygame.event.get())
                if action == "QUIT":
                    self.running = False
                    break
                if action == "LEVEL_SELECT":
                    self.level_select_menu.selected_index = self.current_level_index
                    self.screen_state = ScreenState.LEVEL_SELECT
                    continue
                if action == "START":
                    self.current_mode = self.main_menu.selected_mode
                    self.current_level_index = 0
                    self.load_level(self.level_paths[0])
                    self.stats.reset()
                    self.screen_state = ScreenState.PLAYING
                    continue

                self.main_menu.update(dt)
                self.main_menu.draw(self.screen)
                pygame.display.flip()
                continue

            if self.screen_state == ScreenState.LEVEL_SELECT:
                action, level_idx = self.level_select_menu.handle_events(pygame.event.get())
                if action == "QUIT":
                    self.running = False
                    break
                if action == "BACK":
                    self.screen_state = ScreenState.MENU
                    continue
                if action == "START_LEVEL":
                    self.current_mode = self.main_menu.selected_mode
                    self.current_level_index = level_idx
                    self.load_level(self.level_paths[level_idx])
                    self.stats.reset()
                    self.screen_state = ScreenState.PLAYING
                    continue

                self.level_select_menu.draw(self.screen)
                pygame.display.flip()
                continue

            ignis_cmd, cryo_cmd = self.input_handler.process_inputs(
                self.current_mode,
                self.active_solo_char
            )

            if self.input_handler.should_quit:
                self.running = False
                break

            if self.input_handler.should_reset:
                self.reset_level()

            # Press 9 to skip to the next level (for testing purposes)
            if self.input_handler.should_skip_level:
                next_index = self.current_level_index + 1

                if next_index < len(self.level_paths):
                    self.current_level_index = next_index
                    self.load_level(self.level_paths[next_index])
                    self.stats.reset()
                    continue
                else:
                    # For final level, if skip is pressed, mark the level as completed to show victory modal
                    self.puzzle_solved = True
                    self.level.level_completed = True

            # Press 8 to skip back to the previous level
            if self.input_handler.should_skip_back:
                prev_index = self.current_level_index - 1

                if prev_index >= 0:
                    self.current_level_index = prev_index
                    self.load_level(self.level_paths[prev_index])
                    self.stats.reset()
                    continue

            if self.level.level_completed and self.input_handler.should_advance:
                next_index = self.current_level_index + 1
                
                if next_index < len(self.level_paths):
                    self.current_level_index = next_index
                    self.load_level(self.level_paths[next_index])
                    self.stats.reset()
                    continue

            if self.input_handler.mode_toggled:
                self.current_mode = (
                    GameMode.SOLO_SWAP
                    if self.current_mode == GameMode.COOP_LOCAL
                    else GameMode.COOP_LOCAL
                )
                get_audio().play("ui_click")

            if self.input_handler.solo_char_swapped:
                self.active_solo_char = (
                    CharacterType.CRYO
                    if self.active_solo_char == CharacterType.IGNIS
                    else CharacterType.IGNIS
                )
                get_audio().play("swap")

            if not self.level.level_completed and not self.game_over:
                self.update(dt, ignis_cmd, cryo_cmd)
            self.render()

        pygame.quit()