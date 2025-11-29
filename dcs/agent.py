from __future__ import annotations
import random
import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any

from .genetics import Genotype
from .world import World
from .config import (
    E_START, E_MOVE, E_GATHER_COST, E_REPRO_COST, E_COMPUTE_COST,
    MOVE, GATHER, CONSUME, REPRODUCE, IDLE, CRAFT, BUILD, ATTACK,
    AGENT_HEALTH, BASE_DAMAGE, WEAPON_DAMAGE_BONUS,
    RESOURCE_SPEAR, RESOURCE_AXE,
)
from .config import PREDATOR_VISION, PREY_VISION, RESOURCE_CARRION, RESOURCE_FOOD
from .inventory import Inventory, CraftingSystem
from .modules import (
    PerceptionState, Workspace, SelfModel, MemoryStore, ValueAffect, MetaCognition,
    ModuleSystem,
)
from .nn import NeuralNetwork


_AGENT_ID = 0
def next_id() -> int:
    global _AGENT_ID
    _AGENT_ID += 1
    return _AGENT_ID


@dataclass
class Agent:
    id: int
    x: int
    y: int
    genotype: Genotype
    energy: float = E_START
    inventory: Inventory = field(default_factory=Inventory)
    alive: bool = True
    health: float = AGENT_HEALTH  # New: combat health
    role: str = "prey"  # 'prey' or 'predator'
    dropped_carrion: bool = False

    # Internal modules (10-rule architecture)
    perception: PerceptionState = field(default_factory=PerceptionState)
    workspace: Workspace = field(default_factory=Workspace)
    self_model: SelfModel = field(default_factory=lambda: SelfModel(agent_id=next_id()))
    memory: MemoryStore = field(default_factory=MemoryStore)
    value: ValueAffect = field(default_factory=ValueAffect)
    meta_cognition: MetaCognition = field(default_factory=MetaCognition)

    # Learned parameters
    theta: Dict[str, float] = field(default_factory=dict)
    # Brain (neural controller)
    brain: NeuralNetwork = field(default_factory=lambda: NeuralNetwork.random([21, 16, 5]))

    # Tracking
    trajectory_buffer: List[Dict[str, Any]] = field(default_factory=list)
    prediction_errors: List[float] = field(default_factory=list)
    prev_action: Optional[str] = None
    prev_outcome: Optional[str] = None

    def perceive(self, world: World, agents_by_pos: Dict[Tuple[int, int], List["Agent"]]) -> Dict[str, Any]:
        """R1: Perception - sense the environment."""
        # Keep a reference to the world for convenience in action selection
        self.world = world
        neighborhood = []
        local_resources = {}
        threats = []

        # Basic neighborhood (one-cell) as before
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx, ny = self.x + dx, self.y + dy
                if world.in_bounds(nx, ny):
                    cell = world.grid[ny][nx]
                    others = [a for a in agents_by_pos.get((nx, ny), []) if a.id != self.id]
                    neighborhood.append({
                        "pos": (nx, ny),
                        "resources": cell.resources.copy(),
                        "agents": [a.id for a in others],
                    })
                    # Aggregate local resources
                    for res_type, qty in cell.resources.items():
                        local_resources[res_type] = local_resources.get(res_type, 0) + qty
                    # Detect nearby agents as potential threats/opportunities
                    for other in others:
                        if other.health > 0:
                            threats.append((nx, ny))

        # Extended vision: simple radial scan (closest seen entity per type)
        vision_range = PREY_VISION if getattr(self, 'role', 'prey') == 'prey' else PREDATOR_VISION
        # Sectorized ray-casting into 5 zones (equal angular sectors)
        zones = 5
        # For each zone we record presence (1/0) of [prey, predator, carrion, plant]
        zone_features = [[0.0, 0.0, 0.0, 0.0] for _ in range(zones)]
        # Optimization: localize frequently used attributes
        world_in_bounds = world.in_bounds
        world_grid = world.grid
        agents_map = agents_by_pos
        needed = zones * 4  # number of feature slots to fill
        filled = 0
        for dy in range(-vision_range, vision_range + 1):
            for dx in range(-vision_range, vision_range + 1):
                nx, ny = self.x + dx, self.y + dy
                if not world_in_bounds(nx, ny):
                    continue
                if dx == 0 and dy == 0:
                    continue
                angle = math.atan2(dy, dx)  # -pi..pi
                if angle < 0:
                    angle += 2 * math.pi
                sector = int((angle / (2 * math.pi)) * zones) % zones
                cell = world_grid[ny][nx]

                # plant (food)
                if zone_features[sector][3] == 0.0 and RESOURCE_FOOD in cell.resources:
                    zone_features[sector][3] = 1.0
                    filled += 1
                if zone_features[sector][2] == 0.0 and RESOURCE_CARRION in cell.resources:
                    zone_features[sector][2] = 1.0
                    filled += 1

                others = agents_map.get((nx, ny), [])
                if others:
                    # inspect quickly without creating new lists
                    for other in others:
                        if other.id == self.id or not other.alive:
                            continue
                        if other.role == 'prey' and zone_features[sector][0] == 0.0:
                            zone_features[sector][0] = 1.0
                            filled += 1
                        if other.role == 'predator' and zone_features[sector][1] == 0.0:
                            zone_features[sector][1] = 1.0
                            filled += 1
                        # small optimization: if zone already full, skip remaining others
                        if zone_features[sector] == [1.0, 1.0, 1.0, 1.0]:
                            break

                # Early exit: if we've filled all slots, stop scanning
                if filled >= needed:
                    break
            if filled >= needed:
                break

        return {
            "neighborhood": neighborhood,
            "local_resources": local_resources,
            "nearby_agents": [a.id for a in agents_by_pos.get((self.x, self.y), []) if a.id != self.id],
            "energy": self.energy,
            "inventory": self.inventory.items.copy(),
            "broadcasts": [],  # Placeholder for social messages
            "threats": threats,
            "vision_inputs": [v for zone in zone_features for v in zone],
            "seen_prey": None,
            "seen_predator": None,
            "seen_carrion": None,
            "seen_plant": None,
        }

    def choose_action(self, obs: Dict[str, Any]) -> Tuple[str, Optional[Tuple[int, int]]]:
        """10-rule loop: decision-making with modular architecture."""
        # 1. Perception (R1, R3)
        self.perception = ModuleSystem.update_perception(obs)

        # 2. Workspace (R2)
        self.workspace = ModuleSystem.update_workspace(self.perception, self.self_model, self.memory)

        # 3. Self-model (R4)
        social_feedback = []  # Placeholder: would come from social interactions
        self.self_model = ModuleSystem.update_self_model(self.self_model, social_feedback, self.workspace)

        # 4. Memory (R5)
        if self.prev_action and self.prev_outcome:
            self.memory.add_episode(0, "current", self.prev_action, self.prev_outcome)
        # Query memory for relevant patterns
        retrieved = self.memory.semantic

        # 5. Value/Affect (R6)
        value_weights = (
            self.genotype.metabolic_rate,  # weight on energy
            0.3,  # weight on progress
            self.genotype.social_weight,  # weight on social
        )
        self.value = ModuleSystem.compute_value(
            self.energy, E_START, self.self_model.reputation, 0.5, value_weights
        )

        # 6. Meta-cognition (R9)
        self.meta_cognition = ModuleSystem.update_meta_cognition(
            self.meta_cognition, self.value, self.prediction_errors
        )

        # 7-8. Offline simulation (R8) - simplified placeholder
        if self.meta_cognition.mode == "offline":
            pass  # Would call plan_with_simulation here

        # 9. Learning (R7) - simplified
        self._update_params()

        # 10. Action selection (R10) with homeostatic override
        action = self._select_action(obs)
        self.prev_action = action[0]

        return action

    def _select_action(self, obs: Dict[str, Any]) -> Tuple[str, Optional[Tuple[int, int]]]:
        """Select action with homeostatic prioritization."""
        # Homeostatic override: prioritize consumption to regulate energy
        if self.inventory.has("food"):
            # Consume if energy is below 60% max
            if self.energy < 0.6 * E_START:
                return (CONSUME, None)
        
        # If energy is very low, try to find food
        if self.energy < 0.3 * E_START:
            # Look for nearby food to gather
            for info in obs["neighborhood"]:
                if "food" in info["resources"] and info["pos"] != (self.x, self.y):
                    return (MOVE, self._step_towards(info["pos"]))

        # Check for reproduction opportunity
        nearby_agents = len(obs.get("nearby_agents", []))
        can_reproduce = (
            self.energy >= E_REPRO_COST and 
            self.health > AGENT_HEALTH * 0.5 and
            nearby_agents > 0
        )
        if can_reproduce and random.random() < 0.35:
            return (REPRODUCE, None)

        # Exploration bias
        if random.random() < self.genotype.exploration_bias:
            return self._random_action()

        # Use neural controller to map vision -> movement
        vision = obs.get('vision_inputs')
        if vision is not None and len(vision) == 20:
            energy_norm = max(0.0, min(1.0, self.energy / (E_START * 2)))
            nn_input = vision + [energy_norm]
            out = self.brain.forward(nn_input)
            # outputs are tanh in -1..1; choose argmax for discrete action
            best = max(range(len(out)), key=lambda i: out[i])
            # map to moves: 0 stay, 1 down, 2 up, 3 right, 4 left
            moves = [ (0,0), (0,1), (0,-1), (1,0), (-1,0) ]
            dx, dy = moves[best]
            target = (self.x + dx, self.y + dy)
            if self.world.in_bounds(*target):
                return (MOVE, target)

        # Default: gather if standing on resource, else wander
        for info in obs["neighborhood"]:
            if info["pos"] == (self.x, self.y) and info["resources"]:
                return (GATHER, None)

        return (MOVE, self._random_step())

    def _random_step(self) -> Tuple[int, int]:
        dx, dy = random.choice([(0, 1), (0, -1), (1, 0), (-1, 0), (0, 0)])
        return (self.x + dx, self.y + dy)

    def _step_towards(self, target: Tuple[int, int]) -> Tuple[int, int]:
        tx, ty = target
        dx = 1 if tx > self.x else (-1 if tx < self.x else 0)
        dy = 1 if ty > self.y else (-1 if ty < self.y else 0)
        return (self.x + dx, self.y + dy)

    def _random_action(self) -> Tuple[str, Optional[Tuple[int, int]]]:
        choices = [MOVE, GATHER, CONSUME, IDLE]
        if len(CraftingSystem.get_available_recipes(self.inventory)) > 0:
            choices.append(CRAFT)
        act = random.choice(choices)

        if act == MOVE:
            return (MOVE, self._random_step())
        if act == CONSUME and self.inventory.has("food"):
            return (CONSUME, None)
        return (act, None)

    def _update_params(self) -> None:
        """R7: Simple parameter update (learning)."""
        # Placeholder: in a full system this would use RL or similar
        pass

    def compute_damage(self) -> float:
        """Compute damage dealt based on equipment and genotype."""
        damage = BASE_DAMAGE
        # Bonus from wielded weapons
        for weapon_type in [RESOURCE_SPEAR, RESOURCE_AXE]:
            if self.inventory.has(weapon_type):
                damage += WEAPON_DAMAGE_BONUS.get(weapon_type, 0)
        # Scale by combat-related traits
        damage *= (1.0 + self.genotype.risk_aversion)  # Risk-takers deal more damage
        return damage

    def genetic_distance(self, other: "Agent") -> float:
        """Compute genetic distance to another agent (0 = identical, 1 = max difference)."""
        traits = [
            self.genotype.metabolic_rate, self.genotype.exploration_bias,
            self.genotype.social_weight, self.genotype.planning_bias,
            self.genotype.learning_rate, self.genotype.risk_aversion
        ]
        other_traits = [
            other.genotype.metabolic_rate, other.genotype.exploration_bias,
            other.genotype.social_weight, other.genotype.planning_bias,
            other.genotype.learning_rate, other.genotype.risk_aversion
        ]
        # Sum of squared differences normalized (Euclidean)
        distance = sum((t1 - t2) ** 2 for t1, t2 in zip(traits, other_traits)) ** 0.5
        # Empirically normalize: typical max ~3.0, clamp to [0,1]
        return min(1.0, distance / 3.0)

    def should_cooperate_with(self, other: "Agent") -> bool:
        """Decide whether to cooperate with another agent."""
        # Cooperate when genetically similar AND/OR social weights are high
        genetic_distance = self.genetic_distance(other)

        # Reputation elevates cooperation likelihood
        my_rep = self.self_model.reputation.get(other.id, 0)
        other_rep = other.self_model.reputation.get(self.id, 0)

        # Baseline threshold: more social agents are easier to cooperate with
        base_threshold = 0.45 - (self.genotype.social_weight + other.genotype.social_weight) * 0.15

        # If both have positive reputation toward each other, more likely to cooperate
        rep_bonus = 0.2 if (my_rep > 0 and other_rep > 0) else 0.0

        return genetic_distance < (base_threshold + rep_bonus)

    def should_fight_with(self, other: "Agent", resource_scarcity: float = 0.5) -> bool:
        """
        Decide whether to fight another agent.
        Only fight if: genetic distance is high AND resource scarcity is present.
        """
        # Low aggression baseline for cooperative agents
        if self.genotype.risk_aversion < 0.25:
            return False

        genetic_distance = self.genetic_distance(other)

        # Reputation reduces willingness to fight if the other is trusted
        my_rep = self.self_model.reputation.get(other.id, 0)
        if my_rep > 0.2:
            return False

        # Require fairly large genetic difference to consider aggression
        if genetic_distance < 0.7:
            return False

        # Scale aggression probability with resource scarcity and risk profile
        prob = 0.15 + resource_scarcity * 0.5 + (self.genotype.risk_aversion - 0.25) * 0.5
        prob = max(0.0, min(0.9, prob))

        return random.random() < prob

    def take_damage(self, damage: float) -> bool:
        """Take damage. Returns True if agent dies."""
        self.health -= damage
        return self.health <= 0
