"""Agent internal modules following the 10-rule computational graph."""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Any, Optional


@dataclass
class PerceptionState:
    """R1, R3: Filtered observation of the environment."""
    neighborhood: List[Dict[str, Any]] = field(default_factory=list)
    local_resources: Dict[str, float] = field(default_factory=dict)
    nearby_agents: List[int] = field(default_factory=list)
    own_energy: float = 0.0
    own_inventory: Dict[str, float] = field(default_factory=dict)
    broadcasts: List[str] = field(default_factory=list)


@dataclass
class Workspace:
    """R2: Global workspace - small broadcastable subset of perception."""
    focus_goals: List[str] = field(default_factory=list)  # Top priorities
    threats: List[int] = field(default_factory=list)  # Nearby hostile agents
    opportunities: List[Dict[str, Any]] = field(default_factory=list)  # Resources, mates
    current_task: Optional[str] = None


@dataclass
class SelfModel:
    """R4: Agent's model of itself."""
    agent_id: int = 0
    perceived_role: str = "generalist"  # collector, builder, warrior, etc.
    reputation: Dict[int, float] = field(default_factory=dict)  # agent_id -> trust score
    social_adherence_score: float = 0.5  # How well aligned with norms


@dataclass
class MemoryStore:
    """R5: Split into episodic and semantic memory."""
    # Episodic: (timestep, situation, action, outcome)
    episodic: List[Tuple[int, str, str, str]] = field(default_factory=list)
    # Semantic: compressed knowledge like "Forest -> high wood yield"
    semantic: Dict[str, str] = field(default_factory=dict)
    max_episodes: int = 100

    def add_episode(self, timestep: int, situation: str, action: str, outcome: str) -> None:
        """Add an episode to episodic memory."""
        self.episodic.append((timestep, situation, action, outcome))
        # Keep memory bounded
        if len(self.episodic) > self.max_episodes:
            self.episodic.pop(0)

    def query_semantic(self, key: str) -> Optional[str]:
        """Retrieve semantic knowledge."""
        return self.semantic.get(key)

    def add_semantic(self, key: str, value: str) -> None:
        """Store semantic knowledge."""
        self.semantic[key] = value


@dataclass
class ValueAffect:
    """R6: Composite value function from multiple components."""
    energy_value: float = 0.0  # Normalized energy
    progress_value: float = 0.0  # Task completion
    social_value: float = 0.0  # Reputation-based reward
    total_value: float = 0.0

    def compute_total(self, w_e: float, w_p: float, w_s: float) -> float:
        """Compute weighted total value."""
        self.total_value = w_e * self.energy_value + w_p * self.progress_value + w_s * self.social_value
        return self.total_value


@dataclass
class MetaCognition:
    """R9: Meta-awareness and confidence."""
    mode: str = "online"  # "online" or "offline" (planning)
    confidence: float = 0.5  # [0, 1]
    risk_estimate: float = 0.5  # Perceived risk
    exploration_rate: float = 0.2  # Epsilon for exploration
    prediction_error_ma: float = 0.0  # Moving average of prediction errors


class ModuleSystem:
    """Manages agent internal modules."""

    @staticmethod
    def update_perception(obs: Dict[str, Any]) -> PerceptionState:
        """R1, R3: Extract and filter observation."""
        state = PerceptionState()
        state.neighborhood = obs.get("neighborhood", [])
        state.local_resources = obs.get("local_resources", {})
        state.nearby_agents = obs.get("nearby_agents", [])
        state.own_energy = obs.get("energy", 0.0)
        state.own_inventory = obs.get("inventory", {})
        state.broadcasts = obs.get("broadcasts", [])
        return state

    @staticmethod
    def update_workspace(
        perception: PerceptionState,
        self_model: SelfModel,
        memory: MemoryStore,
    ) -> Workspace:
        """R2: Update global workspace from perception."""
        ws = Workspace()

        # Simple heuristic: set goals based on perception
        if perception.own_energy < 20:
            ws.focus_goals.append("gather_food")
        if len(perception.nearby_agents) > 3:
            ws.focus_goals.append("caution")

        # Extract threats and opportunities from neighborhood
        ws.threats = []
        ws.opportunities = [{"type": "resource", "value": v} for v in perception.local_resources.values()]

        return ws

    @staticmethod
    def update_self_model(
        self_model: SelfModel,
        social_feedback: List[Tuple[int, float]],
        workspace: Workspace,
    ) -> SelfModel:
        """R4: Update self-model based on feedback."""
        # Update reputation from feedback
        for agent_id, feedback in social_feedback:
            if agent_id not in self_model.reputation:
                self_model.reputation[agent_id] = 0.0
            self_model.reputation[agent_id] += feedback * 0.1

        # Infer role from workspace
        if "build" in " ".join(workspace.focus_goals):
            self_model.perceived_role = "builder"
        elif "fight" in " ".join(workspace.focus_goals):
            self_model.perceived_role = "warrior"
        else:
            self_model.perceived_role = "collector"

        return self_model

    @staticmethod
    def compute_value(
        energy: float,
        e_start: float,
        reputation_scores: Dict[int, float],
        goal_progress: float,
        weights: Tuple[float, float, float],
    ) -> ValueAffect:
        """R6: Compute value from multiple components."""
        v = ValueAffect()
        v.energy_value = min(1.0, energy / e_start)
        v.progress_value = goal_progress
        v.social_value = sum(max(0, r) for r in reputation_scores.values()) / max(1, len(reputation_scores))

        v.compute_total(weights[0], weights[1], weights[2])
        return v

    @staticmethod
    def update_meta_cognition(
        meta: MetaCognition,
        value: ValueAffect,
        prediction_errors: List[float],
    ) -> MetaCognition:
        """R9: Update meta-cognitive state."""
        # Update confidence based on prediction error
        if prediction_errors:
            avg_error = sum(prediction_errors) / len(prediction_errors)
            meta.prediction_error_ma = 0.9 * meta.prediction_error_ma + 0.1 * avg_error
            meta.confidence = max(0.1, 1.0 - meta.prediction_error_ma)

        # Decide offline vs online
        if meta.confidence < 0.4 and meta.risk_estimate > 0.6:
            meta.mode = "offline"
        else:
            meta.mode = "online"

        # Adapt exploration
        if value.total_value > 0.8:
            meta.exploration_rate = max(0.05, meta.exploration_rate - 0.05)
        else:
            meta.exploration_rate = min(0.5, meta.exploration_rate + 0.05)

        return meta
