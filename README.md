# Traffic Signal Simulation: Traditional vs Adaptive

A pure-Python simulation of a 4-way intersection (North, South, East, West) that compares a
**traditional fixed-timer** signal with an **adaptive** signal that gives green to the lane with the
most waiting cars. Both run on identical random traffic, so the comparison is fair.

## Website version

Open `index.html` in any browser (double-click it, or use the VS Code "Live Server" extension). It runs both
signals side by side with sliders for traffic per lane. It is plain HTML/JavaScript, no install needed.

For **Lahore route mode**, run the local standard-library server from PowerShell in this folder:

```powershell
python web_server.py
```

Open `http://127.0.0.1:8765/map_mode.html`, then select **Google API settings** to enter a Google Routes API
key. Enable billing and the Routes API in Google Cloud, and restrict the key to that API. The key stays in the
local server's memory until cleared or the server stops; it is not saved to browser storage or project files.
When live Google route data is available, the traditional forecast is anchored to its traffic-aware ETA, and the adaptive forecast applies
the modeled signal-delay difference relative to the traditional plan. Without live Google data, estimates use
the user-provided 50-minute screenshot reference as the traditional baseline and adjust adaptive by the modeled
signal-delay difference. That screenshot covers 22.1 km from near Mayo Hospital, not the Regal Chowk route, so
the fallback is not a route-matched comparison. If neither Google source is available, estimates use route
distance at the lower of the road-speed limit (default 60 km/h) and adjustable estimated average moving speed
(default 40 km/h), plus modeled signal delay. Forecasts use 20 paired one-hour scenarios, followed by up to one
hour of queue drain. Each pair gets the same route-entry and cross-road arrivals; main-road traffic then propagates
between signals based on each controller's departures and estimated link travel times. The default rush-hour
demand is 18 main-road entry and 8 cross-road cars/minute. Main-road demand exceeds the fixed plan's estimated
13.6 cars/minute per-approach capacity but remains below the coordinated plan's modeled main-road capacity.
Use **Restore rush-hour demand (18 / 8)** to reapply these values after
changing the sliders. The page shows moving-time and signal-delay components plus the adaptive-vs-traditional difference.
The fixed plan uses simultaneous 30-second phases. Green-wave coordination uses a 141-second cycle with 90
seconds main green, 45 seconds cross green and 3-second clearances; each signal's main-green window is offset
by estimated travel time from the previous signal at the selected average speed. Green durations are scheduled,
not changed in response to live queues. Its modeled combined capacity is about 28.7 cars/minute. Higher loads
remain available through the sliders; above modeled capacity, adaptive is not guaranteed to outperform fixed timing.
Arrival-clock predictions are calculated at
departure/reset and held until the next reset, while live queue statistics continue updating. If the Google API is unavailable, the page displays the
user-provided screenshot reference (50 min, 22.1 km); that snapshot starts near Mayo Hospital and does not match
the simulator's Regal Chowk origin. If Google is unavailable, it may be used as an ETA baseline; the route itself
falls back to OSRM/OpenStreetMap, which does not include live traffic. Traffic arrivals are randomized on page load
and whenever **New traffic / reset** is clicked; both
controllers receive matching route-entry and cross-road arrivals; downstream main arrivals follow each
controller's own upstream flow. Rush-hour demand (18 / 8) is the default on every page load and can be restored
with its button after changing the sliders: main-road entry demand exceeds fixed-plan capacity but remains below
the green-wave plan's modeled main-road capacity. Across
20 paired seeds, green-wave coordination reduced modeled total route time by about 30% against the 40 km/h
route baseline. This is a simulation result, not a measured real-world saving; the 50-minute screenshot fallback
is a different route and should not be treated as a calibrated comparison. These are not calibrated real-world
predictions; mapped signals may be unavailable and shown locations can be illustrative.
To host it free: push to GitHub, then Settings > Pages > Deploy from branch `main` / root.

## Smart road with two intersections (corridor.html)

