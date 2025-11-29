import random
import pygame
import math
from typing import List, Dict, Tuple

from .config import (
    WORLD_SIZE, CELL_PIXELS, INITIAL_AGENTS, MAX_FPS,
    E_START, E_MIN, E_MOVE, E_GATHER_COST, E_CONSUME_GAIN,
    E_COMPUTE_COST, E_REPRO_COST, E_CRAFT_BASE, HEX_RENDER, AGENT_SIZE, RESOURCE_DOT_SIZE,
    COLOR_BG, COLOR_GRID, COLOR_RESOURCE, COLOR_ENERGY_BAR, COLOR_TEXT,
    MOVE, GATHER, CONSUME, REPRODUCE, IDLE, CRAFT, ATTACK,
    RESOURCE_WOOD, RESOURCE_ROCK, RESOURCE_FOOD, RESOURCE_YIELDS, ATTACK_RANGE,
    AGENT_HEALTH,
)
from .config import PREDATOR_PROB, PREDATOR_MOVE_COST_MULT, PREY_MOVE_COST_MULT, FOOD_FROM_DEATH, HEALTH_DECAY_ON_STARVE, RESOURCE_CARRION
from .world import World
from .agent import Agent, next_id
from .genetics import Genotype
from .inventory import Inventory, CraftingSystem
from .hex_grid import axial_to_pixel, draw_hex, get_hex_vertices
from .nn import NeuralNetwork
from .config import MUTATION_RATE, MUTATION_STD


