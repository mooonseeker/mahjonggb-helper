import MahjongGB
from typing import List, Tuple, Dict
from .game_models import MatchContext
from .tile_utils import ALL_TILES, normalize_tile

class ScoreEstimate:
    def __init__(self, max_fan: int, is_8fan_achievable: bool, fan_details: List[Dict] = None):
        self.max_fan = max_fan
        self.is_8fan_achievable = is_8fan_achievable
        self.fan_details = fan_details or []

class ExpectedScoreEstimator:
    """Estimate expected fan count for current hand direction."""
    
    def estimate(self, packs: Tuple, hand: Tuple, context: MatchContext) -> ScoreEstimate:
        """
        Estimate the potential fan count. 
        Currently focuses on exact calculation for tenpai/near-tenpai hands.
        """
        max_fan = 0
        potential_8fan = False
        best_details = []

        # 遍历所有可能的和牌（枚举所有 34 种牌作为和牌尝试）
        for win_tile in ALL_TILES:
            try:
                # 调用 PyMahjongGB 计算番种
                # 参数: packs, hand, winTile, flowerCount, isSelfDrawn, is4thTile, isAboutToWin, isWallLast, seatWind, prevalentWind
                res = MahjongGB.MahjongFanCalculator(
                    packs, hand, win_tile, 0, 
                    True,  # 假设自摸以估算最大潜力
                    False, False, False, 
                    context.seat_wind, context.prevalent_wind
                )
                
                fan = sum(f[0] for f in res)
                if fan > max_fan:
                    max_fan = fan
                    best_details = [{"name": f[1], "fan": f[0]} for f in res]
                
                if fan >= 8:
                    potential_8fan = True
            except Exception:
                # 如果不能组成和牌型，计算器会报错，直接跳过
                continue
        
        return ScoreEstimate(max_fan, potential_8fan, best_details)
