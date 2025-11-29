Digital Conscious Society (minimal prototype)

Run instructions (Windows PowerShell):

```powershell
python -m pip install -r requirements.txt
python main.py
```

The simulation code is organized under the `dcs` package:

- `dcs/config.py` – constants and colors
- `dcs/genetics.py` – `Genotype` and mutation logic
- `dcs/world.py` – `Cell` and `World` classes
- `dcs/agent.py` – `Agent` class and `next_id()`
- `dcs/simulation.py` – `Simulation` class (pygame loop)
- `main.py` – small runner that imports `Simulation` and runs it
