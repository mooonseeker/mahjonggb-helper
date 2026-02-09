import { STATIC_BASE, TILE_MAP, WIND_NAMES, PLAYER_NAMES, PLAYER_KEYS } from './constants.js';
import { state } from './state.js';

// --- Helper ---
export function getTileUrl(id) { 
    if (!id) return '';
    return STATIC_BASE + (TILE_MAP[id.toLowerCase()] || 'Blank.svg'); 
}

// --- Status Updates ---
export function updateAIStatus(status, text) { 
    const el = document.getElementById('ai-status'); 
    if (el) {
        el.className = `w-2 h-2 rounded-full ${status==='Thinking'?'bg-amber-500 animate-pulse':'bg-emerald-500'}`; 
    }
    const txt = document.getElementById('ai-status-text');
    if (txt && text) {
        txt.innerText = text;
    }
}

export function updateGuidance() {
    const el = document.getElementById('game-status');
    if (!el) return;

    if (state.gamePhase === 'setup') {
        el.innerText = `设定中: 选好手牌 (${state.ctx.me.hand.length}/13)`;
        el.className = "text-[12px] font-black tracking-widest text-amber-500 uppercase";
    } else {
        if (state.turn === 0) {
            if (state.ctx.me.hand.length % 3 === 2) {
                el.innerText = "请从手牌中选择一张切掉";
                el.className = "text-[12px] font-black tracking-widest text-emerald-400 uppercase animate-pulse";
            } else {
                el.innerText = "等待摸牌中...";
                el.className = "text-[12px] font-black tracking-widest text-blue-400 uppercase";
            }
        } else {
            el.innerText = `等待 ${PLAYER_NAMES[state.turn]} 出牌...`;
            el.className = "text-[12px] font-black tracking-widest text-gray-400 uppercase";
        }
    }
}

// --- Main Render ---
export function renderTable() {
    // 1. Winds
    const pWind = document.getElementById('val-prevalent');
    if(pWind) {
        pWind.innerText = WIND_NAMES[state.ctx.prevalent_wind];
        pWind.className = `text-3xl font-black ${state.ctx.prevalent_wind===0?'text-amber-500':'text-gray-300'}`;
    }
    const sWind = document.getElementById('val-seat');
    if(sWind) {
        sWind.innerText = WIND_NAMES[state.ctx.seat_wind];
        sWind.className = `text-3xl font-black ${state.ctx.seat_wind===0?'text-emerald-500':'text-gray-300'}`;
    }

    // 2. Player Labels & Pools
    PLAYER_KEYS.forEach((key, idx) => {
        const label = document.getElementById(`label-${idx}`);
        const pool = document.getElementById(`pool-${key}`);
        
        if (state.turn === idx && state.gamePhase !== 'setup') {
            if (label) label.classList.add('active');
            if (pool) pool.classList.add('active');
        } else {
            if (label) label.classList.remove('active');
            if (pool) pool.classList.remove('active');
        }
    });

    // 3. Render Pools & Packs
    PLAYER_KEYS.forEach((key) => {
        // Discards
        const pool = document.getElementById(`pool-${key}`);
        if (pool) {
            pool.innerHTML = state.ctx[key].discards.map(t => 
                `<div class="tile tile-small m-0"><img src="${getTileUrl(t)}"></div>`
            ).join('');
        }
        
        // Packs
        const packContainer = document.getElementById(key === 'me' ? 'my-packs' : `packs-${key}`);
        if (packContainer) {
            packContainer.innerHTML = state.ctx[key].packs.map(p => renderPack(p)).join('');
        }
    });

    // 4. Render My Hand
    const handContainer = document.getElementById('my-hand');
    if(handContainer) {
        handContainer.innerHTML = state.ctx.me.hand.map((t) => 
            `<div class="tile cursor-pointer hover:-translate-y-2 transition-transform" onclick="window.discardTile('${t}')">
                <img src="${getTileUrl(t)}">
            </div>`
        ).join('');
    }

    updateGuidance();
    updateMeldUI();
}

