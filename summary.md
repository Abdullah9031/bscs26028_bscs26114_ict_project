# Adaptive vs Traditional Traffic Signal: One-Page Summary

**Goal:** show that a signal that reacts to queue sizes cuts waiting time compared with a fixed timer.

**Setup:** 4-way intersection, 1 hour simulated, uneven random traffic (N 0.10, S 0.06, E 0.08, W 0.03 cars/s),
1 car released every 2 s on green, 3 s yellow. 20 random seeds, identical traffic for both controllers.

**Controllers**
- Traditional: 30 s green per lane, in rotation.
- Adaptive: green to the lane with the most cars; ends early when the queue empties; max 60 s; lanes
  waiting over 120 s are served next.

## Key numbers

| | Traditional | Adaptive |
|---|---|---|
| Average wait | 54.2 s | **7.1 s** |
| Worst wait | 168.7 s | 52.3 s |
| Longest queue | 19.5 cars | 5.2 cars |
| Throughput | 15.6 /min | 15.9 /min |

## **Time saved: 86.9%** (range 84% to 90% across seeds)

## Why it works
The fixed timer gives green to empty lanes and makes busy lanes wait through long reds. The adaptive
controller never spends green on a lane with no cars.

## Validation
7 automated tests (yellow always between switches, one green at a time, no departures on red, same seed gives
same arrivals, no starvation, adaptive beats fixed) all pass. Wait times cross-checked with Little's law.

## Caveats
Idealised model: instant detection, no turns or pedestrian phases, simple baseline. Real-world savings are
typically lower; present 87% as the result for this model, not a field prediction.
