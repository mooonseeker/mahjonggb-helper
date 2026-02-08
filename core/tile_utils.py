from typing import List, Tuple
from .game_models import Pack

TILE_MAP = {
    "w1": "W1", "w2": "W2", "w3": "W3", "w4": "W4", "w5": "W5", "w6": "W6", "w7": "W7", "w8": "W8", "w9": "W9",
    "t1": "T1", "t2": "T2", "t3": "T3", "t4": "T4", "t5": "T5", "t6": "T6", "t7": "T7", "t8": "T8", "t9": "T9",
    "b1": "B1", "b2": "B2", "b3": "B3", "b4": "B4", "b5": "B5", "b6": "B6", "b7": "B7", "b8": "B8", "b9": "B9",
    "f1": "F1", "f2": "F2", "f3": "F3", "f4": "F4", # 东南西北
    "j1": "J1", "j2": "J2", "j3": "J3"              # 中发白
}
ALL_TILES = list(TILE_MAP.values())

def normalize_tile(t: str) -> str:
    """Normalize tile string to kernel format (e.g., 'w1' -> 'W1')"""
    return TILE_MAP.get(t.lower(), t.upper())

def parse_py_packs(packs: List[Pack]) -> Tuple:
    """Convert Pack objects to PyMahjongGB Tuple format."""
    parsed = []
    for p in packs:
        tile = normalize_tile(p.tile)
        if p.type == "ANGANG":
            parsed.append(("GANG", tile, 0))
        else:
            parsed.append((p.type, tile, p.offer))
    return tuple(parsed)

def get_pack_used_tiles(pack: Pack) -> List[str]:
    """Calculate tiles used by a single meld (pack)."""
    t = normalize_tile(pack.tile)
    if pack.type in ["PENG", "GANG", "ANGANG"]:
        count = 4 if "GANG" in pack.type else 3
        return [t] * count
    elif pack.type == "CHI":
        prefix = t[0]
        n = int(t[1])
        return [f"{prefix}{n-1}", f"{prefix}{n}", f"{prefix}{n+1}"]
    return []
