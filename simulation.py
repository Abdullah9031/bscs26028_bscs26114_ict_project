"""
Traffic signal simulation: traditional fixed-timer vs adaptive controller.

Model (1 step = 1 second):
  * 4 lanes: North, South, East, West. Only ONE lane is green at a time.
  * Cars arrive randomly (Poisson) with a different rate per lane.
  * A green lane releases 1 car every 2 seconds (the first car leaves at once).
  * Every switch passes through a 3-second yellow phase (nobody moves).
  * Both controllers see the exact same arrivals for a given seed.

Run:  python simulation.py
"""
import csv
from collections import deque

import numpy as np

# --------------------------------------------------------------------------
# Settings (change these to experiment)
# --------------------------------------------------------------------------
LANES = ["N", "S", "E", "W"]
# Cars per second arriving in each lane. Deliberately uneven.
# NOTE: only one lane can be green at a time and each green lane releases
# 0.5 car/s, so total demand must stay below ~0.5 car/s or queues grow forever.
RATES = [0.10, 0.06, 0.08, 0.03]
DURATION = 3600          # seconds simulated (1 hour)
RELEASE_EVERY = 2        # a green lane releases one car every 2 s
YELLOW = 3               # yellow seconds between greens
NUM_SEEDS = 20

FIXED_GREEN = 30         # traditional controller: green seconds per lane

MIN_GREEN = 10           # adaptive controller limits
MAX_GREEN = 60
STARVATION_LIMIT = 120   # a lane whose first car waited > 120 s is served next


# --------------------------------------------------------------------------
# Traffic generation
# --------------------------------------------------------------------------
def generate_arrivals(seed, rates=None, duration=DURATION):
    """Return an array (duration x lanes) with the number of cars arriving
    in each lane each second. Same seed -> identical arrivals."""
    rates = RATES if rates is None else rates
    rng = np.random.RandomState(seed)
    return rng.poisson(rates, size=(duration, len(rates)))


# --------------------------------------------------------------------------
# Controllers
# --------------------------------------------------------------------------
class FixedController:
    """Traditional: 30 s green per lane in rotation, ignoring the queues."""
    name = "Traditional"

    def should_switch(self, sim):
        return sim.green_elapsed >= FIXED_GREEN

    def choose_next(self, sim):
        return (sim.current + 1) % len(LANES)


class AdaptiveController:
    """Adaptive: green goes to the lane with the most waiting cars."""
    name = "Adaptive"

    def should_switch(self, sim):
        others_waiting = any(sim.queues[i] for i in range(len(LANES))
                             if i != sim.current)
        if not others_waiting:
            return False                       # nobody to give green to
        if not sim.queues[sim.current]:
            return True                        # current lane emptied: end early
        if sim.green_elapsed >= MAX_GREEN:
            return True                        # max green reached
        if sim.green_elapsed >= MIN_GREEN and self._starving(sim, exclude=sim.current):
            return True                        # someone has waited too long
        return False

    def _starving(self, sim, exclude=None):
        """Lanes whose oldest car has waited longer than the limit."""
        return [i for i in range(len(LANES))
                if i != exclude and sim.queues[i]
                and sim.t - sim.queues[i][0] > STARVATION_LIMIT]

    def choose_next(self, sim):
        starving = self._starving(sim)
        if starving:                           # anti-starvation rule
            return max(starving, key=lambda i: sim.t - sim.queues[i][0])
        with_cars = [i for i in range(len(LANES)) if sim.queues[i]]
        if not with_cars:                      # empty intersection: keep lane
            return sim.current
        # most cars wins (tie -> the one whose first car waited longer)
        return max(with_cars,
                   key=lambda i: (len(sim.queues[i]), sim.t - sim.queues[i][0]))


