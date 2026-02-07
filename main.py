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
    source_seat: int # 1:上家(Left), 2:对家(Opposite), 3:下家(Right) -> 注意这里定义和 PyMahjongGB 的 offer 对应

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
            # offer: 1=上家, 2=对家, 3=下家
            parsed.append((p.type, tile, p.offer))
    return tuple(parsed)

def get_pack_used_tiles(pack: Pack) -> List[str]:
    """计算一副露占用的牌"""
    t = normalize_tile(pack.tile)
    if pack.type in ["PENG", "GANG", "ANGANG"]:
        # 碰3张，杠4张
        count = 4 if "GANG" in pack.type else 3
        return [t] * count
    elif pack.type == "CHI":
        # 吃牌：中间张 t，占用 t-1, t, t+1
        prefix = t[0]
        n = int(t[1])
        return [f"{prefix}{n-1}", f"{prefix}{n}", f"{prefix}{n+1}"]
    return []

def get_total_visible_tiles(ctx: MatchContext) -> List[str]:
    """汇总所有场上已见牌（不可在牌山中获得的牌）"""
    visible = []
    
    # 1. 自己的手牌 (当然不可摸)
    visible.extend([normalize_tile(t) for t in ctx.me.hand])
    
    # 2. 所有人的副露
    all_players = [ctx.me, ctx.shimo, ctx.duimen, ctx.shang]
    for p in all_players:
        for pack in p.packs:
            visible.extend(get_pack_used_tiles(pack))
            
    # 3. 所有人的舍牌
    for p in all_players:
        visible.extend([normalize_tile(t) for t in p.discards])
        
    return visible

def calculate_score(shanten: int, max_fan: int, ukeire: int, is_8fan: bool) -> float:
    """评分公式：向听数 > 8番确定性 > 进张数 > 番数上限"""
    # 基础分：向听数越小越好 (0向听=10000分, 1向听=9000分...)
    base = (10 - shanten) * 10000
    # 8番加成：如果能确定8番，给巨大加成，防止AI推荐屁胡
    fan_bonus = 5000 if is_8fan else (max_fan * 20)
    return base + fan_bonus + ukeire

# --- API 路由 ---

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/recommend_discard")
async def recommend_discard(ctx: MatchContext):
    """
    我方回合：计算打出哪张牌最优
    """
    try:
        hand_tiles = sorted([normalize_tile(t) for t in ctx.me.hand])
        current_packs = parse_py_packs(ctx.me.packs)
        visible_tiles = get_total_visible_tiles(ctx)
        
        # 校验：手牌 + 副露 * 3 = 14 (或 14+ 如果有杠? 不，输入应当是摸牌后的状态)
        # 标准：14张牌（含刚摸的一张）
        # 如果是暗杠后摸牌，可能更多，暂且按标准处理
        
        recommendations = []
        unique_discards = sorted(list(set(hand_tiles)))

        for discard in unique_discards:
            # 模拟打出这张牌
            temp_hand = list(hand_tiles)
            temp_hand.remove(discard)
            temp_hand_tuple = tuple(sorted(temp_hand))
            
            try:
                # 1. 计算打出后状态的向听数
                shanten = MahjongGB.MahjongShanten(current_packs, temp_hand_tuple)
                
                total_ukeire = 0
                max_fan = 0
                potential_8fan = False
                
                # 2. 只有在听牌或一向听时才深度计算进张
                if shanten >= 0: # 实际上 shanten 总是 >= -1
                    for t in ALL_TILES:
                        # 假设摸到了 t
                        test_hand_tuple = tuple(sorted(list(temp_hand_tuple) + [t]))
                        
                        try:
                            new_shanten = MahjongGB.MahjongShanten(current_packs, test_hand_tuple)
                            
                            if new_shanten < shanten:
                                # 牌山剩余量
                                remaining = 4 - visible_tiles.count(t) 
                                # 修正：这里 visible_tiles 包含了原始 hand，
                                # 但此时我们假设 hand 里的 discard 已经被打出去了，t 是新摸的。
                                # 简单起见，visible_tiles 统计包含了所有手牌，
                                # 当我们计算 remaining 时，应该基于 (全局可见 - 我的手牌 + 假设的新手牌)
                                # 为了修正这个问题，我们在 get_total_visible_tiles 里已经加了 hand。
                                # 所以 remaining = 4 - count(t) 是准确的（因为 t 也在 hand 里被算了一次，如果 t 是手牌里的）
                                # 等等，如果 t 是我们要摸的牌，而它已经在 visible (手牌) 里了，
                                # 这里的逻辑是：visible_tiles 包含了当前这一刻的所有牌。
                                # 如果我们要摸 t，那么 t 必须是牌山里剩下的。
                                if remaining > 0:
                                    total_ukeire += remaining
                                    
                                    # 3. 算番潜力
                                    if new_shanten == -1: # 胡牌
                                        try:
                                            # 注意：FanCalculator 需要完整的上下文
                                            res = MahjongGB.MahjongFanCalculator(
                                                current_packs, temp_hand_tuple, t, 0, 
                                                True, # isSelfDrawn (自摸)
                                                False, False, False, 
                                                ctx.seat_wind, ctx.prevalent_wind
                                            )
                                            fan = sum(f[0] for f in res)
                                            if fan >= 8: potential_8fan = True
                                            if fan > max_fan: max_fan = fan
                                        except: pass
                        except: continue

                score = calculate_score(shanten, max_fan, total_ukeire, potential_8fan)
                recommendations.append({
                    "discard": discard,
                    "shanten": shanten,
                    "ukeire_count": total_ukeire,
                    "max_fan": max_fan,
                    "is_8fan_safe": potential_8fan,
                    "score": score
                })
            except Exception as e:
                logger.error(f"Error calculating discard {discard}: {e}")
                continue

        recommendations.sort(key=lambda x: x["score"], reverse=True)
        return {"recommendations": recommendations}

    except Exception as e:
        logger.error(f"Recommend error: {e}")
        return {"error": str(e)}