class Simulation:
    def __init__(self):
        pygame.init()
        self.world = World(WORLD_SIZE)
        self.agents: List[Agent] = []
        for _ in range(INITIAL_AGENTS):
            role = "predator" if random.random() < PREDATOR_PROB else "prey"
            a = Agent(id=next_id(),
                      x=random.randrange(WORLD_SIZE),
                      y=random.randrange(WORLD_SIZE),
                      genotype=Genotype(),
                      inventory=Inventory(),
                      health=AGENT_HEALTH,
                      role=role)
            self.agents.append(a)

        # Calculate screen size for square tile grid
        tile_size = CELL_PIXELS
        world_width = WORLD_SIZE * tile_size + 50
        world_height = WORLD_SIZE * tile_size + 50
        screen_width = world_width + 550
        screen_height = max(world_height, 800)
        
        self.screen = pygame.display.set_mode((screen_width, screen_height))
        pygame.display.set_caption("Digital Conscious Society – Terrain & Tribes")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 14)
        self.bigfont = pygame.font.SysFont("consolas", 20, bold=True)

        self.running = True
        self.paused = False
        self.speed = 1
        self.step_counter = 0
        
        # Camera controls (Civ 6 style)
        self.camera_zoom = 1.0  # Zoom level: 0.5 (2x out) to 3.0 (3x in)
        self.camera_offset_x = 0.0  # Pan offset in pixels
        self.camera_offset_y = 0.0
        self.mouse_dragging = False
        self.mouse_drag_start = (0, 0)
        self.camera_offset_on_drag_start = (0.0, 0.0)
        
        # Tribe tracking
        self.tribes: Dict[int, List[Agent]] = {}  # tribe_id -> list of agents
        self.agent_tribe: Dict[int, int] = {}  # agent_id -> tribe_id
        
        # Telemetry
        self.population_history: List[int] = []
        self.avg_energy_history: List[float] = []
        self.mutation_variance_history: List[float] = []
        self.tribe_count_history: List[int] = []
        self.max_history = 200

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_PLUS or event.key == pygame.K_KP_PLUS:
                    self.speed = min(10, self.speed + 1)
                elif event.key == pygame.K_MINUS or event.key == pygame.K_KP_MINUS:
                    self.speed = max(1, self.speed - 1)
                elif event.key == pygame.K_ESCAPE:
                    self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                # Mouse wheel zoom
                if event.button == 4:  # Scroll up
                    self.camera_zoom = min(3.0, self.camera_zoom + 0.2)
                elif event.button == 5:  # Scroll down
                    self.camera_zoom = max(0.5, self.camera_zoom - 0.2)
                # Middle mouse button or right-click to start dragging
                elif event.button == 2 or event.button == 3:
                    self.mouse_dragging = True
                    self.mouse_drag_start = pygame.mouse.get_pos()
                    self.camera_offset_on_drag_start = (self.camera_offset_x, self.camera_offset_y)
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 2 or event.button == 3:
                    self.mouse_dragging = False
            elif event.type == pygame.MOUSEMOTION:
                if self.mouse_dragging:
                    mouse_pos = pygame.mouse.get_pos()
                    dx = mouse_pos[0] - self.mouse_drag_start[0]
                    dy = mouse_pos[1] - self.mouse_drag_start[1]
                    self.camera_offset_x = self.camera_offset_on_drag_start[0] + dx
                    self.camera_offset_y = self.camera_offset_on_drag_start[1] + dy

    def compute_tribes(self):
        """Group agents into tribes based on genetic distance."""
        from .config import GENETIC_DISTANCE_TRIBE_THRESHOLD, MIN_TRIBE_SIZE
        self.tribes = {}
        self.agent_tribe = {}
        next_tribe_id = 0
        assigned = set()

        for a in self.agents:
            if not a.alive or a.id in assigned:
                continue
            # Start a new tribe with this agent
            tribe_members = [a]
            assigned.add(a.id)
            
            # Find other agents close genetically
            for b in self.agents:
                if not b.alive or b.id in assigned:
                    continue
                if a.genetic_distance(b) < GENETIC_DISTANCE_TRIBE_THRESHOLD:
                    tribe_members.append(b)
                    assigned.add(b.id)
            
            if len(tribe_members) >= MIN_TRIBE_SIZE:
                self.tribes[next_tribe_id] = tribe_members
                for member in tribe_members:
                    self.agent_tribe[member.id] = next_tribe_id
                next_tribe_id += 1

    def handle_events(self):
        self.screen.fill(COLOR_BG)

        # Tile size, scaled by zoom
        tile_size = int(CELL_PIXELS * self.camera_zoom)
        
        # Calculate world dimensions (scaled)
        world_width = WORLD_SIZE * tile_size
        world_height = WORLD_SIZE * tile_size

        # Import terrain colors
        from .config import TERRAIN_COLORS

        # Draw square terrain grid
        for y in range(self.world.size):
            for x in range(self.world.size):
                px = x * tile_size + self.camera_offset_x
                py = y * tile_size + self.camera_offset_y
                
                cell = self.world.grid[y][x]
                
                # Draw terrain tile with color based on terrain type
                terrain_color = TERRAIN_COLORS.get(cell.terrain, (100, 100, 100))
                pygame.draw.rect(self.screen, terrain_color, (int(px), int(py), tile_size, tile_size))
                
                # Draw grid border
                pygame.draw.rect(self.screen, (50, 50, 50), (int(px), int(py), tile_size, tile_size), 1)

        # Group agents by location for rendering
        agents_by_cell = {}
        for a in self.agents:
            if not a.alive:
                continue
            key = (a.x, a.y)
            if key not in agents_by_cell:
                agents_by_cell[key] = []
            agents_by_cell[key].append(a)

        # Draw agents
        for (x, y), agents_list in agents_by_cell.items():
            if not self.world.in_bounds(x, y):
                continue
            
            px = x * tile_size + tile_size // 2 + self.camera_offset_x
            py = y * tile_size + tile_size // 2 + self.camera_offset_y

            for i, a in enumerate(agents_list):
                # Color by energy
                ratio = max(0, min(1, a.energy / (E_START * 1.5)))
                color = (
                    int(255 * (1 - ratio) + 50 * ratio),
                    int(80 * (1 - ratio) + 100 * ratio),
                    int(50 * (1 - ratio) + 255 * ratio)
                )

                # Arrange multiple agents in circle around center
                if len(agents_list) == 1:
                    agent_offset_x, agent_offset_y = 0, 0
                else:
                    angle = (2 * math.pi * i) / len(agents_list)
                    agent_offset_x = (tile_size * 0.2) * math.cos(angle)
                    agent_offset_y = (tile_size * 0.2) * math.sin(angle)

                agent_size_scaled = max(1, int(AGENT_SIZE * self.camera_zoom))
                pygame.draw.circle(self.screen, color,
                                  (int(px + agent_offset_x), int(py + agent_offset_y)), agent_size_scaled)

                # Health indicator (thin colored ring)
                health_ratio = a.health / AGENT_HEALTH
                bar_col = (100, 255, 100) if health_ratio > 0.5 else (255, 100, 100)
                pygame.draw.circle(self.screen, bar_col,
                                  (int(px + agent_offset_x), int(py + agent_offset_y)), 
                                  int(agent_size_scaled + 1), 1)

        # === RIGHT PANEL: GRAPHS & STATS ===
        graph_x = world_width + 20
        graph_y = 20
        graph_w = 450
        graph_h = 150

        # Panel background
        panel_rect = pygame.Rect(graph_x - 10, 0, 500, 1000)
        pygame.draw.rect(self.screen, (20, 20, 30), panel_rect)
        pygame.draw.rect(self.screen, (100, 100, 120), panel_rect, 2)

        # Title
        title = self.bigfont.render("Digital Conscious Society", True, (100, 200, 255))
        self.screen.blit(title, (graph_x, 5))

        # === GRAPH 1: Population ===
        self._draw_graph(
            "Population", self.population_history, graph_x, graph_y, graph_w, graph_h,
            (100, 200, 100), max_val=500
        )

        # === GRAPH 2: Avg Energy ===
        self._draw_graph(
            "Avg Energy", self.avg_energy_history, graph_x, graph_y + graph_h + 10, graph_w, graph_h,
            (200, 200, 100), max_val=E_START * 2
        )

        # === GRAPH 3: Mutation Variance ===
        self._draw_graph(
            "Genetic Variance", self.mutation_variance_history, graph_x, graph_y + 2 * (graph_h + 10), graph_w, graph_h,
            (200, 100, 200), max_val=0.5
        )

        # === STATS PANEL ===
        stats_y = graph_y + 3 * (graph_h + 10) + 10
        
        # Count predators and prey
        predator_count = sum(1 for a in self.agents if a.role == 'predator' and a.alive)
        prey_count = sum(1 for a in self.agents if a.role == 'prey' and a.alive)
        
        stats_lines = [
            f"Step: {self.step_counter}",
            f"Population: {len(self.agents)}",
            f"  Predators: {predator_count}",
            f"  Prey: {prey_count}",
            f"Tribes: {len(self.tribes)}",
            f"Avg Energy: {sum(a.energy for a in self.agents)/len(self.agents):.1f}" if self.agents else "0.0",
            f"Avg Health: {sum(a.health for a in self.agents)/len(self.agents):.1f}" if self.agents else "0.0",
            f"Zoom: {self.camera_zoom:.1f}x",
            "",
            "Controls:",
            "SPACE: pause  +/-: speed",
            "Scroll: zoom  Drag: pan",
            "ESC: quit",
        ]

        for i, line in enumerate(stats_lines):
            text = self.font.render(line, True, COLOR_TEXT)
            self.screen.blit(text, (graph_x, stats_y + i * 18))

        if self.paused:
            s = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
            s.fill((0, 0, 0, 180))
            self.screen.blit(s, (0, 0))
            txt = self.bigfont.render("PAUSED", True, (255, 100, 100))
            self.screen.blit(txt, txt.get_rect(center=self.screen.get_rect().center))

        pygame.display.flip()

    def _draw_graph(self, title: str, data: List[float], x: int, y: int, w: int, h: int,
                    color: Tuple[int, int, int], max_val: float) -> None:
        """Draw a simple line graph."""
        # Background
        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(self.screen, (30, 30, 40), rect)
        pygame.draw.rect(self.screen, (80, 80, 100), rect, 1)

        # Title
        title_text = self.font.render(title, True, color)
        self.screen.blit(title_text, (x + 5, y + 5))

        if len(data) < 2:
            return

        # Draw line
        scale_x = w / len(data)
        scale_y = (h - 30) / max(max_val, 1.0)

        for i in range(len(data) - 1):
            x1 = x + i * scale_x
            y1 = y + h - 20 - data[i] * scale_y
            x2 = x + (i + 1) * scale_x
            y2 = y + h - 20 - data[i + 1] * scale_y
            pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 2)

        # Axis
        pygame.draw.line(self.screen, (100, 100, 100), (x + 5, y + h - 20), (x + w - 5, y + h - 20), 1)

        # Min/Max labels
        min_text = self.font.render("0", True, (100, 100, 100))
        max_text = self.font.render(f"{max_val:.0f}", True, (100, 100, 100))
        self.screen.blit(min_text, (x + 5, y + h - 15))
        self.screen.blit(max_text, (x + 5, y + 10))

    def simulation_step(self):
        """Batched action resolution (fairer, physics-like)."""
        # Build agent position map
        agents_by_pos: Dict[Tuple[int, int], List[Agent]] = {}
        for a in self.agents:
            if a.alive:
                agents_by_pos.setdefault((a.x, a.y), []).append(a)

        # 1. Perception & Intent collection
        intents: Dict[int, Tuple[str, any]] = {}
        for a in self.agents:
            if not a.alive:
                continue

            # Apply computation cost
            a.energy -= E_COMPUTE_COST * a.genotype.metabolic_rate

            obs = a.perceive(self.world, agents_by_pos)
            action, param = a.choose_action(obs)
            intents[a.id] = (action, param)

        # 2. Resolve moves (batch, handle collisions)
        for a in self.agents:
            if not a.alive:
                continue
            action, param = intents.get(a.id, (IDLE, None))
            if action == MOVE and param:
                nx, ny = param
                if self.world.in_bounds(nx, ny):
                    a.x, a.y = nx, ny
                    # Movement energy cost scales by role
                    mult = PREDATOR_MOVE_COST_MULT if getattr(a, 'role', 'prey') == 'predator' else PREY_MOVE_COST_MULT
                    a.energy -= E_MOVE * mult

        # 3. Resolve gather (with resource depletion)
        gatherers: Dict[Tuple[int, int], List[Agent]] = {}
        for a in self.agents:
            if not a.alive:
                continue
            action, _ = intents.get(a.id, (IDLE, None))
            if action == GATHER:
                gatherers.setdefault((a.x, a.y), []).append(a)

        for (x, y), agents_here in gatherers.items():
            if not self.world.in_bounds(x, y):
                continue
            cell = self.world.grid[y][x]
            if not cell.resources or not agents_here:
                continue

            # Split resources among gatherers
            num_gatherers = len(agents_here)
            for res_type in list(cell.resources.keys()):
                share = cell.get_resource(res_type, RESOURCE_YIELDS.get(res_type, 1.0) / num_gatherers)
                for a in agents_here:
                    a.inventory.add(res_type, share)
                    a.energy -= E_GATHER_COST

        # 4. Resolve consume
        for a in self.agents:
            if not a.alive:
                continue
            action, _ = intents.get(a.id, (IDLE, None))
            if action == CONSUME:
                # Prey consume plant food, predators consume carrion
                if getattr(a, 'role', 'prey') == 'prey' and a.inventory.has(RESOURCE_FOOD):
                    a.inventory.remove(RESOURCE_FOOD, 1.0)
                    a.energy += E_CONSUME_GAIN
                elif getattr(a, 'role', 'prey') == 'predator' and a.inventory.has(RESOURCE_CARRION):
                    a.inventory.remove(RESOURCE_CARRION, 1.0)
                    a.energy += E_CONSUME_GAIN

        # 5. Resolve craft
        for a in self.agents:
            if not a.alive:
                continue
            action, param = intents.get(a.id, (IDLE, None))
            if action == CRAFT and param:
                recipe_name = param
                success, output, energy_cost = CraftingSystem.craft(recipe_name, a.inventory)
                if success:
                    a.energy -= energy_cost
                    a.prev_outcome = f"crafted {output}"
                else:
                    a.prev_outcome = "craft failed"

        # 5b. Resolve intelligent conflict (cooperation and combat based on genetics + resources)
        # First, compute resource scarcity (fraction of empty resource slots)
        total_resources = sum(len(self.world.grid[r][q].resources)
                              for q in range(self.world.size) for r in range(self.world.size))
        max_resources = self.world.size * self.world.size * 3  # 3 resource types possible
        resource_scarcity = max(0, 1 - total_resources / max_resources)

        # Group agents at same location
        interaction_groups: Dict[Tuple[int, int], List[Agent]] = {}
        for a in self.agents:
            if not a.alive:
                continue
            pos = (a.x, a.y)
            interaction_groups.setdefault(pos, []).append(a)

        # Resolve interactions within each location
        for pos, agents_here in interaction_groups.items():
            if len(agents_here) < 2:
                continue

            # Quick access to cell resources (if any)
            cx, cy = pos
            cell_resources = {}
            if self.world.in_bounds(cx, cy):
                cell_resources = self.world.grid[cy][cx].resources

            # If there are resources here, agents may compete for them
            competing_for_resources = bool(cell_resources)

            # For each unordered pair, decide cooperation vs conflict
            for i, agent_a in enumerate(agents_here):
                for agent_b in agents_here[i + 1:]:
                    # Only consider fighting when there's direct competition for resources
                    # Consider predator-prey presence as competition (predators hunt prey)
                    predator_prey_conflict = (agent_a.role == 'predator' and agent_b.role == 'prey') or (agent_b.role == 'predator' and agent_a.role == 'prey')
                    resource_competition = competing_for_resources or predator_prey_conflict or (
                        (agent_a.inventory.total_items() == 0 and agent_b.inventory.total_items() > 0 and agent_a.energy < agent_b.energy)
                        or (agent_b.inventory.total_items() == 0 and agent_a.inventory.total_items() > 0 and agent_b.energy < agent_a.energy)
                    )

                    if resource_competition and agent_a.should_fight_with(agent_b, resource_scarcity):
                        # Combat: both take reduced damage to avoid catastrophic mortality
                        damage_a = agent_a.compute_damage() * 0.25
                        damage_b = agent_b.compute_damage() * 0.25

                        if agent_a.take_damage(damage_b):
                            agent_a.alive = False
                        if agent_b.take_damage(damage_a):
                            agent_b.alive = False

                        # Update reputation (negative)
                        agent_a.self_model.reputation[agent_b.id] = agent_a.self_model.reputation.get(agent_b.id, 0) - 0.25
                        agent_b.self_model.reputation[agent_a.id] = agent_b.self_model.reputation.get(agent_a.id, 0) - 0.25

                    # Cooperation: if both willing and one has surplus food, share
                    elif agent_a.should_cooperate_with(agent_b) and agent_b.should_cooperate_with(agent_a):
                        # If either has excess food and the other is low-energy, share a small portion
                        if agent_a.inventory.has(RESOURCE_FOOD) and agent_b.energy < (0.6 * E_START):
                            take_amount = min(0.5, agent_a.inventory.get_amount(RESOURCE_FOOD))
                            if take_amount > 0:
                                agent_a.inventory.remove(RESOURCE_FOOD, take_amount)
                                agent_b.energy += E_CONSUME_GAIN * take_amount
                                agent_a.self_model.reputation[agent_b.id] = agent_a.self_model.reputation.get(agent_b.id, 0) + 0.15

                        if agent_b.inventory.has(RESOURCE_FOOD) and agent_a.energy < (0.6 * E_START):
                            take_amount = min(0.5, agent_b.inventory.get_amount(RESOURCE_FOOD))
                            if take_amount > 0:
                                agent_b.inventory.remove(RESOURCE_FOOD, take_amount)
                                agent_a.energy += E_CONSUME_GAIN * take_amount
                                agent_b.self_model.reputation[agent_a.id] = agent_b.self_model.reputation.get(agent_a.id, 0) + 0.15

        # 6. Resolve reproduce (ENHANCED)
        # --- Starvation and death processing ---
        for a in self.agents:
            if not a.alive:
                continue
            # If energy depleted, health decays
            if a.energy <= E_MIN:
                a.health -= HEALTH_DECAY_ON_STARVE
                if a.health <= 0:
                    a.alive = False

        # Drop carrion for newly dead agents (one-time)
        for a in self.agents:
            if not a.alive and not getattr(a, 'dropped_carrion', False):
                if self.world.in_bounds(a.x, a.y):
                    self.world.grid[a.y][a.x].add_resource(RESOURCE_CARRION, FOOD_FROM_DEATH)
                a.dropped_carrion = True

        # 6. Resolve reproduce (ENHANCED)
        newborns: List[Agent] = []
        for a in self.agents:
            if not a.alive:
                continue
            action, _ = intents.get(a.id, (IDLE, None))
            # Reproduction requires energy + health + nearby mates (social condition)
            nearby_agents = len([x for x in agents_by_pos.get((a.x, a.y), []) if x.id != a.id and x.alive])
            can_reproduce = (
                a.energy >= E_REPRO_COST and 
                a.health > AGENT_HEALTH * 0.5 and  # Must be healthy
                nearby_agents > 0  # Must have nearby agents (social condition)
            )
            if action == REPRODUCE and can_reproduce and random.random() < 0.15:  # Stochastic reproduction
                a.energy -= E_REPRO_COST
                child = Agent(
                    id=next_id(),
                    x=a.x,
                    y=a.y,
                    genotype=a.genotype.mutated(),
                    energy=E_START,
                    inventory=Inventory(),
                    health=AGENT_HEALTH
                )
                # Inherit and mutate brain
                try:
                    child.brain = a.brain.copy()
                    child.brain.mutate(MUTATION_RATE, MUTATION_STD)
                except Exception:
                    # If brain not present for some reason, create a new random one
                    child.brain = NeuralNetwork.random([21, 16, 5])
                newborns.append(child)

        self.agents.extend(newborns)

        # 7. Regenerate resources + death check
        self.world.regenerate_resources()
        self.agents = [a for a in self.agents if a.energy > E_MIN and a.alive]
        
        # 8. Compute tribes (group agents by genetic similarity)
        self.compute_tribes()
        
        # Telemetry collection
        if self.step_counter % 10 == 0:
            self.population_history.append(len(self.agents))
            avg_e = sum(a.energy for a in self.agents) / len(self.agents) if self.agents else 0
            self.avg_energy_history.append(avg_e)
            self.tribe_count_history.append(len(self.tribes))
            
            # Compute mutation variance (as proxy for diversity)
            if self.agents:
                metabolic_rates = [a.genotype.metabolic_rate for a in self.agents]
                import statistics
                try:
                    var = statistics.variance(metabolic_rates)
                    self.mutation_variance_history.append(var)
                except:
                    self.mutation_variance_history.append(0)
            
            # Keep history bounded
            if len(self.population_history) > self.max_history:
                self.population_history.pop(0)
                self.avg_energy_history.pop(0)
                self.mutation_variance_history.pop(0)

    def run(self):
        while self.running:
            self.clock.tick(MAX_FPS)
            self.handle_events()

            if not self.paused:
                for _ in range(self.speed):
                    self.simulation_step()
                    self.step_counter += 1

            self.draw()

        pygame.quit()
