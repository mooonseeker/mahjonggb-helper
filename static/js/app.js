import {
  state,
  saveHistory,
  undo as undoState,
  resetState,
  setGamePhase,
  setLastDiscard,
  setMeldTarget as stateSetMeldTarget,
  setMeldType as stateSetMeldType,
  updateMeldState,
  setTurn as stateSetTurn,
  togglePrevalent as stateTogglePrevalent,
  toggleSeat as stateToggleSeat,
  exportState,
  importState,
  persist,
} from "./state.js";
import * as UI from "./ui.js";
import * as API from "./api.js";
import { PLAYER_KEYS } from "./constants.js";

// Processing lock to prevent double clicks during async reaction check
let processingTurn = false;

// --- Core Logic ---

function nextTurn() {
  const current =
    typeof state.turn === "number" ? state.turn : parseInt(state.turn);
  console.log(`[nextTurn] Switching turn from ${current}`);

  // 逆时针跳转: 0(我) -> 3(下家) -> 2(对家) -> 1(上家) -> 0(我)
  let next = 0;
  if (current === 0) next = 3;
  else if (current === 3) next = 2;
  else if (current === 2) next = 1;
  else next = 0;

  state.turn = next;
  console.log(`[nextTurn] New turn: ${state.turn}`);

  persist();

  // Always clear recommendations when turn advances
  UI.clearRecommendations();
  UI.renderTable();
}

async function getDiscardRecommendation() {
  UI.updateAIStatus("Thinking", "AI 思考中...");
  try {
    const data = await API.fetchDiscardRecommendation(state.ctx);
    if (data.recommendations) {
      UI.renderRecommendations(data.recommendations);
      UI.updateAIStatus("Ready", "AI 建议就绪");
    } else {
      UI.updateAIStatus("Error", "AI 服务错误");
    }
  } catch (e) {
    console.error("AI Error:", e);
    UI.updateAIStatus("Error", "请求失败");
  }
}

async function checkReaction(tile, source) {
  let shouldAdvance = false;
  try {
    // 恢复直接透传 source (1:上, 2:对, 3:下)
    const data = await API.fetchReactionAnalysis(state.ctx, tile, source);
    if (data.actions && data.actions.length > 0) {
      // 过滤掉仅有 PASS 的情况
      const hasRealAction = data.actions.some((a) => a.type !== "PASS");
      if (hasRealAction) {
        UI.renderReactionSidebar(data.actions, tile, source);
        UI.updateAIStatus("Thinking", "请选择行动");
      } else {
        shouldAdvance = true;
      }
    } else {
      shouldAdvance = true;
    }
  } catch (e) {
    console.error("Reaction Check Error:", e);
    shouldAdvance = true;
  } finally {
    processingTurn = false;
  }

  if (shouldAdvance) {
    nextTurn();
  }
}

async function checkSelfAction() {
  const data = await API.fetchSelfActionAnalysis(state.ctx);
  if (data.actions && data.actions.length > 0) {
    UI.renderReactionSidebar(data.actions, null, 0);
  }
}

function closeModals() {
  document.getElementById("modal-overlay").classList.add("hidden");
  document.getElementById("modal-reaction").classList.add("hidden");
  document.getElementById("modal-meld").classList.add("hidden");
}

// --- Interaction Handlers (Exported to Window) ---

window.handlePickerClick = function (id) {
  const tileId = id.toLowerCase();
  if (state.gamePhase === "setup") {
    if (state.ctx.me.hand.length < 13) {
      state.ctx.me.hand.push(tileId);
      state.ctx.me.hand.sort();
    }
    if (state.ctx.me.hand.length === 13) {
      // 根据门风确定庄家位置
      // 0(东)->0(我), 1(南)->1(上家), 2(西)->2(对家), 3(北)->3(下家)
      stateSetTurn(state.ctx.seat_wind);
      setGamePhase("playing");
    }
  } else {
    if (state.turn !== 0) {
      if (processingTurn) return; // prevent double clicks during async reaction check
      processingTurn = true;
      saveHistory();
      const pKey = PLAYER_KEYS[state.turn];
      state.ctx[pKey].discards.push(tileId);
      setLastDiscard(pKey, tileId);
      checkReaction(tileId, state.turn);
    } else {
      if (state.ctx.me.hand.length % 3 === 1) {
        saveHistory();
        state.ctx.me.hand.push(tileId);
        state.ctx.me.hand.sort();
        UI.updateAIStatus("Thinking");
        checkSelfAction();
        getDiscardRecommendation();
      } else {
        alert("请先出牌");
      }
    }
  }
  UI.renderTable();
};

window.discardTile = function (tile) {
  if (processingTurn) return;
  if (state.turn !== 0) return alert("现在不是你的回合");
  if (state.ctx.me.hand.length % 3 !== 2) return alert("请先摸牌");

  processingTurn = true;
  try {
    saveHistory();
    const target = tile.toLowerCase();
    const idx = state.ctx.me.hand.findIndex((t) => t.toLowerCase() === target);
    if (idx > -1) {
      state.ctx.me.hand.splice(idx, 1);
    }

    state.ctx.me.discards.push(target);
    setLastDiscard("me", target);
    state.ctx.me.hand.sort();

    nextTurn();
  } finally {
    processingTurn = false;
  }
};

