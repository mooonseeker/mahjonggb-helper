from typing import List, Tuple, Dict
import MahjongGB
from .game_models import MatchContext
from .tile_utils import ALL_TILES, normalize_tile
from .fan_detectors import HandFeatures, ColorDetector, TerminalDetector, KoutsuDetector, StraightDetector, SpecialDetector

class ScoreEstimate:
    def __init__(self, max_fan: float, is_8fan_achievable: bool, fan_details: List[Dict] = None):
        self.max_fan = max_fan
        self.is_8fan_achievable = is_8fan_achievable
        self.fan_details = fan_details or []

class ExpectedScoreEstimator:
    """Estimate expected fan count for current hand direction."""
    
    def __init__(self):
        self.detectors = [
            ColorDetector(),
            TerminalDetector(),
            KoutsuDetector(),
            StraightDetector(),
            SpecialDetector()
        ]
    
    def estimate(self, packs: Tuple, hand: Tuple, context: MatchContext) -> ScoreEstimate:
        """
        Estimate the potential fan count. 
        Uses exact calculation for tenpai/near-tenpai, and heuristic detection for others.
        """
        max_fan = 0.0
        potential_8fan = False
        best_details = []

        # 1. 精确计算（针对听牌/一向听）
        # 遍历所有可能的和牌（枚举所有 34 种牌作为和牌尝试）
        for win_tile in ALL_TILES:
            try:
                # 调用 PyMahjongGB 计算番种
                res = MahjongGB.MahjongFanCalculator(
                    packs, hand, win_tile, 0, 
                    True,  # 假设自摸以估算最大潜力
                    False, False, False, 
                    context.seat_wind, context.prevalent_wind
                )
                
                fan = sum(f[0] for f in res)
                if fan > max_fan:
                    max_fan = float(fan)
                    best_details = [{"name": f[1], "fan": f[0]} for f in res]
                
                if fan >= 8:
                    potential_8fan = True
            except Exception:
                continue
        
        # 2. 启发式探测（如果精确计算未能达到8番，或者手牌处于非听牌阶段）
        # 我们始终运行探测器来补充潜在方向
        features = HandFeatures(hand, packs)
        detected_potentials = []
        
        for detector in self.detectors:
            potentials = detector.detect(features)
            detected_potentials.extend(potentials)
            
        # 聚合探测结果
        # 简单的求和逻辑可能不准确，这里取置信度最高的单一方向作为补充
        # 或者将兼容的番种叠加（暂未实现兼容性检查，先取最大值）
        heuristic_max = 0.0
        heuristic_details = []
        
        for p in detected_potentials:
            expected_value = p.fan * p.confidence
            if expected_value > heuristic_max:
                heuristic_max = expected_value
                heuristic_details = [{"name": f"{p.name}(预判)", "fan": p.fan}]
                
                # 如果有高置信度的大牌方向，认为8番可达
                if p.fan >= 8 and p.confidence > 0.4:
                    potential_8fan = True
        
        # 如果精确计算结果很低（说明还没听牌），使用启发式结果
        if max_fan < 1.0 and heuristic_max > 0:
            max_fan = heuristic_max
            best_details = heuristic_details
            
        return ScoreEstimate(max_fan, potential_8fan, best_details)
