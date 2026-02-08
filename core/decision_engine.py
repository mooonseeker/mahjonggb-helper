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
        
    def suggest_discard(self, ctx: MatchContext) -> List[Recommendation]:
        # ... (保持原有逻辑不变)
        tracker = TileTracker(ctx)
        ukeire_calc = UkeireCalculator(tracker, self.analyzer)
        score_estimator = ExpectedScoreEstimator()
        defense_analyzer = DefenseAnalyzer(tracker)
        
        # 1. 计算游戏进度
        total_discards = sum(len(p.discards) for p in [ctx.me, ctx.shimo, ctx.duimen, ctx.shang])
        progress = min(total_discards / 70.0, 1.0)
        
        # 2. 获取基础数据
        packs = parse_py_packs(ctx.me.packs)
        hand = [normalize_tile(t) for t in ctx.me.hand]
        
        ukeire_results = ukeire_calc.calculate_discards(packs, hand)
        
        recommendations = []
        for res in ukeire_results:
            # 3. 评估番数和安全性
            temp_hand = list(hand)
            temp_hand.remove(res.discard)
            
            score_est = score_estimator.estimate(packs, tuple(sorted(temp_hand)), ctx)
            safety = defense_analyzer.calculate_safety_score(res.discard)
            
            # 4. 动态计算权重
            weights = self.weight_calc.calculate(progress, res.shanten)
            
            # 5. 综合评分
            eff_score = min(res.ukeire_count / 40.0, 1.0)
            score_score = (score_est.max_fan / 24.0) if score_est.is_8fan_achievable else (score_est.max_fan / 48.0)
            
            final_score = (
                weights.efficiency * eff_score +
                weights.expected_score * min(score_score, 1.0) +
                weights.safety * safety
            ) * 100.0
            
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
            
        # 4. 基准分计算：如果不鸣牌，当前手牌打出一张牌的最高评分是多少？
        # 这里实际上可以用来做“Pass”建议的对比
        
        actions.sort(key=lambda x: x.score, reverse=True)
        return actions
