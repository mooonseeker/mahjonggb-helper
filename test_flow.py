import requests
import json

BASE_URL = "http://127.0.0.1:8000/api"

def test_recommend_discard():
    print("\n--- Testing Recommend Discard (My Turn) ---")
    
    # 场景：东风圈，我是东风位。
    # 手牌：14张，准备打一张。
    # 场况：下家打过 W1, W9。
    
    payload = {
        "prevalent_wind": 0,
        "seat_wind": 0,
        "me": {
            "hand": ["W1", "W2", "W3", "T5", "T6", "T7", "B8", "B8", "F1", "F1", "F1", "J1", "J1", "W9"], # W9 是废牌
            "discards": [],
            "packs": []
        },
        "shimo": { # 下家
            "discards": ["W1", "W9"],
            "packs": []
        }
    }
    
    try:
        resp = requests.post(f"{BASE_URL}/recommend_discard", json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if "recommendations" in data and len(data["recommendations"]) > 0:
                top = data["recommendations"][0]
                print(f"Top Recommendation: Discard {top['discard']}, Shanten: {top['shanten']}, Score: {top['score']}")
                # 预期推荐打 W9
            else:
                print("No recommendations returned.")
        else:
            print(f"Error: {resp.text}")
    except Exception as e:
        print(f"Request failed: {e}")

def test_analyze_reaction():
    print("\n--- Testing Analyze Reaction (Opponent Turn) ---")
    
    # 场景：上家打出 T4。
    # 我有 T2, T3，可以吃 T4 组成 T2-T4。
    
    payload = {
        "context": {
            "prevalent_wind": 0,
            "seat_wind": 0,
            "me": {
                "hand": ["T2", "T3", "W1", "W1", "W1", "B5", "B5", "B5", "F2", "F2", "F2", "J1", "J1"], # 13张
                "discards": [],
                "packs": []
            }
        },
        "target_tile": "T4",
        "source_seat": 1 # 上家
    }
    
    try:
        resp = requests.post(f"{BASE_URL}/analyze_reaction", json=payload)
        if resp.status_code == 200:
            data = resp.json()
            actions = data.get("actions", [])
            print(f"Actions found: {len(actions)}")
            for act in actions:
                print(f"Type: {act['type']}, Score: {act.get('score')}, Details: {act}")
            # 预期看到 CHI T2,T3
        else:
            print(f"Error: {resp.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    # 需要先启动服务器
    # 这里我们只打印 payload 供手动测试或确认结构，实际运行需要 uvicorn
    print("Run `uvicorn main:app` separately, then run this script.")
    test_recommend_discard()
    test_analyze_reaction()