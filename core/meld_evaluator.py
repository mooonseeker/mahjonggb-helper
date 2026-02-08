from typing import List, Dict, Optional
from .game_models import MatchContext, Pack, Recommendation
from .tile_utils import normalize_tile, parse_py_packs
from .shanten_analyzer import ShantenAnalyzer

class MeldAction:
    def __init__(self, action_type: str, tile: str, score: float, discard: Optional[str] = None, combo: List[str] = None):
        self.type = action_type # "CHI", "PENG", "GANG", "HU"
        self.tile = tile
        self.score = score
        self.discard = discard
        self.combo = combo or []

class MeldEvaluator:
    """Evaluates whether to chi/pong/kong/hu based on opponent's discard."""
    
    def __init__(self, decision_engine):
        self.engine = decision_engine
        self.analyzer = ShantenAnalyzer()

    def evaluate_hu(self, ctx: MatchContext, target_tile: str) -> Optional[MeldAction]:
        """Check if we can win (Hu) on this tile."""
        packs = parse_py_packs(ctx.me.packs)
        hand = tuple(sorted([normalize_tile(t) for t in ctx.me.hand]))
        target = normalize_tile(target_tile)
        
        # 使用 ExpectedScoreEstimator 检查番数
        from .expected_score_estimator import ExpectedScoreEstimator
        est = ExpectedScoreEstimator().estimate(packs, hand, ctx)
        
        # 注意：这里需要检查针对这张特定的 target_tile 是否能胡
        import MahjongGB
        try:
            res = MahjongGB.MahjongFanCalculator(
                packs, hand, target, 0,
                False, # 荣和
                False, False, False,
                ctx.seat_wind, ctx.prevalent_wind
            )
            fan = sum(f[0] for f in res)
            if fan >= 8:
                return MeldAction("HU", target, 200000 + fan) # 胡牌给予最高优先级分数
        except:
            pass
        return None

    def evaluate_pong(self, ctx: MatchContext, target_tile: str, source_seat: int) -> Optional[MeldAction]:
        target = normalize_tile(target_tile)
        hand = [normalize_tile(t) for t in ctx.me.hand]
        
        if hand.count(target) >= 2:
            # 模拟碰牌后的状态
            temp_hand = list(hand)
            temp_hand.remove(target)
            temp_hand.remove(target)
            
            new_pack = Pack(type="PENG", tile=target, offer=source_seat)
            
            # 创建模拟上下文
            import copy
            sim_ctx = copy.deepcopy(ctx)
            sim_ctx.me.hand = temp_hand
            sim_ctx.me.packs.append(new_pack)
            
            # 获取鸣牌并打出最优牌后的评分
            recommendations = self.engine.suggest_discard(sim_ctx)
            if recommendations:
                best = recommendations[0]
                return MeldAction("PENG", target, best.score, discard=best.discard)
        return None

    def evaluate_chi(self, ctx: MatchContext, target_tile: str) -> List[MeldAction]:
        target = normalize_tile(target_tile)
        if target[0] not in ['W', 'T', 'B']: return []
        
        hand = [normalize_tile(t) for t in ctx.me.hand]
        num = int(target[1])
        t_type = target[0]
        
        actions = []
        # 吃牌的三种组合
        combos = []
        def has(n): return f"{t_type}{n}" in hand
        
        if has(num-2) and has(num-1): combos.append([f"{t_type}{num-2}", f"{t_type}{num-1}"])
        if has(num-1) and has(num+1): combos.append([f"{t_type}{num-1}", f"{t_type}{num+1}"])
        if has(num+1) and has(num+2): combos.append([f"{t_type}{num+1}", f"{t_type}{num+2}"])
        
        for combo in combos:
            temp_hand = list(hand)
            for c in combo: temp_hand.remove(c)
            
            # 吃牌在 PyMahjongGB 中以中间张代表
            mid_num = sorted([num, int(combo[0][1]), int(combo[1][1])])[1]
            new_pack = Pack(type="CHI", tile=f"{t_type}{mid_num}", offer=1)
            
            import copy
            sim_ctx = copy.deepcopy(ctx)
            sim_ctx.me.hand = temp_hand
            sim_ctx.me.packs.append(new_pack)
            
            recommendations = self.engine.suggest_discard(sim_ctx)
            if recommendations:
                best = recommendations[0]
                actions.append(MeldAction("CHI", target, best.score, discard=best.discard, combo=combo))
        
        return actions
