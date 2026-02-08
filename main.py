import MahjongGB
import logging
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Tuple, Optional, Dict

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mahjong-master")

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# --- 基础常量与映射 ---
TILE_MAP = {
    "w1": "W1", "w2": "W2", "w3": "W3", "w4": "W4", "w5": "W5", "w6": "W6", "w7": "W7", "w8": "W8", "w9": "W9",
    "t1": "T1", "t2": "T2", "t3": "T3", "t4": "T4", "t5": "T5", "t6": "T6", "t7": "T7", "t8": "T8", "t9": "T9",
    "b1": "B1", "b2": "B2", "b3": "B3", "b4": "B4", "b5": "B5", "b6": "B6", "b7": "B7", "b8": "B8", "b9": "B9",
    "f1": "F1", "f2": "F2", "f3": "F3", "f4": "F4", # 东南西北
    "j1": "J1", "j2": "J2", "j3": "J3"              # 中发白
}
ALL_TILES = list(TILE_MAP.values())

# --- 数据模型 (Pydantic) ---

class Pack(BaseModel):
    type: str # "CHI", "PENG", "GANG", "ANGANG"
    tile: str # 代表牌 (吃牌时为中间张)
    offer: int # 0:暗杠, 1:上家, 2:对家, 3:下家

class FanDetail(BaseModel):
    name: str
    fan: int

class Recommendation(BaseModel):
    discard: str
    shanten: int
    ukeire_count: int
    max_fan: int
    is_8fan_safe: bool
    score: float
    fan_details: List[FanDetail] = []

class PlayerState(BaseModel):
    # 其他玩家只需记录公开信息
    discards: List[str] = []
    packs: List[Pack] = []

class MyState(PlayerState):
    # 我还需要记录手牌
    hand: List[str]

class MatchContext(BaseModel):
    prevalent_wind: int = 0 # 圈风: 0东, 1南, 2西, 3北
    seat_wind: int = 0      # 门风: 0东, 1南, 2西, 3北
    
    me: MyState
    # 按照相对位置：下家(Right), 对家(Opposite), 上家(Left)
    shimo: PlayerState = PlayerState() # 下家
    duimen: PlayerState = PlayerState() # 对家
    shang: PlayerState = PlayerState() # 上家

class ReactionRequest(BaseModel):
    context: MatchContext
    target_tile: str
    source_seat: int # 1:上家(Left), 2:对家(Opposite), 3:下家(Right)

# --- 辅助函数 ---

def normalize_tile(t: str) -> str:
    return TILE_MAP.get(t.lower(), t.upper())

def parse_py_packs(packs: List[Pack]) -> Tuple:
    """转换为 PyMahjongGB 内核需要的 Tuple 格式"""
    parsed = []
    for p in packs:
        tile = normalize_tile(p.tile)
        if p.type == "ANGANG":
            parsed.append(("GANG", tile, 0))
        else:
            parsed.append((p.type, tile, p.offer))
    return tuple(parsed)

def get_pack_used_tiles(pack: Pack) -> List[str]:
    """计算一副露占用的牌"""
    t = normalize_tile(pack.tile)
    if pack.type in ["PENG", "GANG", "ANGANG"]:
        count = 4 if "GANG" in pack.type else 3
        return [t] * count
    elif pack.type == "CHI":
        prefix = t[0]
        n = int(t[1])
        return [f"{prefix}{n-1}", f"{prefix}{n}", f"{prefix}{n+1}"]
    return []

def get_total_visible_tiles(ctx: MatchContext) -> List[str]:
    """汇总所有场上已见牌（不可在牌山中获得的牌）"""
    visible = []
    visible.extend([normalize_tile(t) for t in ctx.me.hand])
    all_players = [ctx.me, ctx.shimo, ctx.duimen, ctx.shang]
    for p in all_players:
        for pack in p.packs:
            visible.extend(get_pack_used_tiles(pack))
        visible.extend([normalize_tile(t) for t in p.discards])
    return visible