# --------------------------------------------------------------------------
# Simulator
# --------------------------------------------------------------------------
class Simulation:
    def __init__(self, arrivals, controller):
        self.arrivals = arrivals
        self.controller = controller
        self.duration = len(arrivals)
        n = len(LANES)
        self.queues = [deque() for _ in range(n)]   # arrival times of waiting cars
        self.t = 0
        self.current = 0                # lane that has (or is leaving) green
        self.state = "G"                # "G" green or "Y" yellow
        self.green_elapsed = 0
        self.yellow_left = 0
        self.release_timer = 0
        # records
        self.log = []                   # (state, lane) for every second
        self.queue_history = np.zeros((self.duration, n), dtype=int)
        self.waits = []                 # wait of every car that departed
        self.departures = []            # (time, lane) of every departure

    def step(self):
        t = self.t
        # 1) new arrivals
        for lane, count in enumerate(self.arrivals[t]):
            for _ in range(count):
                self.queues[lane].append(t)
        # 2) signal logic
        self.log.append((self.state, self.current))
        if self.state == "G":
            if self.release_timer <= 0 and self.queues[self.current]:
                arrived = self.queues[self.current].popleft()
                self.waits.append(t - arrived)
                self.departures.append((t, self.current))
                self.release_timer = RELEASE_EVERY
            self.release_timer -= 1
            self.green_elapsed += 1
            if self.controller.should_switch(self):
                self.state = "Y"
                self.yellow_left = YELLOW
        else:
            self.yellow_left -= 1
            if self.yellow_left == 0:
                self.current = self.controller.choose_next(self)
                self.state = "G"
                self.green_elapsed = 0
                self.release_timer = 0
        # 3) record queues
        self.queue_history[t] = [len(q) for q in self.queues]
        self.t += 1

    def run(self):
        while self.t < self.duration:
            self.step()
        return self.metrics()

    def metrics(self):
        # Cars still queued at the end are counted with the time they waited
        # so far, otherwise a bad controller would look better by leaving cars.
        unserved = [self.duration - a for q in self.queues for a in q]
        all_waits = self.waits + unserved
        served = len(self.waits)
        return {
            "avg_wait": float(np.mean(all_waits)) if all_waits else 0.0,
            "max_wait": float(max(all_waits)) if all_waits else 0.0,
            "max_queue": int(self.queue_history.max()),
            "throughput": served / (self.duration / 60.0),
            "cars_arrived": served + len(unserved),
            "cars_served": served,
        }


def run_one(seed, controller_cls):
    sim = Simulation(generate_arrivals(seed), controller_cls())
    return sim, sim.run()


# --------------------------------------------------------------------------
# Experiments, CSV and chart
# --------------------------------------------------------------------------
def run_experiments(num_seeds=NUM_SEEDS):
    rows = []
    for seed in range(num_seeds):
        for cls in (FixedController, AdaptiveController):
            _, m = run_one(seed, cls)
            rows.append({"seed": seed, "controller": cls.name, **m})
    return rows


def summarize(rows):
    out = {}
    for name in ("Traditional", "Adaptive"):
        sel = [r for r in rows if r["controller"] == name]
        out[name] = {k: (float(np.mean([r[k] for r in sel])),
                         float(np.std([r[k] for r in sel])))
                     for k in ("avg_wait", "max_wait", "max_queue",
                               "throughput", "cars_arrived", "cars_served")}
    t = out["Traditional"]["avg_wait"][0]
    a = out["Adaptive"]["avg_wait"][0]
    out["time_saved_pct"] = (t - a) / t * 100.0
    return out


def save_csv(rows, path="results.csv"):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def save_chart(summary, path="results_chart.png", sample_seed=0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    colors = {"Traditional": "#d9534f", "Adaptive": "#2e8b57"}
    for ax, (key, title) in zip(
            axes.flat[:3],
            [("avg_wait", "Average wait per car (s)"),
             ("max_queue", "Max queue length (cars)"),
             ("throughput", "Throughput (cars / min)")]):
        for i, name in enumerate(("Traditional", "Adaptive")):
            mean, std = summary[name][key]
            ax.bar(i, mean, yerr=std, color=colors[name], capsize=5)
            ax.text(i, mean + std, f"{mean:.1f}", ha="center", va="bottom", fontweight="bold")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["Traditional", "Adaptive"])
        ax.set_title(title)
    ax = axes.flat[3]
    for cls in (FixedController, AdaptiveController):
        sim, _ = run_one(sample_seed, cls)
        ax.plot(sim.queue_history.sum(axis=1), label=cls.name,
                color=colors[cls.name], linewidth=1)
    ax.set_title(f"Total cars waiting over time (seed {sample_seed})")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Cars in queue")
    ax.legend()
    fig.suptitle(f"Adaptive saves {summary['time_saved_pct']:.1f}% average waiting time "
                 f"({NUM_SEEDS} seeds)", fontsize=13)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    rows = run_experiments()
    save_csv(rows)
    summary = summarize(rows)
    save_chart(summary)
    print(f"{'Metric':<22}{'Traditional':>16}{'Adaptive':>16}")
    for key, label in [("avg_wait", "Avg wait (s)"), ("max_wait", "Max wait (s)"),
                       ("max_queue", "Max queue (cars)"),
                       ("throughput", "Throughput (cars/min)"),
                       ("cars_served", "Cars served"),
                       ("cars_arrived", "Cars arrived")]:
        print(f"{label:<22}{summary['Traditional'][key][0]:>16.2f}"
              f"{summary['Adaptive'][key][0]:>16.2f}")
    print(f"\nTime saved (avg wait): {summary['time_saved_pct']:.1f}%")
    return summary


if __name__ == "__main__":
    main()
