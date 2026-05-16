"""
Dynamic Weight Balancing Engine

When new elements are added to a scene (e.g., "holding a giant glowing sword"),
AI models often forget character facial features because attention shifts to the new element.
This engine automatically boosts facial/identity feature weights to compensate.
"""

from dataclasses import dataclass


@dataclass
class WeightAdjustment:
    """Represents a weight adjustment recommendation."""
    trait_name: str
    original_weight: float
    adjusted_weight: float
    reason: str


CATEGORY_PRIORITY = {
    "facial": 1.0,
    "identity": 0.9,
    "body": 0.7,
    "hair": 0.8,
    "clothing": 0.5,
    "accessory": 0.4,
    "pose": 0.3,
    "environment": 0.2,
}

HIGH_ATTENTION_KEYWORDS = [
    "giant", "glowing", "huge", "massive", "bright", "neon",
    "fire", "lightning", "explosion", "wings", "dragon",
    "sword", "weapon", "magic", "aura", "ethereal",
    "flying", "floating", "cosmic", "divine", "demonic",
]


class DynamicWeightBalancer:
    """
    Automatically adjusts trait weights to maintain character consistency
    when high-attention elements are added to the scene.
    """

    def __init__(
        self,
        facial_boost_factor: float = 0.3,
        identity_boost_factor: float = 0.25,
        max_weight: float = 1.8,
        min_weight: float = 0.5,
    ):
        self.facial_boost_factor = facial_boost_factor
        self.identity_boost_factor = identity_boost_factor
        self.max_weight = max_weight
        self.min_weight = min_weight

    def estimate_attention_load(self, additions: list[dict]) -> float:
        """
        Estimate how much attention the new elements will consume.
        Returns a value 0.0-1.0 representing attention pressure.
        """
        total_load = 0.0

        for addition in additions:
            value = addition.get("value", "").lower()
            weight = addition.get("weight", 1.0)

            keyword_count = sum(1 for kw in HIGH_ATTENTION_KEYWORDS if kw in value)
            keyword_factor = min(keyword_count * 0.15, 0.6)

            weight_factor = max(0, (weight - 1.0) * 0.3)

            word_count = len(value.split())
            length_factor = min(word_count * 0.05, 0.3)

            total_load += keyword_factor + weight_factor + length_factor

        return min(total_load, 1.0)

    def calculate_boost(
        self,
        category: str,
        attention_load: float,
    ) -> float:
        """Calculate the weight boost needed for a given category."""
        priority = CATEGORY_PRIORITY.get(category, 0.3)

        if category in ("facial", "identity", "hair"):
            boost = attention_load * self.facial_boost_factor * (1 + priority)
        else:
            boost = attention_load * self.identity_boost_factor * priority

        return boost

    def balance_weights(
        self,
        existing_traits: list[dict],
        new_additions: list[dict],
    ) -> list[WeightAdjustment]:
        """
        Given existing character traits and new scene additions,
        calculate weight adjustments to maintain character consistency.

        Args:
            existing_traits: List of dicts with keys: name, value, weight, category
            new_additions: List of dicts with keys: value, weight (new scene elements)

        Returns:
            List of WeightAdjustment recommendations
        """
        attention_load = self.estimate_attention_load(new_additions)

        if attention_load < 0.05:
            return []

        adjustments: list[WeightAdjustment] = []

        for trait in existing_traits:
            category = trait.get("category", "")
            original_weight = trait.get("weight", 1.0)

            boost = self.calculate_boost(category, attention_load)

            if boost < 0.01:
                continue

            new_weight = min(original_weight + boost, self.max_weight)
            new_weight = max(new_weight, self.min_weight)

            if abs(new_weight - original_weight) > 0.01:
                adjustments.append(WeightAdjustment(
                    trait_name=trait.get("name", "unknown"),
                    original_weight=original_weight,
                    adjusted_weight=round(new_weight, 2),
                    reason=f"Boosted {category} trait by {boost:.2f} "
                           f"(attention_load={attention_load:.2f})",
                ))

        return adjustments

    def apply_adjustments(
        self,
        traits: list[dict],
        adjustments: list[WeightAdjustment],
    ) -> list[dict]:
        """Apply weight adjustments to a list of traits."""
        adjustment_map = {adj.trait_name: adj.adjusted_weight for adj in adjustments}
        result = []

        for trait in traits:
            updated = dict(trait)
            name = trait.get("name", "")
            if name in adjustment_map:
                updated["weight"] = adjustment_map[name]
            result.append(updated)

        return result

    def get_balance_report(
        self,
        existing_traits: list[dict],
        new_additions: list[dict],
    ) -> dict:
        """Generate a full balance report for the UI."""
        attention_load = self.estimate_attention_load(new_additions)
        adjustments = self.balance_weights(existing_traits, new_additions)
        balanced_traits = self.apply_adjustments(existing_traits, adjustments)

        return {
            "attention_load": round(attention_load, 3),
            "adjustments": [
                {
                    "trait_name": a.trait_name,
                    "original_weight": a.original_weight,
                    "adjusted_weight": a.adjusted_weight,
                    "reason": a.reason,
                }
                for a in adjustments
            ],
            "balanced_traits": balanced_traits,
            "summary": (
                f"Attention load: {attention_load:.1%}. "
                f"Adjusted {len(adjustments)} trait weights."
            ),
        }