@app.post("/api/analyze_reaction")
async def analyze_reaction(req: ReactionRequest):
    """
    对手回合：对手打出 target_tile，分析我是否应该 吃/碰/杠/胡
    source_seat: 1(上家), 2(对家), 3(下家)
    """
    try:
        ctx = req.context
        target = normalize_tile(req.target_tile)
        hand_tiles = sorted([normalize_tile(t) for t in ctx.me.hand])
        current_packs = parse_py_packs(ctx.me.packs)
        
        # 结果列表
        actions = []
        
        # 1. 检查胡 (Win)
        # 构造胡牌形态：当前手牌 + 目标牌
        try:
            # 注意：点炮胡 isSelfDrawn=False
            res = MahjongGB.MahjongFanCalculator(
                current_packs, tuple(hand_tiles), target, 0,
                False, # 点炮
                False, False, False,
                ctx.seat_wind, ctx.prevalent_wind
            )
            fan = sum(f[0] for f in res)
            if fan >= 8:
                actions.append({
                    "type": "HU",
                    "tile": target,
                    "fan": fan,
                    "description": f"胡牌 {fan}番",
                    "score": 100000 + fan # 胡牌优先级最高
                })
        except: pass # 没胡
        
        # 2. 检查碰 (PENG)
        if hand_tiles.count(target) >= 2:
            # 模拟碰牌后的手牌
            # 移除两张手牌，增加一组副露
            temp_hand = list(hand_tiles)
            temp_hand.remove(target)
            temp_hand.remove(target)
            
            new_pack = ("PENG", target, req.source_seat)
            new_packs_tuple = current_packs + (new_pack,)
            
            # 计算碰完之后（无论打哪张）的最佳向听数
            # 碰完后轮到我打牌，手牌数应该是 14 - 3(pack) - 1(discard) = 剩余手牌
            # 这里简单计算：碰完后，我们手牌变成了 temp_hand (比原来少2张)
            # 此时需要打出一张。我们看打出哪张后向听数最好。
            
            min_shanten = 99
            best_discard = None
            
            unique_discards = sorted(list(set(temp_hand)))
            for discard in unique_discards:
                check_hand = list(temp_hand)
                check_hand.remove(discard)
                try:
                    s = MahjongGB.MahjongShanten(new_packs_tuple, tuple(sorted(check_hand)))
                    if s < min_shanten:
                        min_shanten = s
                        best_discard = discard
                except: pass
            
            actions.append({
                "type": "PENG",
                "tile": target,
                "shanten_after": min_shanten,
                "discard_suggestion": best_discard,
                "score": (10 - min_shanten) * 1000
            })
            
        # 3. 检查杠 (GANG) - 明杠
        if hand_tiles.count(target) == 3:
            # 杠完后摸牌，这里难以模拟摸到的牌，主要看杠后的向听数（一般不变或变差，但为了番数）
            # 简单评估：杠后手牌少3张，多一组杠
            # 明杠不改变轮次，杠后摸牌。
            # 这里简化：只提示有杠的机会
            actions.append({
                "type": "GANG",
                "tile": target,
                "score": 5000 # 杠通常值得考虑
            })
            
        # 4. 检查吃 (CHI) - 仅限上家 (source_seat == 1)
        if req.source_seat == 1: # 左边是上家，PyMahjongGB定义 1=Left/Upper
            # 目标牌是 T，找 T-2, T-1 和 T-1, T+1 和 T+1, T+2
            # 需将 target 转化为数字进行计算，略繁琐，这里用简单字符逻辑
            # 假设 target 是 W4
            # 组合1: W2, W3 (吃 W4) -> 中间牌 W3 (CHI, W3, 1)
            # 组合2: W3, W5 (吃 W4) -> 中间牌 W4 (CHI, W4, 1)
            # 组合3: W5, W6 (吃 W4) -> 中间牌 W5 (CHI, W5, 1)
            
            t_type = target[0] # W, T, B
            if t_type in ['W', 'T', 'B'] and target[1].isdigit():
                num = int(target[1])
                
                # 辅助：检查手牌是否有某张牌
                def has(n): return f"{t_type}{n}" in hand_tiles
                
                # Case A: (n-2, n-1) + n
                if has(num-2) and has(num-1):
                    # 吃完后，手牌移除 n-2, n-1
                    # 副露为 (CHI, n-1, 1) -- PyMahjongGB中CHI用中间张表示
                    # 等等，如果吃的是 W4，用 W2,W3吃，顺子是 W2,W3,W4，中间张是 W3
                    middle = f"{t_type}{num-1}"
                    actions.append({"type": "CHI", "combo": [f"{t_type}{num-2}", f"{t_type}{num-1}"], "middle": middle, "score": 2000})

                # Case B: (n-1, n+1) + n
                if has(num-1) and has(num+1):
                    # 顺子 n-1, n, n+1，中间张 n
                    middle = f"{t_type}{num}"
                    actions.append({"type": "CHI", "combo": [f"{t_type}{num-1}", f"{t_type}{num+1}"], "middle": middle, "score": 2000})
                    
                # Case C: (n+1, n+2) + n
                if has(num+1) and has(num+2):
                    # 顺子 n, n+1, n+2，中间张 n+1
                    middle = f"{t_type}{num+1}"
                    actions.append({"type": "CHI", "combo": [f"{t_type}{num+1}", f"{t_type}{num+2}"], "middle": middle, "score": 2000})

        # 对 CHI 动作进行进一步评分 (Shanten check)
        for act in actions:
            if act["type"] == "CHI":
                # 模拟吃
                temp_hand = list(hand_tiles)
                for card in act["combo"]:
                    temp_hand.remove(card)
                
                # 吃完后打出一张
                new_pack = ("CHI", act["middle"], 1) # 吃只能是上家
                new_packs_tuple = current_packs + (new_pack,)
                
                min_s = 99
                for d in set(temp_hand):
                    chk = list(temp_hand); chk.remove(d)
                    try:
                        s = MahjongGB.MahjongShanten(new_packs_tuple, tuple(sorted(chk)))
                        if s < min_s: min_s = s
                    except: pass
                
                act["shanten_after"] = min_s
                act["score"] = (10 - min_s) * 1000

        # 5. 默认动作：PASS (过)
        # 过的得分取决于如果不吃碰，摸一张牌后的期望。
        # 这里简单给个基准分，如果吃碰导致向听数变差，分自然会低
        # 假设当前向听数是 S，摸牌平均能改善一点点
        # 这里难以精确计算 PASS 的分数，暂时不返回 PASS，前端默认有 PASS 按钮
        
        actions.sort(key=lambda x: x["score"], reverse=True)
        return {"actions": actions}
        
    except Exception as e:
        logger.error(f"Reaction error: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)