function renderPack(pack) {
    const img = (t) => `<div class="tile tile-small m-0"><img src="${getTileUrl(t)}"></div>`;
    let tiles = [];
    if (pack.type === 'CHI') {
        const t = pack.tile.toLowerCase();
        const n = parseInt(t[1]);
        const pre = t[0];
        tiles = [pre+(n-1), pre+n, pre+(n+1)];
    } else if (pack.type === 'PENG') {
        tiles = [pack.tile, pack.tile, pack.tile];
    } else if (pack.type === 'GANG' || pack.type === 'ANGANG') {
        tiles = [pack.tile, pack.tile, pack.tile, pack.tile];
    }
    
    return `<div class="flex gap-0.5 bg-black/10 p-1 rounded border border-white/5 mr-1">${tiles.map(img).join('')}</div>`;
}

// --- Sidebar / Modals ---
export function clearRecommendations() {
    const container = document.getElementById('rec-container');
    if (container) container.innerHTML = '';
}

export function renderRecommendations(recommendations) {
    const container = document.getElementById('rec-container');
    if(!container) return;
    container.innerHTML = '';

    recommendations.slice(0, 10).forEach((rec, idx) => {
        const el = document.createElement('div');
        el.className = `group p-3 rounded-2xl flex flex-col gap-2 border cursor-pointer transition-all ${idx===0 ? 'bg-amber-500/10 border-amber-500/50' : 'bg-white/5 border-white/5 hover:bg-white/10'}`;
        
        const fanDetailsHtml = rec.fan_details && rec.fan_details.length > 0 
            ? `<div class="hidden group-hover:block mt-2 pt-2 border-t border-white/10">
                ${rec.fan_details.map(f => `<div class="flex justify-between text-[10px] text-gray-400"><span>${f.name}</span><span>${f.fan}番</span></div>`).join('')}
               </div>`
            : '';

        el.innerHTML = `
            <div class="flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <div class="tile tile-small m-0"><img src="${getTileUrl(rec.discard)}"></div>
                    <div>
                        <div class="flex items-center gap-2">
                            <span class="text-xs font-black">打 ${rec.discard}</span>
                            <span class="shanten-badge ${rec.shanten===0?'bg-emerald-500':'bg-gray-600'}">${rec.shanten}向听</span>
                        </div>
                        <div class="text-[10px] text-gray-500 mt-1">进张: ${rec.ukeire_count} | 评分: ${Math.round(rec.score)}</div>
                    </div>
                </div>
                <div class="text-right">
                    <div class="text-xs font-black text-amber-500">${rec.max_fan}番</div>
                    ${rec.is_8fan_safe ? '<span class="text-[8px] bg-red-500/20 text-red-400 px-1 rounded">8番定</span>' : ''}
                </div>
            </div>
            ${fanDetailsHtml}
        `;
        el.onclick = () => window.discardTile(rec.discard);
        container.appendChild(el);
    });
}

