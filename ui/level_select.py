"""
Menu Pemilihan Level (Level Select) untuk PhaseShift.
Menampilkan daftar 5 level beserta pratinjau skematik nyata dari file .tmx
(terrain, platform, air, lava, duri, barrier, altar, dan portal).
"""
import xml.etree.ElementTree as ET
from pathlib import Path
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_BG, COLOR_IGNIS_GLOW, COLOR_CRYO_GLOW,
    COLOR_TITLE
)
from engine.audio import get_audio
from levels.level_render import Level
from ui.ui_assets import Panel, load_image

TEXT_MUTED = (182, 192, 214)
ACCENT_GOLD = (245, 205, 95)


def _parse_tmx_summary(map_path):
    """Membaca struktur terrain dan objek gameplay nyata dari file .tmx."""
    tree = ET.parse(str(map_path))
    root = tree.getroot()
    cols = int(root.attrib["width"])
    rows = int(root.attrib["height"])

    kinds = set()
    for og in root.findall("objectgroup"):
        if og.attrib.get("name") != "Gameplay":
            continue
        for obj in og.findall("object"):
            for prop in obj.findall("./properties/property"):
                if prop.attrib.get("name") == "kind" and prop.attrib.get("value"):
                    kinds.add(prop.attrib.get("value"))

    stem = Path(map_path).stem.replace("_", " ")
    display_name = stem.title()
    if stem.lower().startswith("level") and stem[5:].strip().isdigit():
        display_name = f"Level {stem[5:].strip()}"

    return {
        "name": display_name,
        "cols": cols,
        "rows": rows,
        "kinds": kinds,
    }


def _build_minimap_surface(map_path, width, height):
    """Merender pratinjau map asli game (TiledMap + objek termal) lalu menskalakannya."""
    level = Level(map_path)
    world_w = max(1, level.tilemap.world_width)
    world_h = max(1, level.tilemap.world_height)

    full_surf = pygame.Surface((world_w, world_h))
    full_surf.fill(COLOR_BG)
    level.draw(full_surf, (0, 0))
    level.draw_liquid(full_surf, (0, 0))

    preview = pygame.transform.smoothscale(full_surf, (width, height))
    pygame.draw.rect(preview, (68, 76, 98), preview.get_rect(), width=1)
    return preview


