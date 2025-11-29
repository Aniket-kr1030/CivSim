"""
Digital Conscious Society — project runner

This file is a minimal entrypoint. All simulation code lives in the
`dcs` package. Run `python main.py` from the project root.
"""

import random

from dcs.simulation import Simulation


def main() -> None:
    random.seed()  # or set a fixed seed for reproducibility
    sim = Simulation()
    sim.run()


if __name__ == "__main__":
    main()