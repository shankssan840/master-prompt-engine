"""
Seed Anchoring Engine

Maintains temporal consistency across generations by anchoring to the
original noise seed that produced the best result. Implements variational
seed techniques for controlled variation while maintaining identity.
"""

import random
import hashlib
from dataclasses import dataclass


@dataclass
class SeedVariation:
    """A seed variation with metadata about expected deviation."""
    seed: int
    variation_strength: float
    deviation_estimate: float
    method: str
    parent_seed: int


class SeedAnchorEngine:
    """
    Manages seed anchoring and variation for character consistency.
    
    The core concept: once a "golden seed" is found for a character,
    future generations can use controlled variations of this seed
    to maintain identity while allowing pose/expression changes.
    """

    MAX_SEED = 2**32 - 1

    def __init__(self, subseed_strength_default: float = 0.15):
        self.subseed_strength_default = subseed_strength_default

    def anchor_seed(self, seed: int, character_id: str) -> dict:
        """
        Register a seed as the anchor (golden seed) for a character.
        Returns metadata about the anchor.
        """
        seed_hash = hashlib.sha256(f"{seed}:{character_id}".encode()).hexdigest()[:16]

        return {
            "anchor_seed": seed,
            "character_id": character_id,
            "seed_hash": seed_hash,
            "subseed_strength": self.subseed_strength_default,
            "status": "anchored",
        }

    def generate_subseed(
        self,
        anchor_seed: int,
        variation_strength: float | None = None,
    ) -> SeedVariation:
        """
        Generate a subseed from the anchor with controlled variation.
        Lower strength = closer to anchor, higher = more variation.
        """
        strength = variation_strength or self.subseed_strength_default

        random.seed(anchor_seed + int(strength * 1000))
        subseed = random.randint(0, self.MAX_SEED)

        deviation = strength * 0.8

        return SeedVariation(
            seed=subseed,
            variation_strength=strength,
            deviation_estimate=round(deviation, 3),
            method="subseed",
            parent_seed=anchor_seed,
        )

    def generate_variational_series(
        self,
        anchor_seed: int,
        count: int = 5,
        strength_range: tuple[float, float] = (0.05, 0.35),
    ) -> list[SeedVariation]:
        """
        Generate a series of seed variations with gradually increasing deviation.
        Useful for exploring variations while maintaining character identity.
        """
        min_strength, max_strength = strength_range
        step = (max_strength - min_strength) / max(count - 1, 1)

        variations: list[SeedVariation] = []
        for i in range(count):
            strength = min_strength + (step * i)
            variation = self.generate_subseed(anchor_seed, strength)
            variations.append(variation)

        return variations

    def calculate_seed_distance(self, seed_a: int, seed_b: int) -> float:
        """
        Estimate visual distance between two seeds.
        This is a heuristic - actual visual distance depends on the model.
        Returns 0.0 (identical) to 1.0 (maximally different).
        """
        xor_diff = seed_a ^ seed_b
        bit_diff = bin(xor_diff).count("1")
        max_bits = 32
        return bit_diff / max_bits

    def find_optimal_subseed_strength(
        self,
        anchor_seed: int,
        target_deviation: float = 0.2,
        search_steps: int = 20,
    ) -> float:
        """
        Find the subseed strength that produces approximately the target deviation.
        """
        best_strength = self.subseed_strength_default
        best_diff = float("inf")

        for i in range(search_steps):
            test_strength = (i + 1) / search_steps
            variation = self.generate_subseed(anchor_seed, test_strength)

            diff = abs(variation.deviation_estimate - target_deviation)
            if diff < best_diff:
                best_diff = diff
                best_strength = test_strength

        return round(best_strength, 3)

    def get_generation_params(
        self,
        anchor_seed: int,
        variation_strength: float | None = None,
        use_subseed: bool = True,
    ) -> dict:
        """
        Get ready-to-use generation parameters for API calls.
        Compatible with A1111 and ComfyUI API formats.
        """
        if not use_subseed:
            return {
                "seed": anchor_seed,
                "subseed": -1,
                "subseed_strength": 0.0,
            }

        variation = self.generate_subseed(anchor_seed, variation_strength)

        return {
            "seed": anchor_seed,
            "subseed": variation.seed,
            "subseed_strength": variation.variation_strength,
            "deviation_estimate": variation.deviation_estimate,
        }

    def blend_seeds(
        self,
        seed_a: int,
        seed_b: int,
        blend_ratio: float = 0.5,
    ) -> dict:
        """
        Blend two seeds mathematically for character merging.
        blend_ratio: 0.0 = fully seed_a, 1.0 = fully seed_b
        """
        bits_a = format(seed_a, "032b")
        bits_b = format(seed_b, "032b")

        blended_bits = []
        random.seed(int(blend_ratio * 10000))
        for ba, bb in zip(bits_a, bits_b):
            if random.random() < blend_ratio:
                blended_bits.append(bb)
            else:
                blended_bits.append(ba)

        blended_seed = int("".join(blended_bits), 2)

        return {
            "blended_seed": blended_seed,
            "seed_a": seed_a,
            "seed_b": seed_b,
            "blend_ratio": blend_ratio,
            "distance_from_a": self.calculate_seed_distance(seed_a, blended_seed),
            "distance_from_b": self.calculate_seed_distance(seed_b, blended_seed),
        }
