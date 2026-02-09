from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass
from collections import Counter
from .tile_utils import normalize_tile, ALL_TILES

@dataclass
class FanPotential:
    name: str
    fan: int
    confidence: float  # 0.0 ~ 1.0, 表示达成该番种的概率/进度

class HandFeatures:
    """Pre-calculated features of a hand to avoid redundant iteration."""
    
    def __init__(self, hand: Tuple[str, ...], packs: Tuple):
        self.hand = hand
        self.packs = packs
        self.total_tiles = list(hand)
        
        # Flatten packs into the tile list
        # For simplicity in detection, we just need the suit information mostly
        
        # Count suits
        self.counts = Counter(self.total_tiles)
        self.suits = {'m': 0, 'p': 0, 's': 0, 'z': 0}
        self.suit_tiles = {'m': [], 'p': [], 's': [], 'z': []}
        
        for tile in self.total_tiles:
            if tile[0] == 'M': s = 'm'
            elif tile[0] == 'P': s = 'p'
            elif tile[0] == 'S': s = 's'
            else: s = 'z'
            
            self.suits[s] += 1
            self.suit_tiles[s].append(tile)

        self.hand_len = len(self.total_tiles)
        
        # Advanced features
        self.pair_count = 0
        self.triplet_count = 0
        self.terminal_count = 0 # 1, 9, Z
        self.simple_count = 0   # 2-8
        
        # Count pairs/triplets in hand
        for tile, count in self.counts.items():
            if count >= 2: self.pair_count += 1
            if count >= 3: self.triplet_count += 1
            
            # Count terminals vs simples
            if tile[0] in ['W', 'T', 'B', 'F', 'J'] or tile[1] in ['1', '9']:
                self.terminal_count += count
            else:
                self.simple_count += count
                
        # Add pack info
        for p in packs:
            self.triplet_count += 1

class FanDetector:
    def detect(self, features: HandFeatures) -> List[FanPotential]:
        raise NotImplementedError

class StraightDetector(FanDetector):
    """Detects Sequence based patterns like Pure Straight, Mixed Straight, etc."""
    
    def detect(self, features: HandFeatures) -> List[FanPotential]:
        results = []
        
        # 1. 一气通贯 (Pure Straight) - 16 fan: 1-9 of same suit
        for suit in ['m', 'p', 's']:
            tiles = [t for t in features.suit_tiles[suit]]
            nums = set(int(t[1]) for t in tiles if t[1].isdigit())
            unique_count = len(nums)
            if unique_count >= 6:
                results.append(FanPotential("一气通贯", 16, unique_count / 9.0 * 0.8))

        # 2. 三色三同顺 (Three-Colored Straight) - 8 fan
        m_nums = set(int(t[1]) for t in features.suit_tiles['m'] if t[1].isdigit())
        p_nums = set(int(t[1]) for t in features.suit_tiles['p'] if t[1].isdigit())
        s_nums = set(int(t[1]) for t in features.suit_tiles['s'] if t[1].isdigit())
        common_nums = m_nums & p_nums & s_nums
        if len(common_nums) >= 2:
            results.append(FanPotential("三色三同顺", 8, len(common_nums) / 3.0))

        # 3. 平和 (All Sequences) - 2 fan
        if features.terminal_count == 0 and features.triplet_count == 0:
            results.append(FanPotential("平和", 2, 0.9))
            
        return results

class SpecialDetector(FanDetector):
    """Detects Special patterns like Knitted Straight, Thirteen Orphans."""
    
    def detect(self, features: HandFeatures) -> List[FanPotential]:
        results = []
        
        # 1. 组合龙 (Knitted Straight) - 12 fan
        knitted_count = 0
        for suit in ['m', 'p', 's']:
            nums = set(int(t[1]) for t in features.suit_tiles[suit] if t[1].isdigit())
            knitted_count += len(nums)
        
        if knitted_count >= 7:
            results.append(FanPotential("组合龙/全不靠", 12, min(knitted_count / 14.0, 1.0)))

        # 2. 十三幺 (Thirteen Orphans) - 88 fan
        unique_terminals = len(set(t for t in features.total_tiles if t[0] in ['W', 'T', 'B', 'F', 'J'] or (len(t)>1 and t[1] in ['1', '9'])))
        if unique_terminals >= 9:
            results.append(FanPotential("十三幺", 88, unique_terminals / 13.0 * 0.6))
            
        return results

class TerminalDetector(FanDetector):
    """Detects Terminal/Honor based patterns."""
    
    def detect(self, features: HandFeatures) -> List[FanPotential]:
        results = []
        total = features.hand_len
        if total == 0: return []
        
        terminal_ratio = features.terminal_count / total
        if terminal_ratio > 0.7:
            results.append(FanPotential("混幺九/全带幺", 4, terminal_ratio))
            if terminal_ratio > 0.85 and features.pair_count + features.triplet_count >= 3:
                 results.append(FanPotential("混幺九", 32, terminal_ratio * 0.8))

        simple_ratio = features.simple_count / total
        if simple_ratio > 0.85:
            conf = simple_ratio
            if features.terminal_count == 0: conf = 1.0
            results.append(FanPotential("断幺九", 2, conf))
        return results

class KoutsuDetector(FanDetector):
    """Detects Triplet/Pair based patterns."""
    
    def detect(self, features: HandFeatures) -> List[FanPotential]:
        results = []
        if features.pair_count >= 4:
            results.append(FanPotential("对对和", 6, min(0.6 + (features.pair_count - 4) * 0.1, 1.0)))

        if len(features.packs) == 0:
             if features.pair_count >= 5:
                 results.append(FanPotential("七对", 24, 0.7))
             elif features.pair_count >= 6:
                 results.append(FanPotential("七对", 24, 0.9))
        return results

class ColorDetector(FanDetector):
    """Detects Full Flush (24), Half Flush (6), All Types (6), Lack One Suit (1)."""
    
    def detect(self, features: HandFeatures) -> List[FanPotential]:
        results = []
        total = features.hand_len
        if total == 0: return []

        for suit in ['m', 'p', 's']:
            suit_count = features.suits[suit]
            honor_count = features.suits['z']
            main_suit_ratio = (suit_count + honor_count) / total
            
            if main_suit_ratio > 0.6:
                confidence = main_suit_ratio
                if honor_count == 0:
                    results.append(FanPotential("清一色", 24, confidence * 0.9))
                else:
                    results.append(FanPotential("混一色", 6, confidence))

        zeros = [k for k in ['m', 'p', 's'] if features.suits[k] == 0]
        if len(zeros) > 0:
            results.append(FanPotential("缺一门", 1, 1.0))

        return results