window.executeAction = function (act, tile, source) {
  if (processingTurn) return;
  processingTurn = true;
  try {
    saveHistory();
    const removeTiles = (list) => {
      list.forEach((tileStr) => {
        const idx = state.ctx.me.hand.findIndex(
          (t) => t.toLowerCase() === tileStr.toLowerCase(),
        );
        if (idx !== -1) state.ctx.me.hand.splice(idx, 1);
      });
    };

    if (act.type === "PENG") {
      removeTiles([tile, tile]);
      state.ctx.me.packs.push({
        type: "PENG",
        tile: tile.toLowerCase(),
        offer: source,
      });
      stateSetTurn(0);
      setGamePhase("playing");
    } else if (act.type === "CHI") {
      const targetTileLower = tile.toLowerCase();
      const comboClone = [...act.combo];
      const matchIdx = comboClone.findIndex(
        (t) => t.toLowerCase() === targetTileLower,
      );
      if (matchIdx !== -1) {
        comboClone.splice(matchIdx, 1);
      }
      removeTiles(comboClone);
      state.ctx.me.packs.push({
        type: "CHI",
        tile: act.middle.toLowerCase(),
        offer: 1,
      });
      stateSetTurn(0);
      setGamePhase("playing");
    } else if (act.type === "GANG") {
      removeTiles([tile, tile, tile]);
      state.ctx.me.packs.push({
        type: "GANG",
        tile: tile.toLowerCase(),
        offer: source,
      });
      stateSetTurn(0);
      setGamePhase("playing");
    } else if (act.type === "ANGANG") {
      removeTiles([act.tile, act.tile, act.tile, act.tile]);
      state.ctx.me.packs.push({
        type: "ANGANG",
        tile: act.tile.toLowerCase(),
        offer: 0,
      });
      stateSetTurn(0);
      setGamePhase("playing");
    } else if (act.type === "JIA-GANG") {
      removeTiles([act.tile]);
      const target = act.tile.toLowerCase();
      const pIdx = state.ctx.me.packs.findIndex(
        (p) => p.type === "PENG" && p.tile.toLowerCase() === target,
      );
      if (pIdx !== -1) state.ctx.me.packs[pIdx].type = "GANG";
      stateSetTurn(0);
      setGamePhase("playing");
    } else if (act.type === "HU") {
      alert("胡牌！" + (act.fan || "") + "番");
    }

    if (["CHI", "PENG", "GANG"].includes(act.type) && source && source !== 0) {
      const pKey = PLAYER_KEYS[source];
      if (state.ctx[pKey].discards.length > 0) state.ctx[pKey].discards.pop();
    }

    state.ctx.me.hand.sort();
    closeModals();
    UI.clearRecommendations();
    UI.renderTable();

    // Force recommendation refresh if it's now our turn (which it is after most player actions)
    const turnNum = parseInt(state.turn);
    if (turnNum === 0) {
      setTimeout(() => {
        checkSelfAction();
        getDiscardRecommendation();
      }, 100);
    }
  } finally {
    processingTurn = false;
  }
};

window.ignoreReaction = function () {
  if (processingTurn) return;
  processingTurn = true;
  try {
    closeModals();
    UI.clearRecommendations();
    nextTurn();
  } finally {
    processingTurn = false;
  }
};

window.undo = function () {
  if (undoState()) {
    UI.clearRecommendations();
    UI.renderTable();
    if (state.turn === 0 && state.ctx.me.hand.length % 3 === 2) {
      getDiscardRecommendation();
    }
  } else {
    alert("无可撤销");
  }
};

window.resetAll = function () {
  if (confirm("确定重置对局？")) {
    resetState();
    location.reload();
  }
};

window.togglePrevalent = function () {
  stateTogglePrevalent();
  UI.renderTable();
};

window.toggleSeat = function () {
  stateToggleSeat();
  UI.renderTable();
};

window.setTurn = function (t) {
  saveHistory();
  stateSetTurn(t);
  UI.clearRecommendations();
  UI.renderTable();
  if (t === 0) {
    if (state.ctx.me.hand.length % 3 === 2) {
      getDiscardRecommendation();
    }
  }
};

window.exportStateJson = function () {
  const json = exportState();
  navigator.clipboard.writeText(json).then(() => {
    alert("战局数据已复制到剪贴板");
  });
};

window.importStateJson = function () {
  const json = prompt("请粘贴战局 JSON 数据:");
  if (json && importState(json)) {
    location.reload();
  } else if (json) {
    alert("导入失败，请检查数据格式");
  }
};

window.showMeldModal = function () {
  document.getElementById("modal-overlay").classList.remove("hidden");
  document.getElementById("modal-meld").classList.remove("hidden");
  updateMeldState({ target: null, type: null, combo: [] });
  UI.updateMeldUI();
};

window.setMeldTarget = function (t) {
  stateSetMeldTarget(t);
  UI.updateMeldUI();
};

window.setMeldType = function (type) {
  stateSetMeldType(type);
  UI.updateMeldUI();
};

window.confirmMeld = function () {
  if (!state.meldState.target || !state.meldState.type)
    return alert("请选择目标和类型");

  let tile = "";

  if (state.meldState.type === "ANGANG") {
    const t = prompt("请输入暗杠牌代码 (如 w1):");
    if (!t) return;
    state.ctx[PLAYER_KEYS[state.meldState.target]].packs.push({
      type: "ANGANG",
      tile: t.toLowerCase(),
      offer: 0,
    });
  } else {
    if (!state.lastDiscard) return alert("无弃牌可鸣");
    tile = state.lastDiscard.tile.toLowerCase();

    const srcKey = state.lastDiscard.player;
    if (state.ctx[srcKey].discards.length > 0) state.ctx[srcKey].discards.pop();

    state.ctx[PLAYER_KEYS[state.meldState.target]].packs.push({
      type: state.meldState.type,
      tile: tile,
      offer: 1,
    });
    stateSetTurn(state.meldState.target);
  }

  closeModals();
  UI.renderTable();
};

window.closeModals = closeModals;

window.onload = function () {
  UI.initPicker();
  UI.renderTable();
  if (state.turn === 0 && state.ctx.me.hand.length % 3 === 2) {
    getDiscardRecommendation();
  }
};