def calculate_score(shanten: int, max_fan: int, ukeire: int, is_8fan: bool) -> float:
    """
    评分公式优化：平衡 速度(Shanten) 与 打点(Fan)
    
    旧逻辑: Shanten权重 10000, Fan权重 20 -> 极度偏向速度，容易造成无番听牌。
    新逻辑: 
    1. 基础分: (10 - shanten) * 10000
    2. 番数分: max_fan * 2000 
       - 意味着: 5番的价值 ≈ 1向听的差距。
       - 如果为了凑8番(16000分)而后退一步(损失10000分)，AI现在会认为值得 (净赚6000)。
    3. 8番奖励: 额外 +5000 (确保8番是质变)
    """
    base = (10 - shanten) * 10000
    fan_score = max_fan * 2000
    fan_bonus = 5000 if is_8fan else 0
    return base + fan_score + fan_bonus + ukeire

# --- API 路由 ---

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/recommend_discard")
async def recommend_discard(ctx: MatchContext):
    """我方回合：计算打出哪张牌最优"""
    try:
        ctx.me.hand.sort() # 强制后端排序
        hand_tiles = [normalize_tile(t) for t in ctx.me.hand]
        current_packs = parse_py_packs(ctx.me.packs)
        visible_tiles = get_total_visible_tiles(ctx)
        
        recommendations = []
        unique_discards = sorted(list(set(hand_tiles)))

        for discard in unique_discards:
            temp_hand = list(hand_tiles)
            temp_hand.remove(discard)
            temp_hand_tuple = tuple(sorted(temp_hand))
            
            try:
                shanten = MahjongGB.MahjongShanten(current_packs, temp_hand_tuple)
                total_ukeire = 0
                max_fan = 0
                potential_8fan = False
                best_fan_details = []
                
                if shanten >= 0:
                    for t in ALL_TILES:
                        test_hand_tuple = tuple(sorted(list(temp_hand_tuple) + [t]))
                        try:
                            new_shanten = MahjongGB.MahjongShanten(current_packs, test_hand_tuple)
                            if new_shanten < shanten:
                                remaining = 4 - visible_tiles.count(t) 
                                if remaining > 0:
                                    total_ukeire += remaining
                                    if new_shanten == -1:
                                        try:
                                            res = MahjongGB.MahjongFanCalculator(
                                                current_packs, temp_hand_tuple, t, 0, 
                                                True, False, False, False, 
                                                ctx.seat_wind, ctx.prevalent_wind
                                            )
                                            fan = sum(f[0] for f in res)
                                            if fan >= 8: potential_8fan = True
                                            if fan > max_fan:
                                                max_fan = fan
                                                best_fan_details = [FanDetail(name=f[1], fan=f[0]) for f in res]
                                        except: pass
                        except: continue

                score = calculate_score(shanten, max_fan, total_ukeire, potential_8fan)
                recommendations.append(Recommendation(
                    discard=discard, shanten=shanten, ukeire_count=total_ukeire,
                    max_fan=max_fan, is_8fan_safe=potential_8fan, score=score,
                    fan_details=best_fan_details
                ))
            except Exception as e:
                logger.error(f"Error calculating discard {discard}: {e}")
                continue

        recommendations.sort(key=lambda x: x.score, reverse=True)
        return {"recommendations": recommendations}
    except Exception as e:
        logger.error(f"Recommend error: {e}")
        return {"error": str(e)}

