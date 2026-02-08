import unittest
from core.game_models import MatchContext, MyState, PlayerState, ReactionRequest
from core.decision_engine import DecisionEngine

class TestDecisionEngine(unittest.TestCase):
    
    def setUp(self):
        self.engine = DecisionEngine()

    def test_discard_strategy_qingyise(self):
        """测试：手牌明显倾向清一色时，是否建议打出杂色牌"""
        ctx = MatchContext(
            me=MyState(
                # 大量万子，夹杂几张条子
                hand=["W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8", "W9", "W9", "T1", "B1", "F1", "F2"],
                discards=[],
                packs=[]
            )
        )
        
        # 强制排序，模拟真实环境
        ctx.me.hand.sort()
        
        recommendations = self.engine.suggest_discard(ctx)
        top_rec = recommendations[0]
        
        print(f"\n[QingYiSe Test] Top Discard: {top_rec.discard}, Score: {top_rec.score:.2f}")
        
        # 应该优先打出 T1, B1, F1, F2 中的一张，而不是拆万子
        self.assertIn(top_rec.discard, ["T1", "B1", "F1", "F2"])

    def test_reaction_pong(self):
        """测试：有对子时是否建议碰牌"""
        ctx = MatchContext(
            me=MyState(
                # 有两张中(J1)
                hand=["J1", "J1", "W1", "W2", "W3", "T5", "T6", "T7", "B1", "B2", "B3", "F1", "F2"],
                discards=[],
                packs=[]
            )
        )
        
        # 模拟上家打出 J1
        req = ReactionRequest(
            context=ctx,
            target_tile="J1",
            source_seat=1
        )
        
        actions = self.engine.suggest_reaction(req)
        
        print(f"\n[Pong Test] Actions found: {len(actions)}")
        for a in actions:
            print(f"- Type: {a.type}, Score: {a.score:.2f}")
            
        # 应该包含 PENG 选项
        has_pong = any(a.type == "PENG" for a in actions)
        self.assertTrue(has_pong, "Should suggest PONG for J1")

    def test_eight_fan_constraint(self):
        """测试：是否能识别 8 番起和约束"""
        ctx = MatchContext(
            me=MyState(
                # 一个简单的听牌型，但可能不够 8 番
                hand=["W2","W3","W4", "T2","T3","T4", "B2","B3","B4", "W6","W7","W8", "T5","T8"], 
                discards=[],
                packs=[]
            )
        )
        
        recommendations = self.engine.suggest_discard(ctx)
        if recommendations:
            top = recommendations[0]
            print(f"\n[8-Fan Test] Discard: {top.discard}, MaxFan: {top.max_fan}, 8FanSafe: {top.is_8fan_safe}")

if __name__ == '__main__':
    unittest.main()