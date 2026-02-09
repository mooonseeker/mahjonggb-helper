import logging
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

# 导入重构后的核心模块
from core.game_models import MatchContext, ReactionRequest
from core.decision_engine import DecisionEngine
from core.tile_utils import normalize_tile, parse_py_packs
from core.expected_score_estimator import ExpectedScoreEstimator
from core.shanten_analyzer import ShantenAnalyzer

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mahjong-master")

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# 初始化决策引擎
engine = DecisionEngine()
shanten_analyzer = ShantenAnalyzer()

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/recommend_discard")
async def recommend_discard(ctx: MatchContext):
    """我方回合：计算打出哪张牌最优"""
    try:
        # 内部排序手牌，确保计算一致性
        ctx.me.hand.sort()
        recommendations = engine.suggest_discard(ctx)
        return {"recommendations": recommendations}
    except Exception as e:
        logger.error(f"Recommend error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return {"error": str(e)}

@app.post("/api/analyze_self_action")
async def analyze_self_action(ctx: MatchContext):
    """摸牌后：检查是否有自摸、暗杠、加杠的机会"""
    try:
        hand_tiles = sorted([normalize_tile(t) for t in ctx.me.hand])
        packs = parse_py_packs(ctx.me.packs)
        actions = []
        
        # 1. 自摸检查 (使用内核与期望番数估算器)
        if len(hand_tiles) == 14:
            for i in range(len(hand_tiles)):
                temp_hand = list(hand_tiles)
                win_tile = temp_hand.pop(i)
                # 使用内核直接判断是否胡牌
                if shanten_analyzer.is_hu(packs, tuple(sorted(temp_hand)) + (win_tile,)):
                    # 校验 8 番
                    est = ExpectedScoreEstimator()
                    res = est.estimate(packs, tuple(sorted(temp_hand)), ctx) # 这里需要特定 win_tile 的番数，暂时简化
                    # 重新精确计算该 win_tile 的番数
                    import MahjongGB
                    try:
                        fan_res = MahjongGB.MahjongFanCalculator(
                            packs, tuple(sorted(temp_hand)), win_tile, 0,
                            True, False, False, False,
                            ctx.seat_wind, ctx.prevalent_wind
                        )
                        fan = sum(f[0] for f in fan_res)
                        if fan >= 8:
                            actions.append({
                                "type": "HU", "tile": win_tile, "fan": fan,
                                "fan_details": [{"name": f[1], "fan": f[0]} for f in fan_res],
                                "description": f"自摸胡牌 {fan}番", "score": 200000 + fan
                            })
                            break
                    except: pass

        # 2. 暗杠检查
        for t in set(hand_tiles):
            if hand_tiles.count(t) == 4:
                actions.append({"type": "ANGANG", "tile": t, "description": "暗杠", "score": 10000})
        
        # 3. 加杠检查
        for p in ctx.me.packs:
            if p.type == "PENG" and normalize_tile(p.tile) in hand_tiles:
                actions.append({"type": "JIA-GANG", "tile": normalize_tile(p.tile), "description": "加杠", "score": 8000})
                
        return {"actions": actions}
    except Exception as e:
        logger.error(f"Self action analysis error: {e}")
        return {"error": str(e)}

@app.post("/api/analyze_reaction")
async def analyze_reaction(req: ReactionRequest):
    """对手回合：对手打出 target_tile，分析我是否应该 吃/碰/杠/胡"""
    try:
        # 调用引擎获取鸣牌建议
        results = engine.suggest_reaction(req)
        
        # 转换为前端预期的格式
        formatted_actions = []
        for res in results:
            act = {
                "type": res.type,
                "tile": res.tile,
                "score": res.score,
                "fan": res.fan,
                "fan_details": res.fan_details
            }
            if res.type == "HU":
                act["description"] = f"荣和"
            elif res.type == "PENG":
                act["discard_suggestion"] = res.discard
            elif res.type == "CHI":
                act["combo"] = res.combo
                # 计算中间张
                mid_num = sorted([int(res.tile[1]), int(res.combo[0][1]), int(res.combo[1][1])])[1]
                act["middle"] = f"{res.tile[0]}{mid_num}"
            
            formatted_actions.append(act)
            
        return {"actions": formatted_actions}
    except Exception as e:
        logger.error(f"Reaction error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)