export function renderReactionSidebar(actions, tile, source) {
    const container = document.getElementById('rec-container');
    if(!container) return;
    container.innerHTML = '';
    
    const infoDiv = document.createElement('div');
    infoDiv.className = "mb-2 px-1 flex justify-between items-center";
    infoDiv.innerHTML = `
        <span class="text-xs font-bold text-purple-400">⚡ 触发响应</span>
        <button onclick="window.ignoreReaction()" class="text-[10px] bg-white/10 hover:bg-white/20 px-2 py-1 rounded text-gray-400">跳过</button>
    `;
    container.appendChild(infoDiv);

    actions.forEach((act, idx) => {
        const el = document.createElement('div');
        el.className = `p-3 mb-2 rounded-2xl flex flex-col gap-2 border cursor-pointer transition-all ${idx===0 ? 'bg-purple-500/10 border-purple-500 shadow-lg' : 'bg-white/5 border-white/5 hover:bg-white/10'}`;
        
        let tilesHtml = '';
        const img = (t) => `<div class="tile tile-small shadow-none m-0 shrink-0"><img src="${getTileUrl(t)}"></div>`;
        
        if (act.type === 'CHI') {
            const t = act.middle.toLowerCase();
            const n = parseInt(t[1]);
            const pre = t[0];
            const combo = [pre+(n-1), pre+n, pre+(n+1)];
            tilesHtml = `<div class="flex gap-1">${combo.map(img).join('')}</div>`;
        } else if (act.type === 'PENG') {
            tilesHtml = `<div class="flex gap-1">${img(tile).repeat(3)}</div>`;
        } else if (act.type === 'GANG' || act.type === 'ANGANG') {
            tilesHtml = `<div class="flex gap-1">${img(tile || act.tile).repeat(4)}</div>`;
        } else if (act.type === 'JIA-GANG') {
            tilesHtml = `<div class="flex gap-1">${img(act.tile).repeat(4)}</div>`;
        } else if (act.type === 'HU') {
            tilesHtml = `<div class="flex gap-1">${img(tile || act.tile)}<span class="text-[10px] self-center ml-2 text-red-500 font-bold">${act.fan}番</span></div>`;
        }

        el.innerHTML = `
            <div class="flex items-center justify-between">
                <div class="flex items-center gap-2">
                    <div class="px-1.5 py-0.5 rounded text-[10px] font-black ${act.type==='HU'?'bg-red-500 text-white':'bg-purple-500 text-white'}">${act.type}</div>
                    <span class="text-xs font-bold">${act.description || ''}</span>
                </div>
                <div class="text-xs font-black text-amber-500">${Math.round(act.score)}</div>
            </div>
            ${tilesHtml ? `<div class="mt-1">${tilesHtml}</div>` : ''}
        `;
        // Pass the action object via a global temp storage or just serializing index is safer in vanilla JS
        // But here we can use a closure if we assign to element property
        el.onclick = () => window.executeAction(act, tile, source);
        container.appendChild(el);
    });
}

export function updateMeldUI() {
    [1,2,3].forEach(i => {
        const btn = document.getElementById(`meld-target-${i}`);
        if(btn) {
             if(state.meldState.target === i) btn.classList.add('active'); else btn.classList.remove('active');
        }
    });
    ['CHI','PENG','GANG','ANGANG'].forEach(t => {
        const btn = document.getElementById(`meld-type-${t}`);
        if(btn) {
            if(state.meldState.type === t) btn.classList.add('active'); else btn.classList.remove('active');
        }
    });
}

export function createPickerTile(id, container, showNum, num) {
    const el = document.createElement('div'); 
    el.className = 'tile tile-small'; 
    el.innerHTML = `<img src="${getTileUrl(id)}">`;
    el.onclick = () => window.handlePickerClick(id);
    
    const wrapper = document.createElement('div'); wrapper.className = 'tile-wrapper';
    wrapper.appendChild(el);
    
    if(showNum) { 
        const n = document.createElement('div'); 
        n.className = 'tile-num'; 
        n.innerText = num; 
        wrapper.appendChild(n); 
    }
    container.appendChild(wrapper);
}

export function initPicker() {
    const picker = document.getElementById('tile-picker'); 
    if(!picker) return;
    picker.innerHTML = '';
    const rows = [
        { type: 'w', label: '万', color: 'text-red-400' }, 
        { type: 'b', label: '筒', color: 'text-blue-400' }, 
        { type: 't', label: '条', color: 'text-emerald-400' }, 
        { type: 'z', label: '字', color: 'text-amber-400' }
    ];
    
    rows.forEach(row => {
        const rowEl = document.createElement('div'); rowEl.className = "flex items-center gap-2"; 
        rowEl.innerHTML = `<span class="text-[10px] font-black opacity-40 w-4 shrink-0 text-center ${row.color}">${row.label}</span>`;
        const listEl = document.createElement('div'); listEl.className = "flex flex-wrap gap-1";
        
        if (row.type === 'z') {
            ['f1','f2','f3','f4','j1','j2','j3'].forEach(id => createPickerTile(id, listEl, false));
        } else {
            for(let i=1; i<=9; i++) createPickerTile(row.type+i, listEl, true, i);
        }
        rowEl.appendChild(listEl); picker.appendChild(rowEl);
    });
}