class LevelSelectMenu:
    """Layar pemilih level dengan navigasi keyboard & mouse."""

    def __init__(self, level_paths, font_main, font_title, font_hud, font_sub):
        self.level_paths = list(level_paths)
        self.font_hero = pygame.font.SysFont("Segoe UI, Arial", 38, bold=True)
        self.font_title = font_title
        self.font_main = font_main
        self.font_sub = font_sub
        self.font_hud = font_hud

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
        self.divider = load_image("divider.png")

        self.selected_index = 0
        self.hovered_index = -1
        self.focus_zone = "LIST"  # "LIST", "PLAY", "BACK"
        self.play_hovered = False
        self.back_hovered = False

        self.summaries = [_parse_tmx_summary(p) for p in self.level_paths]
        self.minimaps = [_build_minimap_surface(p, 540, 310) for p in self.level_paths]

        self.row_rects = [
            pygame.Rect(80, 178 + i * 66, 396, 54)
            for i in range(len(self.level_paths))
        ]
        self.btn_play_rect = pygame.Rect(618, 558, 340, 48)
        self.btn_back_rect = pygame.Rect(974, 558, 176, 48)

    def _feature_tags(self, kinds):
        """Mengembalikan daftar label mekanik nyata yang ada di map."""
        mapping = [
            ("water", "Air", COLOR_CRYO_GLOW),
            ("lava", "Lava", COLOR_IGNIS_GLOW),
            ("barrier", "Tembok Es", (160, 225, 255)),
            ("barrier_obsidian", "Obsidian", (185, 145, 240)),
            ("spike", "Duri", (245, 125, 125)),
        ]
        return [(label, col) for key, label, col in mapping if key in kinds]

    def handle_events(self, events):
        """Mengembalikan ('START_LEVEL', index), ('BACK', None), ('QUIT', None), atau (None, None)."""
        for event in events:
            if event.type == pygame.QUIT:
                return ("QUIT", None)

            if event.type == pygame.MOUSEMOTION:
                self.hovered_index = -1
                for i, r in enumerate(self.row_rects):
                    if r.collidepoint(event.pos):
                        self.hovered_index = i
                self.play_hovered = self.btn_play_rect.collidepoint(event.pos)
                self.back_hovered = self.btn_back_rect.collidepoint(event.pos)

            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                for i, r in enumerate(self.row_rects):
                    if r.collidepoint(event.pos):
                        if self.selected_index == i:
                            get_audio().play("ui_confirm")
                            return ("START_LEVEL", i)
                        self.selected_index = i
                        self.focus_zone = "LIST"
                        get_audio().play("ui_click")
                        return (None, None)
                if self.btn_play_rect.collidepoint(event.pos):
                    get_audio().play("ui_confirm")
                    return ("START_LEVEL", self.selected_index)
                if self.btn_back_rect.collidepoint(event.pos):
                    get_audio().play("ui_click")
                    return ("BACK", None)

            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    get_audio().play("ui_click")
                    return ("BACK", None)

                if pygame.K_1 <= event.key <= pygame.K_9:
                    idx = event.key - pygame.K_1
                    if idx < len(self.level_paths):
                        self.selected_index = idx
                        get_audio().play("ui_confirm")
                        return ("START_LEVEL", idx)

                if event.key == pygame.K_TAB:
                    order = ["LIST", "PLAY", "BACK"]
                    self.focus_zone = order[(order.index(self.focus_zone) + 1) % len(order)]
                    get_audio().play("ui_click")
                elif event.key == pygame.K_UP:
                    if self.focus_zone == "LIST":
                        self.selected_index = (self.selected_index - 1) % len(self.level_paths)
                    else:
                        self.focus_zone = "LIST"
                    get_audio().play("ui_click")
                elif event.key == pygame.K_DOWN:
                    if self.focus_zone == "LIST":
                        self.selected_index = (self.selected_index + 1) % len(self.level_paths)
                    else:
                        self.focus_zone = "PLAY"
                    get_audio().play("ui_click")
                elif event.key == pygame.K_RIGHT:
                    self.focus_zone = "BACK" if self.focus_zone == "PLAY" else "PLAY"
                    get_audio().play("ui_click")
                elif event.key == pygame.K_LEFT:
                    self.focus_zone = "LIST" if self.focus_zone == "PLAY" else "PLAY"
                    get_audio().play("ui_click")
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.focus_zone == "BACK":
                        get_audio().play("ui_click")
                        return ("BACK", None)
                    get_audio().play("ui_confirm")
                    return ("START_LEVEL", self.selected_index)

        return (None, None)

    def draw(self, screen):
        screen.fill(COLOR_BG)

        # Header kiri
        kicker = self.font_hud.render("PHASESHIFT  |  PILIH LEVEL", True, TEXT_MUTED)
        screen.blit(kicker, (80, 72))

        title = self.font_hero.render("PILIH ARENA TERMAL", True, COLOR_TITLE)
        screen.blit(title, (80, 96))

        pygame.draw.rect(screen, COLOR_IGNIS_GLOW, (80, 148, 120, 3), border_radius=2)
        pygame.draw.rect(screen, ACCENT_GOLD, (206, 146, 6, 7), border_radius=1)
        pygame.draw.rect(screen, COLOR_CRYO_GLOW, (218, 148, 120, 3), border_radius=2)

        # Daftar 5 Level di kolom kiri
        for i, rect in enumerate(self.row_rects):
            is_sel = (i == self.selected_index)
            is_hov = (i == self.hovered_index)
            panel = self.panel_gold if is_sel else (self.panel_cyan if is_hov else self.panel_main)
            panel.draw(screen, rect.x, rect.y, rect.width, rect.height)

            if is_sel and self.focus_zone == "LIST":
                pygame.draw.rect(screen, ACCENT_GOLD, rect.inflate(6, 6), width=2, border_radius=8)

            summary = self.summaries[i]
            num_lbl = self.font_hud.render(f"0{i + 1}", True, ACCENT_GOLD if is_sel else TEXT_MUTED)
            name_col = ACCENT_GOLD if is_sel else COLOR_TITLE
            name_lbl = self.font_main.render(summary["name"], True, name_col)

            screen.blit(num_lbl, (rect.x + 20, rect.centery - num_lbl.get_height() // 2))
            screen.blit(name_lbl, (rect.x + 56, rect.centery - name_lbl.get_height() // 2))

            if self.ornament_diamond and is_sel:
                oy = rect.centery - self.ornament_diamond.get_height() // 2
                screen.blit(self.ornament_diamond, (rect.right - 18 - self.ornament_diamond.get_width(), oy))

        nav_note = self.font_hud.render(
            "Atas/Bawah: pilih | Enter/1-5: main | Tab: pindah tombol | Esc: kembali",
            True, TEXT_MUTED
        )
        screen.blit(nav_note, (80, 536))

        # Panel kanan: pratinjau skematik nyata level terpilih
        preview_panel = self.panel_main.draw(screen, 558, 76, 642, 560)
        if self.ornament_center:
            screen.blit(
                self.ornament_center,
                (preview_panel.centerx - self.ornament_center.get_width() // 2,
                 preview_panel.y - self.ornament_center.get_height() // 2 + 1),
            )

        sel_summary = self.summaries[self.selected_index]
        p_title = self.font_title.render(sel_summary["name"].upper(), True, COLOR_TITLE)
        p_dim = self.font_hud.render(
            f"Ukuran Peta: {sel_summary['cols']}x{sel_summary['rows']} Tile",
            True, TEXT_MUTED
        )
        screen.blit(p_title, (618, 108))
        screen.blit(p_dim, (618 + p_title.get_width() + 16, 114))

        # Minimap nyata dari TMX
        screen.blit(self.minimaps[self.selected_index], (618, 152))

        # Tag elemen/rintangan nyata pada level ini
        tags = self._feature_tags(sel_summary["kinds"])
        tx = 618
        ty = 482
        lbl_elemen = self.font_hud.render("Elemen Peta:", True, TEXT_MUTED)
        screen.blit(lbl_elemen, (tx, ty + 4))
        tx += lbl_elemen.get_width() + 12

        for label, col in tags:
            t_surf = self.font_hud.render(label, True, col)
            tw = t_surf.get_width() + 16
            tag_rect = pygame.Rect(tx, ty, tw, 24)
            pygame.draw.rect(screen, (24, 28, 40), tag_rect, border_radius=4)
            pygame.draw.rect(screen, col, tag_rect, width=1, border_radius=4)
            screen.blit(t_surf, (tag_rect.x + 8, tag_rect.y + 4))
            tx += tw + 8

        # Divider horizontal
        if self.divider:
            line = pygame.transform.scale(
                pygame.transform.rotate(self.divider, 90),
                (540, self.divider.get_width()),
            )
            screen.blit(line, (618, 532))
        else:
            pygame.draw.line(screen, (80, 95, 130), (618, 532), (1158, 532), 2)

        # Tombol aksi: Mainkan & Kembali
        play_hot = self.play_hovered or self.focus_zone == "PLAY"
        self.panel_gold.draw(
            screen,
            self.btn_play_rect.x, self.btn_play_rect.y,
            self.btn_play_rect.width, self.btn_play_rect.height,
        )
        if self.focus_zone == "PLAY":
            pygame.draw.rect(screen, ACCENT_GOLD, self.btn_play_rect.inflate(6, 6), width=2, border_radius=8)
        play_lbl = self.font_main.render(f"Mainkan {sel_summary['name']}", True, ACCENT_GOLD)
        screen.blit(
            play_lbl,
            (self.btn_play_rect.centerx - play_lbl.get_width() // 2,
             self.btn_play_rect.centery - play_lbl.get_height() // 2),
        )
        if self.ornament_diamond and play_hot:
            oy = self.btn_play_rect.centery - self.ornament_diamond.get_height() // 2
            screen.blit(self.ornament_diamond, (self.btn_play_rect.x + 14, oy))
            screen.blit(self.ornament_diamond, (self.btn_play_rect.right - 14 - self.ornament_diamond.get_width(), oy))

        back_panel = self.panel_cyan if self.back_hovered else self.panel_main
        back_panel.draw(
            screen,
            self.btn_back_rect.x, self.btn_back_rect.y,
            self.btn_back_rect.width, self.btn_back_rect.height,
        )
        if self.focus_zone == "BACK":
            pygame.draw.rect(screen, ACCENT_GOLD, self.btn_back_rect.inflate(6, 6), width=2, border_radius=8)
        back_lbl = self.font_main.render("Kembali", True, COLOR_TITLE)
        screen.blit(
            back_lbl,
            (self.btn_back_rect.centerx - back_lbl.get_width() // 2,
             self.btn_back_rect.centery - back_lbl.get_height() // 2),
        )
