import random
from dataclasses import dataclass
from .config import MUTATION_RATE, MUTATION_STD


@dataclass
class Genotype:
    metabolic_rate: float = 1.0
    exploration_bias: float = 0.2
    social_weight: float = 0.3
    planning_bias: float = 0.1
    learning_rate: float = 0.1
    risk_aversion: float = 0.5

    def mutated(self) -> "Genotype":
        def mutate(v: float) -> float:
            if random.random() < MUTATION_RATE:
                v += random.gauss(0, MUTATION_STD)
            return max(0.0, min(2.0, v))

        return Genotype(
            metabolic_rate=mutate(self.metabolic_rate),
            exploration_bias=mutate(self.exploration_bias),
            social_weight=mutate(self.social_weight),
            planning_bias=mutate(self.planning_bias),
            learning_rate=mutate(self.learning_rate),
            risk_aversion=mutate(self.risk_aversion),
        )
