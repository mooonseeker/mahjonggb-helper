import MahjongGB
from typing import List, Tuple, Dict, Set, Optional
from dataclasses import dataclass
from .tile_utils import normalize_tile

@dataclass
class ShantenResult:
    shanten: int
    useful_tiles: List[str]
    type: str  # "Regular", "SevenPairs", "ThirteenOrphans", etc.

class ShantenAnalyzer:
    """Analyze shanten across all possible winning patterns."""

    def __init__(self):
        pass

    def calculate_shanten(self, packs: Tuple, hand: Tuple) -> int:
        """
        Calculate the minimum shanten for the given hand.
        Wraps MahjongGB.MahjongShanten.
        """
        try:
            return MahjongGB.MahjongShanten(packs, hand)
        except Exception:
            return 99

    def analyze(self, packs: Tuple, hand: Tuple) -> ShantenResult:
        """
        Comprehensive analysis returning min shanten and useful tiles.
        Optimized to use specific shanten functions based on hand structure.
        """
        results = []
        hand_len = len(hand)
        pack_len = len(packs)
        
        # 1. Standard Pattern (Regular)
        # RegularShanten supports (3n + 1) tiles: 1, 4, 7, 10, 13
        if hand_len in (1, 4, 7, 10, 13):
            try:
                s, u = MahjongGB.RegularShanten(hand)
                results.append(ShantenResult(s, list(u), "Regular"))
            except Exception:
                pass

        # 2. Special Patterns (Mostly Menqing / No Melds)
        if pack_len == 0 and hand_len == 13:
            # Seven Pairs
            try:
                s, u = MahjongGB.SevenPairsShanten(hand)
                results.append(ShantenResult(s, list(u), "SevenPairs"))
            except Exception:
                pass
            
            # Thirteen Orphans
            try:
                s, u = MahjongGB.ThirteenOrphansShanten(hand)
                results.append(ShantenResult(s, list(u), "ThirteenOrphans"))
            except Exception:
                pass
            
            # Honors And Knitted (QuanBuKao)
            try:
                s, u = MahjongGB.HonorsAndKnittedTilesShanten(hand)
                results.append(ShantenResult(s, list(u), "HonorsAndKnitted"))
            except Exception:
                pass

        # 3. Knitted Straight (ZuHeLong) - supports 10 or 13 tiles
        if hand_len in (10, 13):
            try:
                s, u = MahjongGB.KnittedStraightShanten(hand)
                results.append(ShantenResult(s, list(u), "KnittedStraight"))
            except Exception:
                pass

        # Find best result
        if not results:
            # Fallback for weird states, though shouldn't happen in normal play
            # If no specific shanten calc worked, fallback to generic (which gives no useful tiles)
            s = self.calculate_shanten(packs, hand)
            return ShantenResult(s, [], "Generic")

        min_shanten = min(r.shanten for r in results)
        
        # Merge useful tiles from all paths that lead to min_shanten
        best_useful = set()
        for r in results:
            if r.shanten == min_shanten:
                best_useful.update(r.useful_tiles)
                
        return ShantenResult(min_shanten, sorted(list(best_useful)), "Mixed")

    def is_tenpai(self, packs: Tuple, hand: Tuple) -> bool:
        """Check if the hand is in Tenpai (shanten == 0)."""
        return self.calculate_shanten(packs, hand) == 0

    def is_hu(self, packs: Tuple, hand: Tuple) -> bool:
        """Check if the hand is Hu (shanten == -1)."""
        return self.calculate_shanten(packs, hand) == -1
