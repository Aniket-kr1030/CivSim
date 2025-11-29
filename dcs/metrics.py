"""Metrics and telemetry for measuring emergent society dynamics."""

from typing import List, Dict, Tuple
from collections import Counter
import statistics

from .agent import Agent
from .config import MOVE, GATHER, CONSUME, REPRODUCE, CRAFT, BUILD, IDLE


class MetricsCollector:
    """Collects and computes society-wide metrics."""

    @staticmethod
    def genotype_diversity(agents: List[Agent]) -> Dict[str, float]:
        """Measure genotypic diversity across key traits."""
        if not agents:
            return {}

        traits = {
            "metabolic_rate": [],
            "exploration_bias": [],
            "social_weight": [],
            "planning_bias": [],
            "learning_rate": [],
            "risk_aversion": [],
        }

        for a in agents:
            traits["metabolic_rate"].append(a.genotype.metabolic_rate)
            traits["exploration_bias"].append(a.genotype.exploration_bias)
            traits["social_weight"].append(a.genotype.social_weight)
            traits["planning_bias"].append(a.genotype.planning_bias)
            traits["learning_rate"].append(a.genotype.learning_rate)
            traits["risk_aversion"].append(a.genotype.risk_aversion)

        # Compute variance for each trait
        diversity = {}
        for trait_name, values in traits.items():
            if len(values) > 1:
                diversity[trait_name] = statistics.variance(values)
            else:
                diversity[trait_name] = 0.0

        return diversity

    @staticmethod
    def role_specialization(agents: List[Agent]) -> Dict[str, int]:
        """Identify agent roles based on self-model."""
        roles = Counter()
        for a in agents:
            roles[a.self_model.perceived_role] += 1
        return dict(roles)

    @staticmethod
    def energy_inequality(agents: List[Agent]) -> float:
        """Compute Gini coefficient of energy distribution."""
        if not agents:
            return 0.0

        energies = sorted([a.energy for a in agents])
        n = len(energies)
        mean_energy = sum(energies) / n
        if mean_energy == 0:
            return 0.0

        gini = sum((2 * (i + 1) - n - 1) * energies[i] for i in range(n))
        gini /= (n * sum(energies))
        return gini

    @staticmethod
    def resource_inequality(agents: List[Agent]) -> float:
        """Compute inequality in inventory holdings."""
        if not agents:
            return 0.0

        inventory_totals = sorted([a.inventory.total_items() for a in agents])
        n = len(inventory_totals)
        mean_inv = sum(inventory_totals) / n if n > 0 else 0
        if mean_inv == 0:
            return 0.0

        gini = sum((2 * (i + 1) - n - 1) * inventory_totals[i] for i in range(n))
        gini /= (n * sum(inventory_totals))
        return gini

    @staticmethod
    def average_reputation(agents: List[Agent]) -> float:
        """Compute average reputation in the population."""
        if not agents:
            return 0.0

        all_reps = []
        for a in agents:
            all_reps.extend(a.self_model.reputation.values())

        return sum(all_reps) / len(all_reps) if all_reps else 0.0

    @staticmethod
    def social_connectivity(agents: List[Agent]) -> float:
        """Measure connectivity of social graph (edges / possible edges)."""
        if not agents or len(agents) < 2:
            return 0.0

        edges = 0
        for a in agents:
            edges += len(a.self_model.reputation)

        max_edges = len(agents) * (len(agents) - 1)
        return edges / max_edges if max_edges > 0 else 0.0

    @staticmethod
    def get_snapshot(agents: List[Agent], step: int) -> Dict:
        """Get a comprehensive metrics snapshot."""
        return {
            "step": step,
            "population": len(agents),
            "avg_energy": sum(a.energy for a in agents) / len(agents) if agents else 0.0,
            "avg_inventory": sum(a.inventory.total_items() for a in agents) / len(agents) if agents else 0.0,
            "diversity": MetricsCollector.genotype_diversity(agents),
            "roles": MetricsCollector.role_specialization(agents),
            "energy_gini": MetricsCollector.energy_inequality(agents),
            "resource_gini": MetricsCollector.resource_inequality(agents),
            "avg_reputation": MetricsCollector.average_reputation(agents),
            "social_connectivity": MetricsCollector.social_connectivity(agents),
        }
