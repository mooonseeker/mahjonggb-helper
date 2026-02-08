import unittest
from core.shanten_analyzer import ShantenAnalyzer
from core.ukeire_calculator import UkeireCalculator
from core.tile_tracker import TileTracker
from core.game_models import MatchContext, MyState, PlayerState
from core.tile_utils import normalize_tile

class TestOptimization(unittest.TestCase):
    def setUp(self):
        self.analyzer = ShantenAnalyzer()
        # Mock context for tracker
        self.ctx = MatchContext(
            prevalent_wind=0, seat_wind=0,
            me=MyState(hand=[], discards=[], packs=[]),
            shimo=PlayerState(discards=[], packs=[]),
            duimen=PlayerState(discards=[], packs=[]),
            shang=PlayerState(discards=[], packs=[])
        )
        self.tracker = TileTracker(self.ctx)

    def test_shanten_analyzer_basic(self):
        # Tenpai: W123 W456 B78 T11 T999 (13 tiles)
        # Sets: W123, W456, T999.
        # Left: B78 (waiting B6, B9), T11 (pair).
        # This is Tenpai (0-shanten).
        hand_13 = tuple(sorted(["W1", "W2", "W3", "W4", "W5", "W6", "B7", "B8", "T1", "T1", "T9", "T9", "T9"]))
        
        res = self.analyzer.analyze(tuple(), hand_13)
        self.assertEqual(res.shanten, 0)
        # B6 and B9 complete the sequence B678 or B789
        self.assertIn("B6", res.useful_tiles)
        self.assertIn("B9", res.useful_tiles)
        
    def test_seven_pairs(self):
        # 11 22 33 44 55 66 7 (13 tiles)
        hand = ["W1", "W1", "W2", "W2", "W3", "W3", "W4", "W4", "W5", "W5", "W6", "W6", "W7"]
        res = self.analyzer.analyze(tuple(), tuple(sorted(hand)))
        self.assertEqual(res.shanten, 0)
        # 'W7' completes the 7th pair
        self.assertIn("W7", res.useful_tiles)
        # It may contain other tiles like W1, W4 if they help in Regular patterns
        print(f"Seven Pairs Useful Tiles: {res.useful_tiles}")

    def test_ukeire_calc_no_crash(self):
        calc = UkeireCalculator(self.tracker, self.analyzer)
        packs = tuple()
        # W123 W456 B78 T11 T99 F1 (14 tiles, need to discard)
        hand = ["W1", "W2", "W3", "W4", "W5", "W6", "B7", "B8", "T1", "T1", "T9", "T9", "F1", "F2"]
        # Discard F1 or F2.
        
        results = calc.calculate_discards(packs, hand)
        self.assertTrue(len(results) > 0)
        for r in results:
            print(f"Discard {r.discard}: Shanten={r.shanten}, Count={r.ukeire_count}, Tiles={r.ukeire_tiles}")
            if r.discard == "F2":
                # Remaining: W123 W456 B78 T11 T99 F1
                # This is 1-shanten.
                # Useful: F1 to pair up? Or fix B78/T11/T99.
                pass

if __name__ == '__main__':
    unittest.main()
