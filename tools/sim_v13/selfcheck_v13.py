#!/usr/bin/env python3
"""Pre-tuning self-check for the five audit fixes."""
from __future__ import annotations

import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim_v13 as sim


def mean(xs):
    return statistics.mean(xs) if xs else 0.0


def main() -> None:
    diff = sim.wave_composition_diff()
    print("WAVE_DIFF", "EMPTY" if not diff else diff)
    print("W1", sim.WAVES[1])
    print("W6", sim.WAVES[6])
    print("W7", sim.WAVES[7])
    print("MONO", sim.check_wave_monotonicity(), "SLUG", sim.slug_hits_to_kill())
    for plv in (1, 2, 3):
        print("HP", plv, [round(sim.wave_total_hp(w, plv), 1) for w in range(1, 16)])
    s5_lv2 = sim.wave_total_hp(15, 2)
    s5_lv3 = sim.wave_total_hp(15, 3)
    print("S5_HP_RATIO_LV3_LV2", round(s5_lv3 / s5_lv2, 3))

    rows = []
    timeouts = {6: 0, 7: 0}
    for sid in sim.STRATEGIES:
        for i in range(20):
            r = sim.run_coupled_e2e(sid, 2, 4200 + i)
            rows.append(r)
            for w in r["timeout_waves"]:
                if w in timeouts:
                    timeouts[w] += 1
    print("SAMPLE", len(rows))
    print("JUSTIN", round(mean(r["justin_triggers"] for r in rows if r["strat"] == "justin"), 3))
    print("GAVIAL", round(mean(r["gavial_triggers"] for r in rows if r["strat"] == "gavial"), 3))
    print("DURNAR", round(mean(r["durnar_triggers"] for r in rows if r["strat"] == "durnar"), 3))
    print("JUSTIN_ALL", round(mean(r["justin_triggers"] for r in rows), 3))
    mech = [r for r in rows if r["strat"] == "mechanist"]
    print("MECH_FREE", round(mean(r["mech_free_refreshes"] for r in mech), 3))
    print("MECH_GIFT", round(mean(r["mech_gifts"] for r in mech), 3))
    print("AEGIR_EVENTS", round(mean(r["aegir_stack_events"] for r in rows), 3))
    cleared = [r for r in rows if r["cleared"]] or rows
    print("AEGIR_END", round(mean(r["stacks"] for r in cleared), 1))
    durnar_end = [r["stacks"] for r in rows if r["strat"] == "durnar" and r["cleared"]]
    print("DURNAR_AEGIR_END", round(mean(durnar_end), 1) if durnar_end else 0.0)
    print("TIMEOUT_W6", timeouts[6], "TIMEOUT_W7", timeouts[7])

    for plv in (1, 2, 3):
        takes = []
        kills = []
        for i in range(60):
            r = sim.run_coupled_e2e(list(sim.STRATEGIES)[i % 6], plv, 9100 + plv * 40 + i, mode="opportunistic")
            takes.append(r["bounty_takes"])
            kills.append(r["bounty_kills"])
        print(f"OPP_LV{plv}", round(mean(takes), 3), round(mean(kills), 3))


if __name__ == "__main__":
    main()
