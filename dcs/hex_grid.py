"""Hexagonal grid utilities for rendering and coordinate conversion."""
import math
from typing import List, Tuple

import pygame


def axial_to_pixel(q: int, r: int, hex_size: float) -> Tuple[float, float]:
    """Convert axial coordinates (q, r) to pixel coordinates.
    hex_size is the radius of the hex (distance from center to vertex).
    """
    x = hex_size * (3.0 / 2.0 * q)
    y = hex_size * (math.sqrt(3) / 2.0 * q + math.sqrt(3) * r)
    return x, y


def pixel_to_axial(x: float, y: float, hex_size: float) -> Tuple[int, int]:
    """Convert pixel coordinates to axial hex coordinates."""
    q = (2.0 / 3.0 * x) / hex_size
    r = (-1.0 / 3.0 * x + math.sqrt(3) / 3.0 * y) / hex_size
    return round(q), round(r)


def get_hex_vertices(center_x: float, center_y: float, hex_size: float) -> List[Tuple[float, float]]:
    """Get the 6 vertices of a hexagon given its center and size."""
    vertices = []
    for i in range(6):
        angle = math.pi / 3.0 * i  # 60 degrees
        vx = center_x + hex_size * math.cos(angle)
        vy = center_y + hex_size * math.sin(angle)
        vertices.append((vx, vy))
    return vertices


def draw_hex(surface: pygame.Surface, center: Tuple[float, float], hex_size: float, 
             color: Tuple[int, int, int], border_color: Tuple[int, int, int] | None = None,
             border_width: int = 1) -> None:
    """Draw a hexagon at the given pixel center."""
    vertices = get_hex_vertices(center[0], center[1], hex_size)
    pygame.draw.polygon(surface, color, vertices)
    if border_color:
        pygame.draw.polygon(surface, border_color, vertices, border_width)


def get_hex_neighbors(q: int, r: int) -> List[Tuple[int, int]]:
    """Get the 6 neighboring hex coordinates in axial system."""
    directions = [
        (1, 0), (1, -1), (0, -1),
        (-1, 0), (-1, 1), (0, 1)
    ]
    return [(q + dq, r + dr) for dq, dr in directions]