Open `corridor.html` in a browser. A main road with two lights (A and B) and side streets. A smart rule-based
system (not AI) is compared with old fixed timers on identical traffic. It opens side by side: old fixed timers on the left, smart system on the right (turn a phone sideways). Tap **Follow** in the bottom bar for a third-person view from behind one car driving through both lights, in the old and smart systems at once. Test results are in `1_Results_Report.pdf`; how it works and how to upload it to GitHub is in `2_How_It_Works_and_GitHub_Guide.pdf`.

Smart system rules: keep the main road green; give side streets green when cars are waiting (or one has waited
over 40 s); always show a 3 s yellow; when an ambulance is 12 s away, cut a side green short and hold the main
road green until it passes. The old timers use a fixed 60 s cycle and give no priority to ambulances.

## Run it

```bash
pip install -r requirements.txt
python simulation.py            # runs 20 seeds, writes results.csv + results_chart.png
python animation.py             # writes traffic_animation.gif (side-by-side)
python tests/test_simulation.py # or: pytest -v
```

## How it works

| Item | Setting |
|---|---|
| Time step | 1 second, 3600 steps (1 hour) |
| Arrival rates (cars/s) | N 0.10, S 0.06, E 0.08, W 0.03 (Poisson, uneven on purpose) |
| Discharge | 1 car every 2 s on the green lane |
| Yellow | 3 s between every switch, nobody moves |
| Seeds | 20 (same arrivals for both controllers per seed) |

**Traditional:** 30 s green per lane in fixed rotation, whether or not cars are waiting.

**Adaptive:**
- Next green goes to the lane with the most waiting cars.
- Green ends early if its queue empties; maximum green is 60 s (minimum 10 s applies before a lane can be cut short for a starving one).
- Lanes with no cars are skipped. If no one is waiting, the current lane stays green.
- Anti-starvation: a lane whose first car has waited over 120 s is served next.

**Metrics.** Cars still queued at the end of the hour are counted with the time they have waited so far,
so a controller cannot look better by leaving cars behind.

## Results (average of 20 seeds)

| Metric | Traditional | Adaptive |
|---|---|---|
| Average wait per car | 54.2 s | 7.1 s |
| Maximum wait | 168.7 s | 52.3 s |
| Maximum queue (one lane) | 19.5 cars | 5.2 cars |
| Throughput | 15.6 cars/min | 15.9 cars/min |
| Cars served / arrived | 938 / 954 | 952 / 954 |

**Time saved (average wait): 86.9%.** Per seed the saving ranged from 84.3% to 90.2%.

## Sanity checks

- **Little's law:** average wait computed from queue lengths matches the per-car wait exactly (54.19 s and 7.08 s).
- **Load sensitivity** (10 seeds, all rates scaled): 0.5x load saves 90%, 1.2x saves 90%, 1.5x saves 92%.
- **Why the saving is so large:** traffic is well below capacity, and the fixed timer wastes green on empty lanes
  and makes every lane wait through ~100 s of red. A real adaptive signal would be less ideal than this model
  (detector errors, pedestrian phases, minimum clearance times), so treat the figure as an upper bound.

## Limitations

- One lane at a time (no simultaneous N+S phases, no turning movements).
- Instant detection of queue lengths, no startup lost time, constant discharge rate.
- The baseline is a simple 30 s fixed timer. A well-tuned timer would narrow the gap.

## Files

`1_Results_Report.pdf` | `2_How_It_Works_and_GitHub_Guide.pdf` | `index.html` (single intersection web app) | `map_mode.html` (Lahore OSM route comparison) | `corridor.html` (two-intersection road) | `simulation.py` (model, controllers, experiments) | `animation.py` | `tests/test_simulation.py` |
`results.csv` | `results_chart.png` | `traffic_animation.gif` | `summary.md`

## Is it AI?

No. Both controllers are plain rule-based code (if/else rules on queue counts). There is no machine learning.
A natural upgrade is reinforcement learning (e.g. Q-learning) that learns when to switch from experience.

## VS Code and GitHub

1. Unzip, then File > Open Folder > `traffic_signal_sim`.
2. Terminal (Ctrl+`): `pip install -r requirements.txt`, then `python simulation.py`.
3. Create an empty repository on github.com (no README), then in the terminal:

```bash
git init
git add .
git commit -m "Traffic signal simulation"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/traffic-signal-sim.git
git push -u origin main
```
