import pygame
from pytmx import TiledObjectGroup, TiledTileLayer
from pytmx.util_pygame import load_pygame


class TiledMap:
    def __init__(self, path):
        self.data = load_pygame(str(path))
        self.world_width = self.data.width * self.data.tilewidth
        self.world_height = self.data.height * self.data.tileheight

    def draw(self, surface, camera_offset=(0, 0)):
        offset_x, offset_y = camera_offset
        animation_time = pygame.time.get_ticks()

        for layer in self.data.visible_layers:
            if isinstance(layer, TiledTileLayer):
                for tile_x, tile_y, gid in layer.iter_data():
                    if not gid:
                        continue

                    image = self._tile_image_at(gid, animation_time)
                    screen_x = tile_x * self.data.tilewidth - offset_x
                    screen_y = tile_y * self.data.tileheight - offset_y
                    surface.blit(image, (screen_x, screen_y))

            elif isinstance(layer, TiledObjectGroup):
                for obj in layer:
                    if not obj.visible or not obj.gid:
                        continue

                    image = self._tile_image_at(obj.gid, animation_time)
                    size = (
                        max(1, round(obj.width)),
                        max(1, round(obj.height)),
                    )
                    if image.get_size() != size:
                        image = pygame.transform.scale(image, size)

                    if obj.rotation:
                        image = pygame.transform.rotate(image, -obj.rotation)

                    screen_x = obj.x - offset_x
                    screen_y = obj.y - offset_y
                    surface.blit(image, (screen_x, screen_y))

    # Animasi torch
    def _tile_image_at(self, gid, animation_time):
        properties = self.data.get_tile_properties_by_gid(gid) or {}
        frames = properties.get("frames", [])

        if frames:
            total_duration = sum(frame.duration for frame in frames)
            if total_duration > 0:
                # Gunakan durasi frame dari tileset agar animasi mengikuti pengaturan Tiled.
                frame_time = animation_time % total_duration
                for frame in frames:
                    if frame_time < frame.duration:
                        return self.data.get_tile_image_by_gid(frame.gid)
                    frame_time -= frame.duration

        return self.data.get_tile_image_by_gid(gid)

    def objects(self, layer_name):
        layer = self.data.get_layer_by_name(layer_name)
        if not isinstance(layer, TiledObjectGroup):
            raise ValueError(f'Tiled layer "{layer_name}" must be an object layer')
        return layer

    def rectangles(self, layer_name):
        return [
            pygame.FRect(obj.x, obj.y, obj.width, obj.height)
            for obj in self.objects(layer_name)
        ]

    def tile_rectangles(self, layer_name):
        layer = self.data.get_layer_by_name(layer_name)
        return [
            pygame.FRect(
                tile_x * self.data.tilewidth,
                tile_y * self.data.tileheight,
                self.data.tilewidth,
                self.data.tileheight,
            )
            for tile_x, tile_y, _ in layer.tiles()
        ]