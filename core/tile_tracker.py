from typing import List, Dict
from .game_models import MatchContext
from .tile_utils import normalize_tile, get_pack_used_tiles, ALL_TILES

class TileTracker:
    """Track all visible tiles to calculate remaining counts."""
    
    def __init__(self, ctx: MatchContext):
        self.visible_counts = {tile: 0 for tile in ALL_TILES}
        self._load_context(ctx)
        
    def _load_context(self, ctx: MatchContext):
        """Aggregate visible tiles from the match context."""
        # 汇总我方的牌
        for tile in ctx.me.hand:
            self.visible_counts[normalize_tile(tile)] += 1
            
        # 汇总所有玩家的弃牌和副露
        all_players = [ctx.me, ctx.shimo, ctx.duimen, ctx.shang]
        for p in all_players:
            for tile in p.discards:
                self.visible_counts[normalize_tile(tile)] += 1
            for pack in p.packs:
                for tile in get_pack_used_tiles(pack):
                    self.visible_counts[normalize_tile(tile)] += 1
                    
    def get_remaining(self, tile: str) -> int:
        """Get remaining count for a specific tile (0-4)."""
        return max(0, 4 - self.visible_counts.get(normalize_tile(tile), 0))
    
    def get_all_visible_tiles(self) -> List[str]:
        """Return a flat list of all visible tiles."""
        res = []
        for tile, count in self.visible_counts.items():
            res.extend([tile] * count)
        return res
