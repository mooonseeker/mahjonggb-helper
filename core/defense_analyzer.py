from typing import Dict
from .tile_tracker import TileTracker
from .tile_utils import ALL_TILES, normalize_tile

class DefenseAnalyzer:
    """Analyze tile safety for defense."""
    
    def __init__(self, tracker: TileTracker):
        self.tracker = tracker
        
    def calculate_safety_score(self, tile: str) -> float:
        """
        Calculate a safety score for a tile from 0.0 (dangerous) to 1.0 (safe).
        """
        t = normalize_tile(tile)
        remaining = self.tracker.get_remaining(t)
        
        # 基础安全性：剩余越少越安全
        # 0张剩余 = 1.0 (绝对安全), 4张剩余 = 0.0 (最不安全)
        safety = (4 - remaining) / 4.0
        
        # 牌型加成
        # 字牌 (J1-J3, F1-F4) 和 幺九牌 (1, 9) 通常更安全
        if t[0] in ['J', 'F']:
            safety += 0.2
        elif t[1] in ['1', '9']:
            safety += 0.1
            
        return min(safety, 1.0)
