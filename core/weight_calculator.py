from dataclasses import dataclass

@dataclass
class Weights:
    efficiency: float
    expected_score: float
    safety: float

class DynamicWeightCalculator:
    """Calculates dynamic weights based on game state."""
    
    def calculate(self, progress: float, shanten: int, threat: float = 0.0, score_feasible: float = 1.0) -> Weights:
        """
        Calculate dynamic weights based on the current game state.
        
        Args:
            progress: 0.0 (start) to 1.0 (end) based on remaining tiles.
            shanten: Current shanten count (0 for Tenpai).
            threat: Estimated opponent threat (0.0 to 1.0).
            score_feasible: Probability/feasibility of reaching 8 fan (0.0 to 1.0).
        """
        # === 1. Base weights by game progress ===
        if progress < 0.3:  # Early game
            w_eff, w_score, w_safe = 0.6, 0.3, 0.1
        elif progress < 0.7:  # Mid game
            w_eff, w_score, w_safe = 0.4, 0.4, 0.2
        else:  # Late game
            w_eff, w_score, w_safe = 0.2, 0.3, 0.5
        
        # === 2. Adjust by shanten ===
        if shanten <= 0:  # Tenpai or Hu: score matters most in MGB (to reach 8 fan)
            w_score += 0.2
            w_eff -= 0.2
        elif shanten >= 3:  # Far from tenpai: efficiency first
            w_eff += 0.15
            w_score -= 0.15
            
        # === 3. Adjust by opponent threat ===
        if threat > 0.7:  # High threat: prioritize safety
            safety_boost = 0.2 * threat
            w_safe += safety_boost
            w_eff -= safety_boost * 0.6
            w_score -= safety_boost * 0.4
            
        # === 4. Adjust by score feasibility (Critical for MGB) ===
        if score_feasible < 0.3:  # Hard to reach 8 fan
            # If we can't reach 8 fan, efficiency is useless, we MUST find a higher-score path
            w_score += 0.25
            w_eff -= 0.25
        elif score_feasible > 0.9: # Already have 8+ fan
            # Focus on efficiency to win fast
            w_eff += 0.1
            w_score -= 0.1

        # === 5. Special Scenarios (Overrides) ===
        # Very late game and not Tenpai: focus almost entirely on safety
        if progress > 0.9 and shanten > 0:
            w_safe += 0.4
            w_eff = max(0.05, w_eff - 0.3)
            w_score = max(0.05, w_score - 0.1)

        # Normalize to sum = 1.0
        total = max(0.001, w_eff + w_score + w_safe)
        return Weights(
            efficiency=max(0, w_eff / total),
            expected_score=max(0, w_score / total),
            safety=max(0, w_safe / total)
        )
