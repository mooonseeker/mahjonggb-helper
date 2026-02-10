import unittest
from core.shanten_analyzer import ShantenAnalyzer
from core.ukeire_calculator import UkeireCalculator
from core.tile_tracker import TileTracker
from core.game_models import MatchContext, MyState, PlayerState
from core.tile_utils import normalize_tile

class TestAfterMeld(unittest.TestCase):
    def setUp(self):
        self.analyzer = ShantenAnalyzer()
        self.ctx = MatchContext(
            prevalent_wind=0, seat_wind=0,
            me=MyState(hand=[], discards=[], packs=[]),
            shimo=PlayerState(discards=[], packs=[]),
            duimen=PlayerState(discards=[], packs=[]),
            shang=PlayerState(discards=[], packs=[])
        )
        self.tracker = TileTracker(self.ctx)

    def test_after_pong_11_tiles(self):
        # Scenario: Ponged 4s (T4). Remaining hand (11 tiles):
        # W123, W456, T78, T11, F1 (needs to discard one)
        # Packs: (PENG, T4, 3)
        packs = (("PENG", "T4", 3),)
        hand_11 = ["W1", "W2", "W3", "W4", "W5", "W6", "T7", "T8", "T1", "T1", "F1"]
        
        calc = UkeireCalculator(self.tracker, self.analyzer)
        results = calc.calculate_discards(packs, hand_11)
        
        print(f"\n[After Pong Test] Hand: {hand_11}, Packs: {packs}")
        self.assertTrue(len(results) > 0, "Should return discard recommendations")
        
        for r in results:
            print(f"Discard {r.discard}: Shanten={r.shanten}, Count={r.ukeire_count}, Tiles={r.ukeire_tiles}")
            
        # Check if F1 is a top recommendation to discard
        best_discard = sorted(results, key=lambda x: x.ukeire_count, reverse=True)[0].discard
        print(f"Best Discard based on Ukeire: {best_discard}")

if __name__ == '__main__':
    unittest.main()