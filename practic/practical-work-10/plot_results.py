import json
from pathlib import Path
import matplotlib.pyplot as plt

data = json.loads(Path('results.json').read_text())
fig, ax = plt.subplots(figsize=(7, 4))
for capacity in ['97', '128']:
    rows = data[capacity]['rows']
    ax.plot([row[1] for row in rows], [row[2] for row in rows],
            marker='o', label=f'capacity={capacity}')
ax.set_xlabel('Коэффициент заполнения')
ax.set_ylabel('Среднее число проб')
ax.grid(alpha=0.3)
ax.legend()
fig.tight_layout()
fig.savefig('graph.png', dpi=180)
