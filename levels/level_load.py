from pathlib import Path

from levels.level_render import Level


LEVEL_1_MAP_PATH = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "level1.tmx"
)

class Level1(Level):
    def __init__(self):
        super().__init__(LEVEL_1_MAP_PATH)
