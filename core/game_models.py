from pydantic import BaseModel
from typing import List, Optional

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
    max_fan: float
    is_8fan_safe: bool
    score: float
    fan_details: List[FanDetail] = []

class PlayerState(BaseModel):
    discards: List[str] = []
    packs: List[Pack] = []

class MyState(PlayerState):
    hand: List[str]

class MatchContext(BaseModel):
    prevalent_wind: int = 0 # 圈风: 0东, 1南, 2西, 3北
    seat_wind: int = 0      # 门风: 0东, 1南, 2西, 3北
    
    me: MyState
    shimo: PlayerState = PlayerState() # 下家
    duimen: PlayerState = PlayerState() # 对家
    shang: PlayerState = PlayerState() # 上家

class ReactionRequest(BaseModel):
    context: MatchContext
    target_tile: str
    source_seat: int # 1:上家(Left), 2:对家(Opposite), 3:下家(Right)
