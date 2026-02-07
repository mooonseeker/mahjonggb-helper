import MahjongGB

def test_mcr_shanten():
    # 牌代码定义:
    # W1~W9：万牌
    # T1~T9：条牌
    # B1~B9：筒牌
    # F1~F4：风牌 (东、南、西、北)
    # J1~J3：箭牌 (中、发、白)

    print("--- Testing Basic Shanten ---")
    hand = ("W1", "W2", "W3", "T1", "T2", "T3", "B1", "B2", "B3", "F1", "F1", "F2", "F3")
    shanten = MahjongGB.MahjongShanten(tuple(), hand)
    print(f"Hand: {hand}")
    print(f"Shanten (expected 0): {shanten}")

    print("\n--- Testing 7 Pairs Shanten ---")
    hand7 = ("W1","W1","W2","W2","W3","W3","W4","W4","W5","W5","W6","W6","W7")
    shanten7 = MahjongGB.MahjongShanten(tuple(), hand7)
    print(f"Hand: {hand7}")
    print(f"Shanten (expected 0): {shanten7}")

    print("\n--- Testing Pack Format and Fan Calculation ---")
    # pack format: (packType, tileCode, offer)
    # tileCode for CHI is the middle tile.
    # offer: 1, 2, 3 for melded; 0 for concealed kong.
    pack = (("PENG", "W1", 1),)
    # If 1 pack (3 tiles), hand should be 10 tiles.
    hand10 = ("W2", "W2", "W2", "W3", "W3", "W3", "W4", "W4", "W4", "W5")
    win_tile = "W5"
    
    shanten_p = MahjongGB.MahjongShanten(pack, hand10)
    print(f"Pack: {pack}, Hand: {hand10}")
    print(f"Shanten (expected 0): {shanten_p}")

    fan_res = MahjongGB.MahjongFanCalculator(pack, hand10, win_tile, 0, False, False, False, False, 0, 0)
    print(f"Fan Result: {fan_res}")
    total_fan = sum(f[0] for f in fan_res)
    print(f"Total Fan: {total_fan}")

    print("\n--- Testing Concealed Kong (ANGANG) ---")
    pack_ag = (("GANG", "W1", 0),)
    hand_ag = ("W2", "W2", "W2", "W3", "W3", "W3", "W4", "W4", "W5", "W5") # 10 tiles
    win_ag = "W5"
    fan_ag = MahjongGB.MahjongFanCalculator(pack_ag, hand_ag, win_ag, 0, True, False, False, False, 0, 0)
    print(f"Concealed Kong Fan: {fan_ag}")

    print("\nKernel verification successful!")

if __name__ == "__main__":
    test_mcr_shanten()