@app.post("/api/analyze_self_action")
async def analyze_self_action(ctx: MatchContext):
    """摸牌后：检查是否有自摸、暗杠、加杠的机会"""
    try:
        hand_tiles = sorted([normalize_tile(t) for t in ctx.me.hand])
        current_packs = parse_py_packs(ctx.me.packs)
        actions = []
        
        # 1. 自摸
        if len(hand_tiles) == 14:
            for i in range(len(hand_tiles)):
                test_hand = list(hand_tiles)
                win_tile = test_hand.pop(i)
                try:
                    res = MahjongGB.MahjongFanCalculator(
                        current_packs, tuple(sorted(test_hand)), win_tile, 0,
                        True, False, False, False,
                        ctx.seat_wind, ctx.prevalent_wind
                    )
                    fan = sum(f[0] for f in res)
                    if fan >= 8:
                        actions.append({
                            "type": "HU", "tile": win_tile, "fan": fan,
                            "fan_details": [FanDetail(name=f[1], fan=f[0]) for f in res],
                            "description": f"自摸胡牌 {fan}番", "score": 200000 + fan
                        })
                        break
                except: pass

        # 2. 暗杠
        for t in set(hand_tiles):
            if hand_tiles.count(t) == 4:
                actions.append({"type": "ANGANG", "tile": t, "description": "暗杠", "score": 10000})
        
        # 3. 加杠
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
        ctx = req.context
        target = normalize_tile(req.target_tile)
        hand_tiles = sorted([normalize_tile(t) for t in ctx.me.hand])
        current_packs = parse_py_packs(ctx.me.packs)
        actions = []
        
        # 1. 荣和
        try:
            res = MahjongGB.MahjongFanCalculator(
                current_packs, tuple(hand_tiles), target, 0,
                False, False, False, False,
                ctx.seat_wind, ctx.prevalent_wind
            )
            fan = sum(f[0] for f in res)
            if fan >= 8:
                actions.append({
                    "type": "HU", "tile": target, "fan": fan,
                    "fan_details": [FanDetail(name=f[1], fan=f[0]) for f in res],
                    "description": f"荣和 {fan}番", "score": 100000 + fan
                })
        except: pass 
        
        # 2. 碰
        if hand_tiles.count(target) >= 2:
            temp_hand = list(hand_tiles); temp_hand.remove(target); temp_hand.remove(target)
            new_pack = ("PENG", target, req.source_seat)
            new_packs_tuple = current_packs + (new_pack,)
            min_shanten = 99
            best_discard = None
            for discard in set(temp_hand):
                check_hand = list(temp_hand); check_hand.remove(discard)
                try:
                    s = MahjongGB.MahjongShanten(new_packs_tuple, tuple(sorted(check_hand)))
                    if s < min_shanten: min_shanten = s; best_discard = discard
                except: pass
            actions.append({
                "type": "PENG", "tile": target, "shanten_after": min_shanten,
                "discard_suggestion": best_discard, "score": (10 - min_shanten) * 1000
            })
            
        # 3. 杠
        if hand_tiles.count(target) == 3:
            actions.append({"type": "GANG", "tile": target, "description": "明杠", "score": 5000})
            
        # 4. 吃
        if req.source_seat == 1: 
            t_type = target[0]
            if t_type in ['W', 'T', 'B'] and target[1].isdigit():
                num = int(target[1])
                def has(n): return f"{t_type}{n}" in hand_tiles
                combos = []
                if has(num-2) and has(num-1): combos.append({"combo": [f"{t_type}{num-2}", f"{t_type}{num-1}"], "middle": f"{t_type}{num-1}"})
                if has(num-1) and has(num+1): combos.append({"combo": [f"{t_type}{num-1}", f"{t_type}{num+1}"], "middle": f"{t_type}{num}"})
                if has(num+1) and has(num+2): combos.append({"combo": [f"{t_type}{num+1}", f"{t_type}{num+2}"], "middle": f"{t_type}{num+1}"})
                for c in combos:
                    temp_hand = list(hand_tiles); [temp_hand.remove(card) for card in c["combo"]]
                    new_pack = ("CHI", c["middle"], 1)
                    new_packs_tuple = current_packs + (new_pack,)
                    min_s = 99
                    for d in set(temp_hand):
                        chk = list(temp_hand); chk.remove(d)
                        try:
                            s = MahjongGB.MahjongShanten(new_packs_tuple, tuple(sorted(chk)))
                            if s < min_s: min_s = s
                        except: pass
                    actions.append({
                        "type": "CHI", "tile": target, "combo": c["combo"], "middle": c["middle"],
                        "shanten_after": min_s, "score": (10 - min_s) * 1000
                    })
        actions.sort(key=lambda x: x["score"], reverse=True)
        return {"actions": actions}
    except Exception as e:
        logger.error(f"Reaction error: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
