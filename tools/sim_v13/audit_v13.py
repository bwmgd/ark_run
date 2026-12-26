#!/usr/bin/env python3
"""Hard invariant audit for the v13.0 simulator."""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim_v13 as sim


def main() -> None:
    assert sim.check_wave_monotonicity(), "wave HP not monotonic"
    assert sim.slug_hits_to_kill() == 2, "wave 1 slug must die in 2 hits"
    assert sim.wave_composition_diff() == [], sim.wave_composition_diff()
    assert "swire" in sim.OPS and "shamare" not in sim.OPS
    assert "mechanist" in sim.STRATEGIES and "fuzou" not in sim.STRATEGIES
    assert "id_tag" not in sim.EQUIPS
    assert sim.REFRESH_COST == 1
    assert sim.OP_PRICE == {1: 2, 2: 3, 3: 3, 4: 3, 5: 4, 6: 4}
    assert sim.WAVES[1] == [(0.5, 14.0, "slug", 6), (6.0, 16.0, "runner", 3)]
    assert any(eid == "reaper" for _, _, eid, _ in sim.WAVES[7])
    assert not any(eid == "reaper" for _, _, eid, _ in sim.WAVES[6])

    # Shared fuel: two units point at the same high-tier Aegir fuel.
    shared_units = [
        sim.Unit("u0", "andreana", row=0, col=0, eats="u2"),
        sim.Unit("u1", "specter", row=0, col=1, eats="u2"),
        sim.Unit("u2", "ulpianus", row=1, col=0, eats=None),
    ]
    shared = sim.resolve_devour(shared_units, "u0")
    assert shared["shared"], shared["eaten_by"]
    assert len(shared["eaten_by"]["u2"]) >= 2

    # Cycle: two background units point at each other.
    cycle_units = [
        sim.Unit("u0", "andreana", row=0, col=0, eats="u1"),
        sim.Unit("u1", "specter", row=0, col=1, eats="u0"),
        sim.Unit("u2", "lucilla", row=1, col=0, eats="u1"),
    ]
    cycle = sim.resolve_devour(cycle_units, "u0")
    assert cycle["shared"]
    assert "u0" in cycle["main_chain"]

    s1 = empty = uniq = 0
    total = 0
    justin = gavial = durnar = mech_free = mech_gift = aegir_ev = 0.0
    aegir_end = []
    opp_takes = {1: [], 2: [], 3: []}
    for plv in (1, 2, 3):
        for sid in sim.STRATEGIES:
            for i in range(8):
                r = sim.run_coupled_e2e(sid, plv, 7000 + i)
                total += 1
                assert not math.isnan(r["gold"]) and not math.isnan(r["boss_ttk"])
                assert 0 <= r["blue_hp"] <= sim.STRATEGIES[sid]["hp"]
                if r["s1_fail"]:
                    s1 += 1
                empty += r["empty_rolls"]
                for eid in sim.UNIQUE_EQ:
                    if r["final_equips"].get(eid, 0) >= 2:
                        uniq += 1
                justin += r["justin_triggers"]
                gavial += r["gavial_triggers"]
                durnar += r["durnar_triggers"]
                mech_free += r["mech_free_refreshes"]
                mech_gift += r["mech_gifts"]
                aegir_ev += r["aegir_stack_events"]
                aegir_end.append(r["stacks"])
        for i in range(12):
            r = sim.run_coupled_e2e(list(sim.STRATEGIES)[i % 6], plv, 8100 + plv * 50 + i, mode="opportunistic")
            opp_takes[plv].append(r["bounty_takes"])
    assert empty == 0 and uniq == 0, (empty, uniq)
    n = max(1, total)
    # Stage cadence: Justin/Gavial/Durnar fire at most once per reached stage, never once per wave.
    assert justin / n <= 4.2, justin / n
    assert gavial / n <= 5.2, gavial / n
    assert durnar / n <= 5.2, durnar / n
    # Mechanist free refreshes are 2 per prep, and only Mechanist runs contribute.
    mech_runs = total // 6
    assert mech_free / max(1, mech_runs) <= 10.5, mech_free / max(1, mech_runs)
    print(
        f"AUDIT runs={total} S1F={s1} Empty={empty} UniqueLv2={uniq} "
        f"Monotonic=True Slug=2 WaveDiff=0 "
        f"Justin={justin/n:.2f} Gavial={gavial/n:.2f} Durnar={durnar/n:.2f} "
        f"MechFree={mech_free/max(1, mech_runs):.2f} MechGift={mech_gift/max(1, mech_runs):.2f} "
        f"AegirEvents={aegir_ev/n:.2f} AegirEnd={sum(aegir_end)/len(aegir_end):.1f} "
        f"OppTakes={sum(opp_takes[1])/len(opp_takes[1]):.2f}/"
        f"{sum(opp_takes[2])/len(opp_takes[2]):.2f}/"
        f"{sum(opp_takes[3])/len(opp_takes[3]):.2f}"
    )
    if s1:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
