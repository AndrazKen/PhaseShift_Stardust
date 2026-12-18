"""Reusable Tiled level loading and shared environmental puzzle behavior."""
import math
import os
from pathlib import Path
import pygame

from engine.vfx import VFXSheet
from levels.thermal_system import (
    FrozenBarrier,
    LavaTile,
    ThermalCrucible,
    WaterTile,
    ObsidianBarrier,
)
from levels.tiled_map import TiledMap

_ROOT_DIR = Path(__file__).resolve().parent.parent
_SPRITES_DIR = _ROOT_DIR / "assets" / "sprites"
_PORTAL_SHEET_CACHE = {}


def _get_portal_sheets(scale=0.75):
    """Memuat dan men-cache seluruh sprite sheet portal pada skala tertentu."""
    if scale in _PORTAL_SHEET_CACHE:
        return _PORTAL_SHEET_CACHE[scale]

    specs = {
        "locked": ("portal-locked-sheet.png", 96, 11),
        "half-ignis": ("portal-half-ignis-sheet.png", 96, 11),
        "half-cryo": ("portal-half-cryo-sheet.png", 96, 11),
        "active": ("portal-active-sheet.png", 96, 11),
        "opening": ("portal-opening-sheet.png", 43, 7),
    }
    raw_fw, raw_fh = 104, 112
    raw_px, raw_py = 52, 98
    scaled_w = max(1, int(round(raw_fw * scale)))
    scaled_h = max(1, int(round(raw_fh * scale)))
    scaled_pivot = (int(round(raw_px * scale)), int(round(raw_py * scale)))

    sheets = {}
    for state, (fname, total_frames, cols) in specs.items():
        path = str(_SPRITES_DIR / fname)
        sheet = VFXSheet(
            path,
            frame_size=(raw_fw, raw_fh),
            total_frames=total_frames,
            cols=cols,
            fps=30,
            pivot=scaled_pivot,
        )
        if sheet.frames:
            if scale != 1.0:
                sheet.frames = [
                    pygame.transform.scale(f, (scaled_w, scaled_h))
                    for f in sheet.frames
                ]
                sheet.fw = scaled_w
                sheet.fh = scaled_h
            sheets[state] = sheet

    _PORTAL_SHEET_CACHE[scale] = sheets
    return sheets


