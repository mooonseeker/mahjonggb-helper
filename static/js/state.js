import { PLAYER_KEYS } from './constants.js';

// Initial State
const initialCtx = { 
    prevalent_wind: 0, 
    seat_wind: 0, 
    me: { hand: [], discards: [], packs: [] }, 
    shimo: { discards: [], packs: [] }, 
    duimen: { discards: [], packs: [] }, 
    shang: { discards: [], packs: [] } 
};

// State Container
export const state = {
    ctx: JSON.parse(JSON.stringify(initialCtx)),
    turn: 0, // 0: me, 1: shang, 2: duimen, 3: shimo
    history: [],
    lastDiscard: null, // { player: 'me', tile: 'w1' }
    gamePhase: 'setup',
    meldState: { target: null, type: null, combo: [] }
};

// Actions
export function saveHistory() { 
    state.history.push({ 
        ctx: JSON.parse(JSON.stringify(state.ctx)), 
        turn: state.turn,
        lastDiscard: state.lastDiscard ? {...state.lastDiscard} : null
    }); 
    if (state.history.length > 30) state.history.shift(); 
}

export function undo() { 
    if (state.history.length === 0) return false;
    const s = state.history.pop(); 
    state.ctx = s.ctx; 
    state.turn = s.turn;
    state.lastDiscard = s.lastDiscard; 
    return true;
}

export function resetState() {
    state.ctx = JSON.parse(JSON.stringify(initialCtx));
    state.turn = 0;
    state.history = [];
    state.lastDiscard = null;
    state.gamePhase = 'setup';
    state.meldState = { target: null, type: null, combo: [] };
}

export function setGamePhase(phase) {
    state.gamePhase = phase;
}

export function setLastDiscard(playerKey, tile) {
    state.lastDiscard = { player: playerKey, tile: tile };
}

export function setMeldTarget(target) {
    state.meldState.target = target;
}

export function setMeldType(type) {
    state.meldState.type = type;
}

export function updateMeldState(updates) {
    Object.assign(state.meldState, updates);
}

export function setTurn(turn) {
    state.turn = turn;
}

export function togglePrevalent() {
    state.ctx.prevalent_wind = (state.ctx.prevalent_wind + 1) % 4;
}

export function toggleSeat() {
    state.ctx.seat_wind = (state.ctx.seat_wind + 1) % 4;
}
