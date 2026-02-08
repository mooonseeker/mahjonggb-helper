import unittest
from core.game_models import MatchContext, MyState, PlayerState, Pack
from core.tile_tracker import TileTracker
from core.shanten_analyzer import ShantenAnalyzer
from core.expected_score_estimator import ExpectedScoreEstimator
from core.tile_utils import normalize_tile

class TestCoreModules(unittest.TestCase):
    
    def setUp(self):
        # 构造一个标准的测试上下文
        self.ctx = MatchContext(
            prevalent_wind=0,
            seat_wind=0,
            me=MyState(
                hand=["W1", "W1", "W2", "W2", "W3", "W3", "T1", "T2", "T3", "B5", "B6", "B7", "F1"],
                discards=["F2", "F3"],
                packs=[]
            ),
            shimo=PlayerState(discards=["W9"], packs=[]),
            duimen=PlayerState(discards=["W9"], packs=[]),
            shang=PlayerState(discards=["W9"], packs=[])
        )

    def test_tile_tracker(self):
        tracker = TileTracker(self.ctx)
        # 我手上有2张W1，应该还剩2张
        self.assertEqual(tracker.get_remaining("W1"), 2)
        # 场上已经打了3张W9，应该还剩1张
        self.assertEqual(tracker.get_remaining("W9"), 1)
        # 没人打过 W5，应该剩4张
        self.assertEqual(tracker.get_remaining("W5"), 4)

    def test_shanten_analyzer(self):
        analyzer = ShantenAnalyzer()
        packs = tuple()
        # 这是一个听牌手牌 (听 F1)
        hand = tuple(sorted([normalize_tile(t) for t in self.ctx.me.hand]))
        
        # 13张牌计算向听数
        shanten = analyzer.calculate_shanten(packs, hand)
        self.assertEqual(shanten, 0) # 0 代表听牌

    def test_score_estimator(self):
        estimator = ExpectedScoreEstimator()
        packs = tuple()
        hand = tuple(sorted([normalize_tile(t) for t in self.ctx.me.hand]))
        
        # 这个手牌是 纯全带么(4) + 三色三步高(6) ? 不对，这只是简单的平胡牌型
        # W1W1 W2W2 W3W3 (只是对子) T1T2T3 B5B6B7 F1
        # 听 F1
        
        estimate = estimator.estimate(packs, hand, self.ctx)
        # 它至少应该能计算出番数
        print(f"Max Fan: {estimate.max_fan}")
        self.assertIsNotNone(estimate.max_fan)
        # 验证是否包含潜在的胡牌详情
        if estimate.max_fan > 0:
            self.assertTrue(len(estimate.fan_details) > 0)

if __name__ == '__main__':
    unittest.main()
