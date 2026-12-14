"""
Side-by-side animation of both controllers on the same traffic (same seed).
Uses Matplotlib and saves an animated GIF (traffic_animation.gif).

Run:  python animation.py            (first 240 s of seed 0)
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Circle, Rectangle

import simulation as s

SEED = 0
SECONDS = 240          # simulated seconds shown
SKIP = 2               # simulated seconds per frame
MAX_DRAWN = 12         # cars drawn per lane (rest shown as +n)

# per approach: where cars start queueing, queue direction, signal and label spots
APPROACH = {
    0: dict(origin=(-0.5, 1.2), step=(0, 1), light=(-1.6, 1.5), label=(-2.6, 5.2)),     # N
    1: dict(origin=(0.5, -1.2), step=(0, -1), light=(1.6, -1.5), label=(2.6, -5.2)),    # S
    2: dict(origin=(1.2, 0.5), step=(1, 0), light=(1.5, 1.6), label=(5.0, 2.2)),        # E
    3: dict(origin=(-1.2, -0.5), step=(-1, 0), light=(-1.5, -1.6), label=(-5.0, -2.2)), # W
}


def draw_panel(ax, sim, t, title):
    ax.clear()
    ax.set_xlim(-6.5, 6.5)
    ax.set_ylim(-6.5, 6.5)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=12, pad=8)
    ax.add_patch(Rectangle((-1, -6.5), 2, 13, color="#555555"))
    ax.add_patch(Rectangle((-6.5, -1), 13, 2, color="#555555"))
    state, green_lane = sim.log[t]
    for lane, name in enumerate(s.LANES):
        cfg = APPROACH[lane]
        ox, oy = cfg["origin"]
        dx, dy = cfg["step"]
        if lane == green_lane:
            color = "#2ecc40" if state == "G" else "#ffdc00"
        else:
            color = "#ff4136"
        ax.add_patch(Circle(cfg["light"], 0.3, color=color, ec="black"))
        queue = int(sim.queue_history[t][lane])
        for k in range(min(queue, MAX_DRAWN)):
            cx, cy = ox + dx * (0.5 + 0.38 * k), oy + dy * (0.5 + 0.38 * k)
            ax.add_patch(Rectangle((cx - 0.15, cy - 0.15), 0.3, 0.3, color="#0074d9"))
        extra = f" (+{queue - MAX_DRAWN})" if queue > MAX_DRAWN else ""
        ax.text(*cfg["label"], f"{name}: {queue}{extra}", ha="center", va="center",
                fontsize=9, fontweight="bold")
    ax.text(0, 0, f"t={t}s", ha="center", va="center", color="white", fontsize=8)


def main(seed=SEED, seconds=SECONDS, out="traffic_animation.gif"):
    arrivals = s.generate_arrivals(seed)
    sims = []
    for cls in (s.FixedController, s.AdaptiveController):
        sim = s.Simulation(arrivals, cls())
        sim.run()
        sims.append(sim)
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.2))
    frames = list(range(0, seconds, SKIP))

    def update(t):
        for ax, sim in zip(axes, sims):
            draw_panel(ax, sim, t, f"{sim.controller.name} (fixed 30 s)"
                       if sim.controller.name == "Traditional"
                       else f"{sim.controller.name} (most cars first)")
        return []

    anim = FuncAnimation(fig, update, frames=frames, blit=False)
    anim.save(out, writer=PillowWriter(fps=6))
    print("saved", out)


if __name__ == "__main__":
    main()