class Level:
    def __init__(self, map_path):
        self.map_path = map_path
        self.tilemap = TiledMap(map_path)
        map_stem = Path(map_path).stem.replace("_", " ")
        default_name = map_stem.title()
        if map_stem.lower().startswith("level"):
            suffix = map_stem[5:].strip()
            if suffix.isdigit():
                default_name = f"Level {suffix}"

        self.display_name = self.tilemap.data.properties.get(
            "display_name", default_name
        )

        self.solid_tiles = []
        self.one_way_platforms = []
        self.spike_tiles = []
        self.water_tiles = []
        self.lava_tiles = []
        self.barriers = []
        self.obsidian_barriers = []

        self.crucible_ignis = None
        self.crucible_cryo = None
        self.portal_rect = None
        self.spawn_ignis = None
        self.spawn_cryo = None
        self.puzzle_solved = False
        self.level_completed = False
        self.anim_time = 0.0
        self.portal_opening_timer = None
        self.portal_sheets = _get_portal_sheets(scale=0.75)

        self._load_tiled_level()

    def _load_tiled_level(self):
        # Lapisan visual dan collision memakai nama yang sama di setiap map.
        self.solid_tiles = self.tilemap.tile_rectangles("Terrain")
        self.one_way_platforms = self.tilemap.tile_rectangles("Platform")

        for obj in self.tilemap.objects("Gameplay"):
            kind = obj.properties.get("kind")

            if kind == "water":
                self.water_tiles.append(WaterTile(obj.x, obj.y))

            elif kind == "lava":
                width = obj.width or self.tilemap.data.tilewidth
                height = obj.height or self.tilemap.data.tileheight
                self.lava_tiles.append(LavaTile(obj.x, obj.y, width, height))

            elif kind == "spike":
                self.spike_tiles.append(
                    pygame.FRect(obj.x, obj.y, obj.width, obj.height)
                )

            elif kind == "barrier":
                _, tile_image = self._load_barrier_image(obj)
                self.barriers.append(FrozenBarrier(obj.x, obj.y, tile_image))

            elif kind == "barrier_obsidian":
                gid, tile_image = self._load_barrier_image(obj)

                if tile_image is None:
                    raise ValueError(f"Could not load visual_gid {gid} on {obj.name!r}")

                self.obsidian_barriers.append(
                    ObsidianBarrier(obj.x, obj.y, tile_image)
                )

            elif kind == "altar":
                element = obj.properties.get("element")

                if element == "ignis":
                    if self.crucible_ignis is not None:
                        raise ValueError("Tiled map has more than one Ignis altar")
                    self.crucible_ignis = ThermalCrucible(obj.x, obj.y, "ignis")

                elif element == "cryo":
                    if self.crucible_cryo is not None:
                        raise ValueError("Tiled map has more than one Cryo altar")
                    self.crucible_cryo = ThermalCrucible(obj.x, obj.y, "cryo")

                else:
                    raise ValueError(
                        f"Altar object {obj.name!r} needs "
                        "element='ignis' or element='cryo'"
                    )
                
            elif kind == "portal":
                self.portal_rect = pygame.FRect(
                    obj.x, obj.y, obj.width, obj.height
                )

            elif kind == "spawn_ignis":
                # Titik spawn Tiled adalah sudut kiri atas hitbox pemain.
                self.spawn_ignis = (obj.x, obj.y)

            elif kind == "spawn_cryo":
                self.spawn_cryo = (obj.x, obj.y)

            else:
                raise ValueError(
                    f"Unknown or missing kind on Tiled object {obj.name!r}"
                )

        required = {
            "Ignis spawn": self.spawn_ignis,
            "Cryo spawn": self.spawn_cryo,
            "Ignis altar": self.crucible_ignis,
            "Cryo altar": self.crucible_cryo,
            "Portal": self.portal_rect,
        }
        missing = [name for name, value in required.items() if value is None]
        if missing:
            raise ValueError(
                "Missing required Tiled map objects: " + ", ".join(missing)
            )
        if self.portal_rect.width <= 0 or self.portal_rect.height <= 0:
            raise ValueError("Tiled portal object must have a non-zero rectangle")

    def _load_barrier_image(self, obj):
        gid = obj.properties.get("visual_gid")
        if gid is None:
            raise ValueError(
                f"Missing visual_gid property on Tiled object {obj.name!r}"
            )

        internal_gid = self.tilemap.data.register_gid(gid)
        self.tilemap.data.reload_images()
        tile_image = self.tilemap.data.get_tile_image_by_gid(internal_gid)
        return gid, tile_image

    def update(self, dt, ignis, cryo):
        self.anim_time += dt
        if self.portal_opening_timer is not None:
            self.portal_opening_timer += dt

        self._update_liquid_tiles(dt)
        self._update_freezing(cryo)
        self._update_heating(dt, ignis)
        self._update_altars(dt, ignis, cryo)
        self._update_portal_completion(ignis, cryo)

    def _update_liquid_tiles(self, dt):
        for water in self.water_tiles:
            water.update(dt)
        for lava in self.lava_tiles:
            lava.update(dt)

    def _update_freezing(self, cryo):
        if cryo.is_acting:
            freeze_zone = pygame.FRect(
                cryo.physics.rect.x - 100,
                cryo.physics.rect.y - 20,
                cryo.physics.rect.width + 260,
                cryo.physics.rect.height + 90,
            )
        elif cryo.dash_timer > 0.0:
            freeze_zone = pygame.FRect(
                cryo.physics.rect.x - 30,
                cryo.physics.rect.y - 10,
                cryo.physics.rect.width + 60,
                cryo.physics.rect.height + 30,
            )
        else:
            freeze_zone = None

        for water in self.water_tiles:
            in_freeze_zone = (
                freeze_zone is not None and freeze_zone.colliderect(water.rect)
            )
            if in_freeze_zone and not water.freeze_zone_active:
                water.freeze()
            water.freeze_zone_active = in_freeze_zone

    def _update_heating(self, dt, ignis):
        ignis_is_heating = ignis.is_acting or ignis.dash_timer > 0.0
        if ignis_is_heating:
            if ignis.physics.facing_right:
                heat_zone = pygame.FRect(
                    ignis.physics.rect.x - 8,
                    ignis.physics.rect.y - 10,
                    ignis.physics.rect.width + 55,
                    ignis.physics.rect.height + 25,
                )
            else:
                heat_zone = pygame.FRect(
                    ignis.physics.rect.x - 55,
                    ignis.physics.rect.y - 10,
                    ignis.physics.rect.width + 55,
                    ignis.physics.rect.height + 25,
                )

            for water in self.water_tiles:
                if water.is_frozen and heat_zone.colliderect(water.rect):
                    water.melt()

            for barrier in self.barriers:
                if not barrier.is_destroyed and heat_zone.colliderect(barrier.rect):
                    melt_speed = 190.0 if ignis.is_acting else 300.0
                    barrier.apply_heat(melt_speed * dt)

    def _update_altars(self, dt, ignis, cryo):
        ignis_channeling = bool(
            self.crucible_ignis
            and ignis.physics.rect.colliderect(self.crucible_ignis.rect)
            and ignis.is_acting
        )
        if self.crucible_ignis:
            self.crucible_ignis.update(dt, ignis_channeling)

        cryo_channeling = bool(
            self.crucible_cryo
            and cryo.physics.rect.colliderect(self.crucible_cryo.rect)
            and cryo.is_acting
        )
        if self.crucible_cryo:
            self.crucible_cryo.update(dt, cryo_channeling)

        if (
            not self.puzzle_solved
            and self.crucible_ignis
            and self.crucible_cryo
            and self.crucible_ignis.is_fully_charged
            and self.crucible_cryo.is_fully_charged
        ):
            self.puzzle_solved = True
            self.portal_opening_timer = 0.0

    def _update_portal_completion(self, ignis, cryo):
        if self.puzzle_solved and self.portal_rect:
            ignis_in = ignis.physics.rect.colliderect(self.portal_rect)
            cryo_in = cryo.physics.rect.colliderect(self.portal_rect)
            if ignis_in and cryo_in:
                self.level_completed = True

    # Solid state
    def get_solid_tiles(self):
        solids = list(self.solid_tiles)
        solids.extend(water.rect for water in self.water_tiles if water.is_frozen)
        solids.extend(
            barrier.rect for barrier in self.barriers if not barrier.is_destroyed
        )
        solids.extend(
            barrier.rect
            for barrier in self.obsidian_barriers
            if not barrier.is_destroyed
        )
        return solids

    def get_ice_tiles(self):
        return [water.rect for water in self.water_tiles if water.is_frozen]

    def get_one_way_platforms(self):
        return self.one_way_platforms

    def destroy_obsidian_in_shockwave(self, ignis_rect, cryo_rect):
        center_x = (ignis_rect.centerx + cryo_rect.centerx) / 2
        center_y = (ignis_rect.centery + cryo_rect.centery) / 2
        radius = 96

        shock_area = pygame.FRect(
            center_x - radius,
            center_y - radius,
            radius * 2,
            radius * 2,
        )

        for barrier in self.obsidian_barriers:
            if not barrier.is_destroyed and shock_area.colliderect(barrier.rect):
                barrier.destroy()       

    def draw(self, surface, camera_offset=(0, 0)):
        self.tilemap.draw(surface, camera_offset)

        for barrier in self.barriers:
            barrier.draw(surface, camera_offset, self.anim_time)

        for barrier in self.obsidian_barriers:
            barrier.draw(surface, camera_offset)

        if self.crucible_ignis:
            self.crucible_ignis.draw(surface, camera_offset, self.anim_time)
        if self.crucible_cryo:
            self.crucible_cryo.draw(surface, camera_offset, self.anim_time)

        if self.portal_rect:
            self._draw_portal(surface, camera_offset)

    def _draw_portal(self, surface, camera_offset):
        ox, oy = camera_offset
        ignis_full = bool(self.crucible_ignis and self.crucible_ignis.is_fully_charged)
        cryo_full = bool(self.crucible_cryo and self.crucible_cryo.is_fully_charged)

        if self.puzzle_solved or (ignis_full and cryo_full):
            state = "active"
        elif ignis_full:
            state = "half-ignis"
        elif cryo_full:
            state = "half-cryo"
        else:
            state = "locked"

        sheet = self.portal_sheets.get(state)
        if sheet and sheet.frames:
            idx = int(self.anim_time * sheet.fps) % len(sheet.frames)
            blit_x = self.portal_rect.centerx - sheet.pivot[0] - ox
            blit_y = self.portal_rect.bottom - sheet.pivot[1] - oy
            surface.blit(sheet.frames[idx], (blit_x, blit_y))

            if self.portal_opening_timer is not None:
                op_sheet = self.portal_sheets.get("opening")
                if op_sheet and op_sheet.frames:
                    op_idx = int(self.portal_opening_timer * op_sheet.fps)
                    if op_idx < len(op_sheet.frames):
                        op_x = self.portal_rect.centerx - op_sheet.pivot[0] - ox
                        op_y = self.portal_rect.bottom - op_sheet.pivot[1] - oy
                        surface.blit(op_sheet.frames[op_idx], (op_x, op_y))
                    else:
                        self.portal_opening_timer = None
            return

        px = self.portal_rect.x - ox
        py = self.portal_rect.y - oy
        pw, ph = self.portal_rect.width, self.portal_rect.height
        portal_surf = pygame.Surface((pw + 24, ph + 24), pygame.SRCALPHA)

        if self.puzzle_solved:
            spin = self.anim_time * 4.0
            pygame.draw.ellipse(
                portal_surf,
                (180, 80, 255, 180),
                (4, 4, pw + 16, ph + 16),
            )
            rx = math.cos(spin) * 8
            pygame.draw.ellipse(
                portal_surf,
                (255, 230, 100, 240),
                (12 + rx, 8, pw, ph),
                width=3,
            )
            pygame.draw.circle(
                portal_surf,
                (255, 255, 255),
                (portal_surf.get_width() // 2, portal_surf.get_height() // 2),
                8,
            )
        else:
            pygame.draw.ellipse(
                portal_surf, (60, 50, 80, 120), (4, 4, pw + 16, ph + 16)
            )
            pygame.draw.ellipse(
                portal_surf, (100, 90, 120, 160), (12, 8, pw, ph), width=2
            )

        surface.blit(portal_surf, (px - 12, py - 12))

    def draw_liquid(self, surface, camera_offset=(0, 0)):
        for water in self.water_tiles:
            water.draw(surface, camera_offset, self.anim_time)

        for lava in self.lava_tiles:
            lava.draw(surface, camera_offset)