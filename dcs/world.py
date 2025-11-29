from dataclasses import dataclass, field
import random
from typing import Dict, List

from .config import (
    RESOURCE_REGEN_PROB, RESOURCE_DEPLETION_RATE, RESOURCE_YIELDS,
    RESOURCE_WOOD, RESOURCE_ROCK, RESOURCE_FOOD,
    INITIAL_RESOURCE_DENSITY,
)

from .config import PLANT_GROW_PROB, PLANT_SPREAD_PROB, RESOURCE_CARRION
from .config import PLANT_MATURITY_AGE, ROCK_RESPAWN_PROB
from .config import TERRAIN_GRASS, TERRAIN_FOREST, TERRAIN_ROCK, TERRAIN_WATER


@dataclass
class Cell:
    """A single world cell with resources."""
    resources: Dict[str, float] = field(default_factory=dict)
    has_resource: bool = False  # Legacy flag for backwards compat
    plant_age: int = 0  # Tracks maturity of plant-food in this cell
    terrain: str = TERRAIN_GRASS  # Terrain type based on resources

    def add_resource(self, resource_type: str, quantity: float) -> None:
        """Add a resource to this cell."""
        if resource_type not in self.resources:
            self.resources[resource_type] = 0.0
        self.resources[resource_type] += quantity
        self.has_resource = True
        if resource_type == RESOURCE_FOOD:
            # If food appears, start/refresh plant maturity counter
            self.plant_age = max(self.plant_age, 1)

    def get_resource(self, resource_type: str, quantity: float = 1.0) -> float:
        """
        Try to get a resource from this cell.
        Returns the amount actually obtained (may be less than requested).
        """
        if resource_type not in self.resources:
            return 0.0

        available = self.resources[resource_type]
        extracted = min(available, quantity)

        # Apply depletion (some is lost)
        remaining = available - extracted * (1.0 + RESOURCE_DEPLETION_RATE)
        self.resources[resource_type] = max(0.0, remaining)

        if self.resources[resource_type] <= 0:
            self.resources.pop(resource_type, None)

        # If food exhausted, reset plant_age
        if RESOURCE_FOOD not in self.resources:
            self.plant_age = 0

        self.has_resource = len(self.resources) > 0
        return extracted

    def total_resources(self) -> float:
        """Total quantity of all resources in this cell."""
        return sum(self.resources.values())

    def update_terrain(self) -> None:
        """Update terrain based on resources in this cell."""
        if RESOURCE_FOOD in self.resources and self.resources[RESOURCE_FOOD] > 2.0:
            self.terrain = TERRAIN_FOREST
        elif RESOURCE_ROCK in self.resources and self.resources[RESOURCE_ROCK] > 1.0:
            self.terrain = TERRAIN_ROCK
        elif RESOURCE_WOOD in self.resources:
            self.terrain = TERRAIN_FOREST
        else:
            self.terrain = TERRAIN_GRASS


class World:
    def __init__(self, size: int):
        self.size = size
        # Initialize grid with random resources
        self.grid = [[Cell() for _ in range(size)] for _ in range(size)]

        # Populate initial resources
        for y in range(size):
            for x in range(size):
                if random.random() < INITIAL_RESOURCE_DENSITY:
                    # Add a random resource type
                    resource_type = random.choice([RESOURCE_WOOD, RESOURCE_ROCK, RESOURCE_FOOD])
                    yield_amount = RESOURCE_YIELDS.get(resource_type, 1.0)
                    self.grid[y][x].add_resource(resource_type, yield_amount)

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.size and 0 <= y < self.size

    def regenerate_resources(self) -> None:
        """Regenerate resources naturally over time."""
        for y in range(self.size):
            for x in range(self.size):
                cell = self.grid[y][x]
                # Empty cells can spontaneously grow plant-food
                if not cell.has_resource:
                    if random.random() < PLANT_GROW_PROB:
                        resource_type = RESOURCE_FOOD
                        yield_amount = RESOURCE_YIELDS.get(resource_type, 1.0)
                        cell.add_resource(resource_type, yield_amount)
                    elif random.random() < RESOURCE_REGEN_PROB:
                        resource_type = random.choice([RESOURCE_WOOD, RESOURCE_ROCK])
                        yield_amount = RESOURCE_YIELDS.get(resource_type, 1.0)
                        cell.add_resource(resource_type, yield_amount)
                    # Very small chance for isolated new rock deposits
                    elif random.random() < ROCK_RESPAWN_PROB:
                        yield_amount = RESOURCE_YIELDS.get(RESOURCE_ROCK, 1.0)
                        cell.add_resource(RESOURCE_ROCK, yield_amount * 0.5)
                else:
                    # Existing plants can spread to neighbors
                    if RESOURCE_FOOD in cell.resources:
                        # increase plant age
                        cell.plant_age = min(cell.plant_age + 1, PLANT_MATURITY_AGE * 4)
                        # Mature plants occasionally yield small wood resources (branches/trees)
                        if cell.plant_age >= PLANT_MATURITY_AGE and random.random() < 0.15:
                            # produce a small amount of wood in the same cell
                            self.grid[y][x].add_resource(RESOURCE_WOOD, RESOURCE_YIELDS.get(RESOURCE_WOOD, 1.0) * 0.5)
                        # Spread to neighbors
                        if random.random() < PLANT_SPREAD_PROB:
                        # 8-neighbor spread
                            for dx, dy in [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]:
                                nx, ny = x + dx, y + dy
                                if 0 <= nx < self.size and 0 <= ny < self.size:
                                    # small chance to add a tiny amount
                                    if random.random() < 0.25:
                                        self.grid[ny][nx].add_resource(RESOURCE_FOOD, RESOURCE_YIELDS.get(RESOURCE_FOOD, 1.0) * 0.5)
                # Update terrain based on current resources
                cell.update_terrain()

    def get_resources_at(self, x: int, y: int) -> Dict[str, float]:
        """Get a copy of resources at a cell."""
        if self.in_bounds(x, y):
            return self.grid[y][x].resources.copy()
        return {}
