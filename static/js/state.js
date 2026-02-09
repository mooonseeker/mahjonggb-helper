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

const STORAGE_KEY = 'mahjong_helper_state';

function getInitialState() {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
        try {
            return JSON.parse(saved);
        } catch (e) {
            console.error("Failed to load state:", e);
        }
    }
    return {
        ctx: JSON.parse(JSON.stringify(initialCtx)),
        turn: 0,
        history: [],
        lastDiscard: null,
        gamePhase: 'setup',
        meldState: { target: null, type: null, combo: [] }
    };
}

// State Container
export const state = getInitialState();

export function persist() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
        ctx: state.ctx,
        turn: state.turn,
        lastDiscard: state.lastDiscard,
        gamePhase: state.gamePhase,
        // history 不持久化以节省空间，或者也可以选择持久化
        history: state.history 
    }));
}

// Actions
export function saveHistory() { 
    state.history.push({ 
        ctx: JSON.parse(JSON.stringify(state.ctx)), 
        turn: state.turn,
        lastDiscard: state.lastDiscard ? {...state.lastDiscard} : null
    }); 
    if (state.history.length > 30) state.history.shift(); 
    persist();
}

export function undo() { 
    if (state.history.length === 0) return false;
    const s = state.history.pop(); 
    state.ctx = s.ctx; 
    state.turn = s.turn;
    state.lastDiscard = s.lastDiscard; 
    persist();
    return true;
}

export function resetState() {
    state.ctx = JSON.parse(JSON.stringify(initialCtx));
    state.turn = 0;
    state.history = [];
    state.lastDiscard = null;
    state.gamePhase = 'setup';
    state.meldState = { target: null, type: null, combo: [] };
    persist();
}

export function setGamePhase(phase) {
    state.gamePhase = phase;
    persist();
}

export function setLastDiscard(playerKey, tile) {
    state.lastDiscard = { player: playerKey, tile: tile };
    persist();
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
    persist();
}

export function nextTurn() {
    // 逆时针轮转: Me(0) -> Shimo(3) -> Duimen(2) -> Shang(1) -> Me(0)
    const current = typeof state.turn === 'number' ? state.turn : parseInt(state.turn);
    
    let next = 0;
    if (current === 0) next = 3;
    else if (current === 3) next = 2;
    else if (current === 2) next = 1;
    else next = 0;
    
    state.turn = next;
    persist();
}

export function togglePrevalent() {
    state.ctx.prevalent_wind = (state.ctx.prevalent_wind + 1) % 4;
    persist();
}

export function toggleSeat() {
    state.ctx.seat_wind = (state.ctx.seat_wind + 1) % 4;
    persist();
}

export function exportState() {
    return JSON.stringify({
        ctx: state.ctx,
        turn: state.turn,
        lastDiscard: state.lastDiscard,
        gamePhase: state.gamePhase
    }, null, 2);
}

export function importState(jsonStr) {
    try {
        const data = JSON.parse(jsonStr);
        if (data.ctx) {
            state.ctx = data.ctx;
            state.turn = data.turn || 0;
            state.lastDiscard = data.lastDiscard || null;
            state.gamePhase = data.gamePhase || 'playing';
            state.history = []; // 导入后清除历史
            persist();
            return true;
        }
    } catch (e) {
        console.error("Import failed:", e);
    }
    return false;
}
