"""Inventory and crafting system for agents."""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional

from .config import RECIPES, RESOURCE_YIELDS


@dataclass
class Item:
    """Represents a single item."""
    item_type: str
    quantity: float = 1.0

    def __repr__(self) -> str:
        return f"{self.item_type}({self.quantity:.1f})"


@dataclass
class Inventory:
    """Inventory for an agent."""
    items: Dict[str, float] = field(default_factory=dict)

    def add(self, item_type: str, quantity: float = 1.0) -> None:
        """Add items to inventory."""
        if item_type not in self.items:
            self.items[item_type] = 0.0
        self.items[item_type] += quantity

    def remove(self, item_type: str, quantity: float = 1.0) -> bool:
        """Remove items from inventory. Returns True if successful."""
        if item_type in self.items and self.items[item_type] >= quantity:
            self.items[item_type] -= quantity
            return True
        return False

    def has(self, item_type: str, quantity: float = 1.0) -> bool:
        """Check if inventory has enough of an item."""
        return item_type in self.items and self.items[item_type] >= quantity

    def total_items(self) -> float:
        """Total quantity of all items."""
        return sum(self.items.values())

    def get_amount(self, item_type: str) -> float:
        """Return amount of a specific item in inventory (0.0 if none)."""
        return float(self.items.get(item_type, 0.0))

    def clear_empty(self) -> None:
        """Remove items with 0 quantity."""
        self.items = {k: v for k, v in self.items.items() if v > 0.0}


class CraftingSystem:
    """Handles crafting and recipe validation."""

    @staticmethod
    def can_craft(recipe_name: str, inventory: Inventory) -> bool:
        """Check if an agent can craft a recipe."""
        if recipe_name not in RECIPES:
            return False

        inputs, _, _ = RECIPES[recipe_name]
        for item_type, quantity in inputs:
            if not inventory.has(item_type, quantity):
                return False
        return True

    @staticmethod
    def craft(recipe_name: str, inventory: Inventory) -> Tuple[bool, Optional[str], float]:
        """
        Attempt to craft a recipe.
        Returns (success, output_item, energy_cost).
        """
        if recipe_name not in RECIPES:
            return False, None, 0.0

        inputs, output, energy_cost = RECIPES[recipe_name]

        # Check if we have all inputs
        if not CraftingSystem.can_craft(recipe_name, inventory):
            return False, None, 0.0

        # Remove inputs
        for item_type, quantity in inputs:
            inventory.remove(item_type, quantity)

        # Add output
        inventory.add(output, 1.0)

        return True, output, energy_cost

    @staticmethod
    def get_available_recipes(inventory: Inventory) -> List[str]:
        """Get list of recipes the agent can currently craft."""
        available = []
        for recipe_name in RECIPES.keys():
            if CraftingSystem.can_craft(recipe_name, inventory):
                available.append(recipe_name)
        return available
