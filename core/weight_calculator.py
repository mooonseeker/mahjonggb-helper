from dataclasses import dataclass

@dataclass
class Weights:
    efficiency: float
    expected_score: float
    safety: float

class DynamicWeightCalculator:
    """Calculates dynamic weights based on game state."""
    
    def calculate(self, progress: float, shanten: int, threat: float = 0.0) -> Weights:
        """
        progress: 0.0 (start) to 1.0 (end)
        shanten: current shanten count
        threat: estimated opponent threat 0.0 to 1.0
        """
        # Base weights by progress
        if progress < 0.3:  # Early game
            w_eff, w_score, w_safe = 0.6, 0.3, 0.1
        elif progress < 0.7:  # Mid game
            w_eff, w_score, w_safe = 0.4, 0.4, 0.2
        else:  # Late game
            w_eff, w_score, w_safe = 0.2, 0.2, 0.6

        # Adjust by shanten
        if shanten <= 1: # One-away or Tenpai
            w_score += 0.2
            w_eff -= 0.2
            
        # Adjust by threat
        if threat > 0.5:
            w_safe += threat * 0.3
            w_eff -= threat * 0.2
            w_score -= threat * 0.1

        # Normalize
        total = w_eff + w_score + w_safe
        return Weights(
            efficiency=w_eff / total,
            expected_score=w_score / total,
            safety=w_safe / total
        )
