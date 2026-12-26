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
    assert "swire" in sim.OPS and "shamare" not in sim.OPS
    assert "mechanist" in sim.STRATEGIES and "fuzou" not in sim.STRATEGIES
    assert "id_tag" not in sim.EQUIPS
    assert sim.REFRESH_COST == 1
    assert sim.OP_PRICE == {1: 2, 2: 3, 3: 3, 4: 3, 5: 4, 6: 4}

    # Raster devour: main immune, shared target allowed, no crash on cycle
    units = [
        sim.Unit("u0", "andreana", row=0, col=0, eats="u1"),
        sim.Unit("u1", "specter", row=0, col=1, eats="u0"),
        sim.Unit("u2", "lucilla", row=1, col=0, eats="u1"),
    ]
    info = sim.resolve_devour(units, "u0")
    assert info["shared"]
    assert "u0" in info["main_chain"]

    s1 = empty = uniq = 0
    total = 0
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
    assert empty == 0 and uniq == 0, (empty, uniq)
    # S1 fail is a balance invariant; audit reports it rather than hiding it.
    print(f"AUDIT runs={total} S1F={s1} Empty={empty} UniqueLv2={uniq} Monotonic=True Slug=2")
    if s1:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
