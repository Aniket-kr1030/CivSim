# Configuration and constants for the Digital Conscious Society
from typing import Tuple, Dict, List

# ==================== CONFIG ====================
WORLD_SIZE = 32          # Feel free to increase (32–64 works well)
CELL_PIXELS = 40         # Size of one tile in pixels (square)
HEX_RENDER = False       # Use square tiles instead of hexagons
AGENT_SIZE = 2           # Radius of agent circle in pixels
RESOURCE_DOT_SIZE = 1    # Radius of resource indicator in pixels
INITIAL_AGENTS = 25
MAX_FPS = 30

# Terrain types and colors
TERRAIN_GRASS = "grass"
TERRAIN_FOREST = "forest"
TERRAIN_ROCK = "rock"
TERRAIN_WATER = "water"
TERRAIN_COLORS = {
    TERRAIN_GRASS: (34, 139, 34),
    TERRAIN_FOREST: (0, 100, 0),
    TERRAIN_ROCK: (105, 105, 105),
    TERRAIN_WATER: (30, 144, 255),
}

# Tribe/Kingdom settings
GENETIC_DISTANCE_TRIBE_THRESHOLD = 0.4  # Agents closer than this form same tribe
MIN_TRIBE_SIZE = 3  # Minimum agents for a tribe to be tracked
KINGDOM_PROB = 0.05  # Chance per step that multiple tribes form a kingdom

E_START = 50
E_MIN = 0
E_MOVE = 0.5  # Reduced from 1
E_GATHER_GAIN = 9  # Increased slightly to reward gathering
E_GATHER_COST = 0.5  # Reduced from 1
E_CONSUME_GAIN = 18  # Increased so consuming gives stronger benefit
E_COMPUTE_COST = 0.2  # Reduced from 0.5
E_REPRO_COST = 20  # Lower reproduction cost to allow population recovery
E_CRAFT_BASE = 2.0  # Base energy cost for crafting
E_BUILD_BASE = 5.0  # Base energy cost for building

RESOURCE_REGEN_PROB = 0.06
RESOURCE_DEPLETION_RATE = 0.1  # Fraction of resource lost on gather
INITIAL_RESOURCE_DENSITY = 0.6  # Increased from 0.4  # Higher density for more resources (was 0.25)
MUTATION_RATE = 0.1
MUTATION_STD = 0.1

# Predator / Prey / Plant settings
PREDATOR_PROB = 0.18  # Fraction of initial agents that are predators (reduced for coexistence)
PREDATOR_MOVE_COST_MULT = 1.05
PREY_MOVE_COST_MULT = 1.0
PLANT_GROW_PROB = 0.04     # Chance an empty cell sprouts plant food (increased)
PLANT_SPREAD_PROB = 0.09   # Chance an existing plant spreads to neighbor (increased)
FOOD_FROM_DEATH = 8.0      # Amount of carrion dropped when an entity dies (more useful to predators)
HEALTH_DECAY_ON_STARVE = 1.0  # Health loss per step when energy is zero
PLANT_MATURITY_AGE = 4     # Steps for a plant to mature enough to yield wood occasionally (faster)
ROCK_RESPAWN_PROB = 0.005  # Very small chance for new rock deposits to appear

# Vision ranges (in cells)
PREDATOR_VISION = 4
PREY_VISION = 5


# Action constants
MOVE = "MOVE"
GATHER = "GATHER"
CONSUME = "CONSUME"
REPRODUCE = "REPRODUCE"
CRAFT = "CRAFT"
BUILD = "BUILD"
ATTACK = "ATTACK"
IDLE = "IDLE"

# Item types and resources (MUST BE BEFORE weapon damage bonus)
RESOURCE_WOOD = "wood"
RESOURCE_ROCK = "rock"
RESOURCE_FOOD = "food"
RESOURCE_CARRION = "carrion"
RESOURCE_ROPE = "rope"
RESOURCE_PLANK = "plank"
RESOURCE_SPEAR = "spear"
RESOURCE_AXE = "axe"
RESOURCE_WALL = "wall"

# Combat constants
ATTACK_RANGE = 1  # Can attack adjacent agents
BASE_DAMAGE = 1.5  # Reduced from 5.0
WEAPON_DAMAGE_BONUS = {
    RESOURCE_SPEAR: 2.5,  # Reduced from 8.0
    RESOURCE_AXE: 1.5,    # Reduced from 6.0
}
AGENT_HEALTH = 100.0  # Initial health per agent

# Crafting recipes: input_items -> (output_item, energy_cost)
RECIPES: Dict[str, tuple] = {
    "wood_rope": ([(RESOURCE_WOOD, 1), (RESOURCE_ROPE, 1)], RESOURCE_SPEAR, E_CRAFT_BASE * 1.5),
    "wood_rock": ([(RESOURCE_WOOD, 1), (RESOURCE_ROCK, 1)], RESOURCE_AXE, E_CRAFT_BASE * 1.5),
    "plank_wall": ([(RESOURCE_PLANK, 2)], RESOURCE_WALL, E_BUILD_BASE),
}

# Resource yields (what you get from gathering)
RESOURCE_YIELDS = {
    RESOURCE_WOOD: 6,  # Slightly higher wood yield from mature plants
    RESOURCE_ROCK: 4,  # Rock yield unchanged
    RESOURCE_FOOD: 10,  # Higher plant food yield
}

# Colors
COLOR_BG = (10, 12, 15)
COLOR_GRID = (30, 30, 40)
COLOR_RESOURCE = (100, 200, 100)
COLOR_AGENT_LOW = (200, 50, 50)
COLOR_AGENT_HIGH = (50, 200, 255)
COLOR_ENERGY_BAR = (255, 255, 100)
COLOR_TEXT = (220, 220, 220)
COLOR_ITEM = (200, 150, 100)

# Multiprocessing
USE_MULTIPROCESSING = True  # Run simulation in separate process
