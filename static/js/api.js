// API Wrapper functions

function cleanCtx(ctx) {
    const { turn, ...rest } = ctx;
    return rest;
}

export async function fetchDiscardRecommendation(ctx) {
    try {
        const res = await fetch('/api/recommend_discard', { 
            method: 'POST', 
            headers: {'Content-Type': 'application/json'}, 
            body: JSON.stringify(cleanCtx(ctx)) 
        });
        return await res.json();
    } catch (e) {
        console.error("API Error [recommend_discard]:", e);
        return { error: e.message };
    }
}

export async function fetchReactionAnalysis(ctx, targetTile, sourceSeat) {
    try {
        const res = await fetch('/api/analyze_reaction', { 
            method: 'POST', 
            headers: {'Content-Type': 'application/json'}, 
            body: JSON.stringify({ context: cleanCtx(ctx), target_tile: targetTile, source_seat: sourceSeat }) 
        });
        return await res.json();
    } catch (e) {
        console.error("API Error [analyze_reaction]:", e);
        return { error: e.message };
    }
}

export async function fetchSelfActionAnalysis(ctx) {
    try {
        const res = await fetch('/api/analyze_self_action', { 
            method: 'POST', 
            headers: {'Content-Type': 'application/json'}, 
            body: JSON.stringify(cleanCtx(ctx)) 
        });
        return await res.json();
    } catch (e) {
        console.error("API Error [analyze_self_action]:", e);
        return { error: e.message };
    }
}
