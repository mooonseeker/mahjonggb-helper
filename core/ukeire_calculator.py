import MahjongGB
from typing import List, Tuple, Dict, Set
from .tile_utils import ALL_TILES, normalize_tile
from .tile_tracker import TileTracker
from .shanten_analyzer import ShantenAnalyzer

class UkeireResult:
    def __init__(self, discard: str, shanten: int, ukeire_count: int, ukeire_tiles: List[str]):
        self.discard = discard
        self.shanten = shanten
        self.ukeire_count = ukeire_count
        self.ukeire_tiles = ukeire_tiles

class UkeireCalculator:
    """Calculate effective tiles (ukeire) for each discard option."""
    
    def __init__(self, tracker: TileTracker, analyzer: ShantenAnalyzer):
        self.tracker = tracker
        self.analyzer = analyzer
        
    def calculate_discards(self, packs: Tuple, hand: List[str]) -> List[UkeireResult]:
        """Evaluate all possible discards and return their ukeire results."""
        results = []
        unique_hand = sorted(list(set(hand)))
        
        for discard in unique_hand:
            temp_hand = list(hand)
            temp_hand.remove(discard)
            temp_hand_tuple = tuple(sorted(temp_hand))
            
            # Use the optimized analyzer to get both shanten and useful tiles at once
            analysis = self.analyzer.analyze(packs, temp_hand_tuple)
            
            current_shanten = analysis.shanten
            ukeire_tiles = analysis.useful_tiles
            total_remaining = 0
            
            if ukeire_tiles:
                # Optimized path: direct calculation from useful tiles
                for tile in ukeire_tiles:
                    remaining = self.tracker.get_remaining(tile)
                    if remaining > 0:
                        total_remaining += remaining
            else:
                # Fallback path: brute force (only if analyzer failed to return useful tiles)
                # This should be very rare with the new ShantenAnalyzer
                if current_shanten >= 0:
                    for tile in ALL_TILES:
                        remaining = self.tracker.get_remaining(tile)
                        if remaining <= 0:
                            continue
                            
                        test_hand = tuple(sorted(temp_hand + [tile]))
                        new_shanten = self.analyzer.calculate_shanten(packs, test_hand)
                        
                        if new_shanten < current_shanten:
                            ukeire_tiles.append(tile)
                            total_remaining += remaining
            
            results.append(UkeireResult(
                discard=discard,
                shanten=current_shanten,
                ukeire_count=total_remaining,
                ukeire_tiles=ukeire_tiles
            ))
            
        return results
