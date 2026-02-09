from typing import List, Dict, Optional
from .game_models import MatchContext, Recommendation, FanDetail, ReactionRequest
from .tile_tracker import TileTracker
from .shanten_analyzer import ShantenAnalyzer
from .ukeire_calculator import UkeireCalculator
from .expected_score_estimator import ExpectedScoreEstimator
from .defense_analyzer import DefenseAnalyzer
from .weight_calculator import DynamicWeightCalculator
from .tile_utils import parse_py_packs, normalize_tile
from .meld_evaluator import MeldEvaluator, MeldAction

class DecisionEngine:
    """Main decision engine combining all analyzers."""
    
    def __init__(self):
        self.analyzer = ShantenAnalyzer()
        self.weight_calc = DynamicWeightCalculator()
        self.meld_evaluator = MeldEvaluator(self)
        
    def _compute_unified_score(self, progress: float, shanten: int, ukeire_count: int, max_fan: int, safety: float, is_8fan_achievable: bool) -> float:
        """
        Unified scoring algorithm based on weight-system-design.md.
        Used for discards, melds, and Hu actions to ensure comparability.
        """
        # 1. 动态权重计算
        score_feasible = 1.0 if is_8fan_achievable else 0.2
        weights = self.weight_calc.calculate(progress, shanten, score_feasible=score_feasible)
        
        # 2. 维度归一化
        # 效率评分：以 40 张有效牌为 1.0；胡牌状态(shanten < 0)直接为 1.0
        eff_score = 1.0 if shanten < 0 else min(ukeire_count / 40.0, 1.0)
        
        # 番数评分归一化
        if max_fan < 8:
            score_score = max_fan / 16.0
        else:
            score_score = 0.5 + 0.5 * (1 - 8.0 / max_fan)
            
        # 安全性评分：胡牌状态(shanten < 0)直接为 1.0
        safe_score = 1.0 if shanten < 0 else safety
        
        # 3. 加权综合评分
        final_score = (
            weights.efficiency * eff_score +
            weights.expected_score * min(score_score, 1.0) +
            weights.safety * safe_score
        ) * 100.0
        
        return final_score

    def suggest_discard(self, ctx: MatchContext) -> List[Recommendation]:
        tracker = TileTracker(ctx)
        ukeire_calc = UkeireCalculator(tracker, self.analyzer)
        score_estimator = ExpectedScoreEstimator()
        defense_analyzer = DefenseAnalyzer(tracker)
        
        total_discards = sum(len(p.discards) for p in [ctx.me, ctx.shimo, ctx.duimen, ctx.shang])
        progress = min(total_discards / 70.0, 1.0)
        
        packs = parse_py_packs(ctx.me.packs)
        hand = [normalize_tile(t) for t in ctx.me.hand]
        
        ukeire_results = ukeire_calc.calculate_discards(packs, hand)
        
        recommendations = []
        for res in ukeire_results:
            temp_hand = list(hand)
            temp_hand.remove(res.discard)
            
            score_est = score_estimator.estimate(packs, tuple(sorted(temp_hand)), ctx)
            safety = defense_analyzer.calculate_safety_score(res.discard)
            
            final_score = self._compute_unified_score(
                progress, res.shanten, res.ukeire_count, 
                score_est.max_fan, safety, score_est.is_8fan_achievable
            )
            
            recommendations.append(Recommendation(
                discard=res.discard,
                shanten=res.shanten,
                ukeire_count=res.ukeire_count,
                max_fan=score_est.max_fan,
                is_8fan_safe=score_est.is_8fan_achievable,
                score=final_score,
                fan_details=[FanDetail(name=f['name'], fan=f['fan']) for f in score_est.fan_details]
            ))
            
        recommendations.sort(key=lambda x: x.score, reverse=True)
        return recommendations

    def suggest_reaction(self, req: ReactionRequest) -> List[MeldAction]:
        """Suggest whether to chi/pong/kong/hu or pass."""
        actions = []
        
        # 1. 胡牌检查 (最高优先级)
        hu = self.meld_evaluator.evaluate_hu(req.context, req.target_tile)
        if hu: actions.append(hu)
        
        # 2. 碰牌/杠牌检查
        pong = self.meld_evaluator.evaluate_pong(req.context, req.target_tile, req.source_seat)
        if pong: actions.append(pong)
        
        # 3. 吃牌检查 (仅上家)
        if req.source_seat == 1:
            chi_actions = self.meld_evaluator.evaluate_chi(req.context, req.target_tile)
            actions.extend(chi_actions)
            
        # 4. PASS 分数：如果不鸣牌，当前手牌的最优打法分数是多少？
        recommendations = self.suggest_discard(req.context)
        if recommendations:
            best_pass = recommendations[0]
            actions.append(MeldAction(type="PASS", tile="", score=best_pass.score))
        else:
            # 理论上不会发生，至少有一张牌可以打
            actions.append(MeldAction(type="PASS", tile="", score=0.0))
        
        # 按分数降序排列
        actions.sort(key=lambda x: x.score, reverse=True)
        return actions
