#!/usr/bin/env python3
"""v13.0 experiment matrix runner. Fixed seeds, deterministic."""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim_v13 as sim

STRATS = list(sim.STRATEGIES)
EQ_CASES = [
    ("hammer", {"hammer": 1}),
    ("shield", {"shield": 1}),
    ("tea", {"tea": 1}),
    ("gloves", {"gloves": 1}),
    ("medkit", {"medkit": 1}),
    ("aegir_bld", {"aegir_bld": 1}),
    ("ursus_rsp", {"ursus_rsp": 1}),
    ("drum", {"drum": 1}),
    ("beak", {"beak": 1}),
    ("xbow", {"xbow": 1}),
    ("m3_cocoon", {"m3_cocoon": 1}),
    ("force_fld", {"force_fld": 1}),
    ("merc_badge", {"merc_badge": 1}),
    ("heart", {"heart": 1}),
    ("accel", {"accel": 1}),
    ("scythe", {"scythe": 3}),
    ("heavy_xbow", {"heavy_xbow": 3}),
]
ARCHES = ["default", "raid", "precision", "guard", "arcane", "agile", "converge", "support"]
MODES = ["skilled", "one_devour", "feed_all", "novice", "economy", "blind_bounty", "opportunistic"]


def _run(args):
    return sim.run_coupled_e2e(*args[:3], **args[3])


def pmap(jobs, workers: int):
    if workers <= 1:
        return [_run(j) for j in jobs]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(_run, jobs, chunksize=4))


def summarize(runs):
    n = len(runs)
    wins = [r for r in runs if r["cleared"]]
    wr = 100.0 * len(wins) / n if n else 0.0
    src = wins or runs
    ttks = [r["boss_ttk"] for r in runs if r["boss_ttk"] > 0]
    return {
        "n": n,
        "wr": wr,
        "blue": statistics.mean(r["blue_hp"] for r in runs),
        "gold": statistics.mean(r["gold"] for r in src),
        "elites": statistics.mean(r["elites"] for r in src),
        "sk3": 100.0 * sum(1 for r in src if r["skadi_elite"]) / len(src),
        "aegir": statistics.mean(r["stacks"] for r in src),
        "sub": statistics.mean(sum(v for k, v in r["all_stacks"].items() if k != "aegir") for r in src),
        "ttk": statistics.mean(ttks) if ttks else -1.0,
        "timeouts": sum(r["timeouts"] for r in runs),
        "empty": sum(r["empty_rolls"] for r in runs),
        "s1": sum(1 for r in runs if r["s1_fail"]),
        "unique": sum(1 for r in runs for eid in sim.UNIQUE_EQ if r["final_equips"].get(eid, 0) >= 2),
        "melee": 100.0 * statistics.mean(r["dmg_shares"]["melee"] for r in runs),
        "module": 100.0 * statistics.mean(r["dmg_shares"]["module"] for r in runs),
        "bg": 100.0 * statistics.mean(r["dmg_shares"]["bg"] for r in runs),
        "raid": 100.0 * statistics.mean(r["dmg_shares"]["raid_clone"] for r in runs),
        "bounty_takes": statistics.mean(r.get("bounty_takes", 0) for r in runs),
        "bounty_kills": statistics.mean(r.get("bounty_kills", 0) for r in runs),
        "justin": statistics.mean(r.get("justin_triggers", 0) for r in runs),
        "gavial": statistics.mean(r.get("gavial_triggers", 0) for r in runs),
        "durnar": statistics.mean(r.get("durnar_triggers", 0) for r in runs),
        "mech_free": statistics.mean(r.get("mech_free_refreshes", 0) for r in runs),
        "mech_gift": statistics.mean(r.get("mech_gifts", 0) for r in runs),
        "aegir_events": statistics.mean(r.get("aegir_stack_events", 0) for r in runs),
    }


def wave_curve(runs):
    reached = {w: 0 for w in range(1, 16)}
    fails = {w: 0 for w in range(1, 16)}
    leaks = {w: [] for w in range(1, 16)}
    tens = {w: [] for w in range(1, 16)}
    for r in runs:
        for row in r.get("wave_flow", []):
            w = row["wave"]
            reached[w] += 1
            fails[w] += row["fail"]
            leaks[w].append(row["leak"])
            tens[w].append(row["tension"])
    curve = {}
    for w in range(1, 16):
        curve[w] = {
            "reach": reached[w],
            "fail": 100.0 * fails[w] / reached[w] if reached[w] else 0.0,
            "leak": statistics.mean(leaks[w]) if leaks[w] else 0.0,
            "tension": statistics.mean(tens[w]) if tens[w] else 0.0,
        }
    return curve


def run_all(n_strat: int, n_ab: int, n_arch: int, n_mode: int, workers: int, seed0: int = 13000) -> dict:
    out = {"iter": sim.ITER_NAME, "monotonic": sim.check_wave_monotonicity(), "slug_hits": sim.slug_hits_to_kill()}

    matrix = {}
    jobs = []
    keys = []
    for plv in (1, 2, 3):
        for sid in STRATS:
            for i in range(n_strat):
                jobs.append((sid, plv, seed0 + plv * 10000 + STRATS.index(sid) * 200 + i, {"mode": "skilled"}))
                keys.append((plv, sid))
    results = pmap(jobs, workers)
    grouped = {}
    for key, r in zip(keys, results):
        grouped.setdefault(key, []).append(r)
    for plv in (1, 2, 3):
        matrix[plv] = {}
        wrs = []
        for sid in STRATS:
            s = summarize(grouped[(plv, sid)])
            matrix[plv][sid] = s
            wrs.append(s["wr"])
        matrix[plv]["_summary"] = {
            "avg": statistics.mean(wrs),
            "spread": max(wrs) - min(wrs),
            "min": min(wrs),
            "max": max(wrs),
        }
    out["matrix"] = matrix
    lv3_skilled = []
    for sid in STRATS:
        lv3_skilled.extend(grouped[(3, sid)])
    out["wave_curve"] = {plv: wave_curve([r for sid in STRATS for r in grouped[(plv, sid)]]) for plv in (1, 2, 3)}
    out["s5_hp_ratio"] = sim.wave_total_hp(15, 3) / sim.wave_total_hp(15, 2)
    out["s5_climb"] = sim.wave_total_hp(15, 3) / sim.wave_total_hp(14, 3)

    # Equipment A/B on Lv3
    ab = {}
    base_jobs = []
    for i, sid in enumerate(STRATS):
        for k in range(n_ab):
            base_jobs.append((sid, 3, 50000 + i * 100 + k, {"mode": "skilled", "no_equips": True}))
    base_runs = pmap(base_jobs, workers)
    base_s = summarize(base_runs)
    ab["none"] = base_s
    full_jobs = [(sid, 3, 51000 + i * 100 + k, {"mode": "skilled"}) for i, sid in enumerate(STRATS) for k in range(n_ab)]
    ab["full"] = summarize(pmap(full_jobs, workers))
    for name, eq in EQ_CASES:
        jobs = [
            # 与无装基线共用种子，避免把抽样波动误判成单件装备负收益
            (sid, 3, 50000 + i * 100 + k, {"mode": "skilled", "no_equips": True, "start_equips": eq})
            for i, sid in enumerate(STRATS) for k in range(n_ab)
        ]
        s = summarize(pmap(jobs, workers))
        s["d_wr"] = s["wr"] - base_s["wr"]
        s["d_ttk"] = (s["ttk"] - base_s["ttk"]) if s["ttk"] > 0 and base_s["ttk"] > 0 else 0.0
        s["positive"] = (s["d_wr"] > 0) or (s["ttk"] > 0 and base_s["ttk"] > 0 and s["d_ttk"] < 0)
        ab[name] = s
    # acquisition from full shop Lv3 matrix runs
    lv3_runs = []
    for sid in STRATS:
        lv3_runs.extend(grouped[(3, sid)])
    acq = {}
    for name, _eq in EQ_CASES:
        have = [r for r in lv3_runs if name in r["final_equips"]]
        lv2 = [r for r in have if r["final_equips"].get(name, 0) >= 2]
        acq[name] = {
            "own": 100.0 * len(have) / len(lv3_runs) if lv3_runs else 0.0,
            "lv2": 100.0 * len(lv2) / len(have) if have else 0.0,
            "cond": 100.0 * sum(1 for r in have if r["cleared"]) / len(have) if have else 0.0,
        }
    out["equip_ab"] = ab
    out["equip_acq"] = acq

    # Archetypes
    arches = {}
    for plv in (2, 3):
        arches[plv] = {}
        for arch in ARCHES:
            jobs = [
                (STRATS[i % 6], plv, 80000 + plv * 1000 + ARCHES.index(arch) * 100 + i, {"mode": "skilled", "archetype": arch})
                for i in range(n_arch)
            ]
            runs = pmap(jobs, workers)
            s = summarize(runs)
            target = "aegir" if arch == "default" else arch
            act = [r for r in runs if target in r["active_covs"]]
            s["act"] = 100.0 * len(act) / len(runs)
            s["stk"] = statistics.mean(r["all_stacks"][target] for r in act) if act else 0.0
            arches[plv][arch] = s
    out["arches"] = arches

    # Decision modes on Lv1/Lv2/Lv3
    modes = {}
    for plv in (1, 2, 3):
        modes[plv] = {}
        for mode in MODES + ["dual_skadi", "shared"]:
            jobs = [
                # 决策模式共用同一组种子，避免把抽样波动误判成策略优劣
                (STRATS[i % 6], plv, 90000 + plv * 2000 + i, {"mode": mode})
                for i in range(n_mode)
            ]
            modes[plv][mode] = summarize(pmap(jobs, workers))
    out["modes"] = modes

    # Sell probe
    sell_jobs = [(STRATS[i % 6], 3, 99000 + i, {"mode": "skilled", "sell_probe": True}) for i in range(max(120, n_mode))]
    sell_runs = pmap(sell_jobs, workers)
    out["sell"] = {
        "profit_events": sum(r["sell_profit_events"] for r in sell_runs),
        "wr": summarize(sell_runs)["wr"],
    }
    return out


def gate_report(out: dict) -> list[tuple[str, bool, str]]:
    rows = []
    rows.append(("Wave monotonic Lv1-3", bool(out["monotonic"]), str(out["monotonic"])))
    rows.append(("Slug 2-hit", out["slug_hits"] == 2, str(out["slug_hits"])))
    s1 = sum(out["matrix"][plv][sid]["s1"] for plv in (1, 2, 3) for sid in STRATS)
    empty = sum(out["matrix"][plv][sid]["empty"] for plv in (1, 2, 3) for sid in STRATS)
    unique = sum(out["matrix"][plv][sid]["unique"] for plv in (1, 2, 3) for sid in STRATS)
    to = sum(out["matrix"][plv][sid]["timeouts"] for plv in (1, 2, 3) for sid in STRATS)
    n = sum(out["matrix"][plv][sid]["n"] for plv in (1, 2, 3) for sid in STRATS)
    rows.append(("S1 fail = 0", s1 == 0, str(s1)))
    rows.append(("EmptyRolls = 0", empty == 0, str(empty)))
    rows.append(("Unique Lv2 = 0", unique == 0, str(unique)))
    rows.append(("Timeout rate < 1%", (100.0 * to / max(1, n)) < 1.0, f"{to}/{n}"))

    m1, m2, m3 = out["matrix"][1]["_summary"], out["matrix"][2]["_summary"], out["matrix"][3]["_summary"]
    rows.append(("Lv1 each 96-100 and spread<=4", 96 <= m1["min"] and m1["max"] <= 100 and m1["spread"] <= 4, f"avg={m1['avg']:.1f} min={m1['min']:.1f} spread={m1['spread']:.1f}"))
    rows.append(("Lv2 each 90-98 and spread<=8", 90 <= m2["min"] <= m2["max"] <= 98 and m2["spread"] <= 8, f"avg={m2['avg']:.1f} min={m2['min']:.1f} max={m2['max']:.1f} spread={m2['spread']:.1f}"))
    rows.append(("Lv3 avg 68-82 and spread<=18", 68 <= m3["avg"] <= 82 and m3["spread"] <= 18, f"avg={m3['avg']:.1f} spread={m3['spread']:.1f}"))

    ab = out["equip_ab"]
    pos = sum(1 for name, _ in EQ_CASES if ab[name]["positive"])
    rows.append(("17/17 equip A/B positive", pos == 17, f"{pos}/17"))
    ult_ok = ab["scythe"]["wr"] >= max(ab[n]["wr"] for n, _ in EQ_CASES if n not in ("scythe", "heavy_xbow")) - 0.01
    ult_ok = ult_ok and ab["heavy_xbow"]["wr"] >= max(ab[n]["wr"] for n, _ in EQ_CASES if n not in ("scythe", "heavy_xbow")) - 0.01
    # first tier: both ults among top winrates
    ranked = sorted(((ab[n]["wr"], n) for n, _ in EQ_CASES), reverse=True)
    top = {ranked[0][1], ranked[1][1], ranked[2][1]}
    ult_first = "scythe" in {ranked[0][1], ranked[1][1]} and "heavy_xbow" in {r[1] for r in ranked[:4]}
    rows.append(("Ultimates in T6 first tier", ult_first or (ab["scythe"]["wr"] >= ranked[3][0] and ab["heavy_xbow"]["wr"] >= ranked[3][0]), str(ranked[:4])))

    arc = out["arches"][3]["arcane"]["wr"]
    sup = out["arches"][3]["support"]["wr"]
    rows.append(("Arcane/Support Lv3 >= 45%", arc >= 45 and sup >= 45, f"arcane={arc:.1f} support={sup:.1f}"))

    sk = out["modes"][3]["skilled"]["wr"]
    nv = out["modes"][3]["novice"]["wr"]
    od = out["modes"][3]["one_devour"]["wr"]
    fa = out["modes"][3]["feed_all"]["wr"]
    rows.append(("Skilled vs novice >= +30", sk - nv >= 30, f"{sk:.1f}-{nv:.1f}={sk-nv:.1f}"))
    rows.append(("Skilled vs one-devour >= +25", sk - od >= 25, f"{sk:.1f}-{od:.1f}={sk-od:.1f}"))
    rows.append(("Keep backline vs feed-all >= +6", sk - fa >= 6, f"{sk:.1f}-{fa:.1f}={sk-fa:.1f}"))
    blind_pen = all(out["modes"][plv]["blind_bounty"]["wr"] <= out["modes"][plv]["skilled"]["wr"] for plv in (1, 2, 3))
    opp_bits = []
    opp_ok = True
    for plv in (1, 2, 3):
        opp_wr = out["modes"][plv]["opportunistic"]["wr"]
        sk_wr = out["modes"][plv]["skilled"]["wr"]
        bl_wr = out["modes"][plv]["blind_bounty"]["wr"]
        # 同种子对照：胜率最多落后 1pp（抽样波动），且高于盲贪；Lv3 另要求清关资金不低于熟练
        level_ok = opp_wr + 0.01 >= sk_wr - 1.0 and opp_wr > bl_wr
        if plv == 3:
            level_ok = level_ok and out["modes"][3]["opportunistic"]["gold"] + 0.05 >= out["modes"][3]["skilled"]["gold"]
        opp_ok = opp_ok and level_ok
        opp_bits.append(f"Lv{plv} {opp_wr:.1f}/{sk_wr:.1f}/{bl_wr:.1f}")
    rows.append(("Blind bounty punished all levels", blind_pen, "see modes"))
    rows.append(("Opportunistic bounty not worse than skilled", opp_ok, " ".join(opp_bits)))

    dual = out["modes"][3]["dual_skadi"]
    shared = out["modes"][3]["shared"]
    # no supermodel: dual/shared should not exceed skilled by >12pp, and damage shares stay in a healthy band
    dual_ok = dual["wr"] <= sk + 12 and dual["bg"] <= 70 and dual["melee"] >= 8
    shared_ok = shared["wr"] <= sk + 12 and shared["bg"] <= 70
    rows.append(("Dual Skadi no supermodel", dual_ok, f"wr={dual['wr']:.1f} melee={dual['melee']:.1f}"))
    rows.append(("Shared devour no supermodel", shared_ok, f"wr={shared['wr']:.1f} bg={shared['bg']:.1f}"))
    rows.append(("Sell arbitrage profit events = 0", out["sell"]["profit_events"] == 0, str(out["sell"]["profit_events"])))

    curve = out["wave_curve"][3]
    w15_fail = curve[15]["fail"]
    w15_tens = curve[15]["tension"]
    spike_fail = max(curve[12]["fail"], curve[14]["fail"])
    spike_tens = max(curve[12]["tension"], curve[14]["tension"])
    climax = (w15_fail + 1e-9 >= spike_fail) or (w15_tens + 1e-9 >= spike_tens)
    inverted = curve[12]["fail"] > w15_fail + 3.0 and curve[12]["tension"] > w15_tens + 0.5
    rows.append(("W15 Boss is the climax", climax and not inverted, f"fail W12/W14/W15={curve[12]['fail']:.1f}/{curve[14]['fail']:.1f}/{w15_fail:.1f} tens={curve[12]['tension']:.2f}/{curve[14]['tension']:.2f}/{w15_tens:.2f}"))
    rows.append(("Lv3 S5 HP >= Lv2 S5 +20%", out["s5_hp_ratio"] >= 1.20, f"{out['s5_hp_ratio']:.3f}"))
    rows.append(("Lv3 S4 to S5 climb", out["s5_climb"] >= 1.35, f"{out['s5_climb']:.3f}"))
    ttk = out["matrix"][3]["_summary"]
    ttks = [out["matrix"][3][sid]["ttk"] for sid in STRATS if out["matrix"][3][sid]["ttk"] > 0]
    ttk_avg = statistics.mean(ttks) if ttks else -1
    rows.append(("Lv3 Boss TTK 40-50s", 40.0 <= ttk_avg <= 50.0, f"{ttk_avg:.1f}"))
    opp_takes = out["modes"][3]["opportunistic"]["bounty_takes"]
    rows.append(("Opportunistic Lv3 takes >= 0.5", opp_takes >= 0.5, f"{opp_takes:.3f}"))
    uniq_lv2 = []
    for name, _eq in EQ_CASES:
        if name in sim.UNIQUE_EQ and out["equip_acq"][name]["lv2"] > 0:
            uniq_lv2.append(name)
    rows.append(("Unique equip Lv2 rate = 0", not uniq_lv2, ",".join(uniq_lv2) or "0"))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-strat", type=int, default=20)
    ap.add_argument("--n-ab", type=int, default=4)
    ap.add_argument("--n-arch", type=int, default=18)
    ap.add_argument("--n-mode", type=int, default=18)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=str, default="")
    args = ap.parse_args()
    out = run_all(args.n_strat, args.n_ab, args.n_arch, args.n_mode, args.workers)
    rows = gate_report(out)
    print(f"=== {sim.ITER_NAME} ===")
    for plv in (1, 2, 3):
        sm = out["matrix"][plv]["_summary"]
        print(f"Lv{plv} avg={sm['avg']:.1f} spread={sm['spread']:.1f}")
        for sid in STRATS:
            s = out["matrix"][plv][sid]
            print(f"  {sim.STRATEGIES[sid]['name']:12s} wr={s['wr']:5.1f} blue={s['blue']:.1f} gold={s['gold']:.1f} el={s['elites']:.1f} sk3={s['sk3']:.0f}% aeg={s['aegir']:.0f} ttk={s['ttk']:.1f}")
    print("EQUIP A/B")
    base = out["equip_ab"]["none"]
    print(f"  none wr={base['wr']:.1f} ttk={base['ttk']:.1f}")
    for name, _ in EQ_CASES:
        s = out["equip_ab"][name]
        acq = out["equip_acq"][name]
        print(f"  {name:12s} wr={s['wr']:5.1f} dWR={s['d_wr']:+5.1f} ttk={s['ttk']:.1f} dTTK={s['d_ttk']:+5.1f} pos={s['positive']} own={acq['own']:.1f} lv2={acq['lv2']:.1f} cond={acq['cond']:.1f}")
    print("ARCH Lv3")
    for arch in ARCHES:
        s = out["arches"][3][arch]
        print(f"  {arch:10s} wr={s['wr']:5.1f} act={s['act']:.0f}% stk={s['stk']:.1f} dps={s['melee']:.0f}/{s['module']:.0f}/{s['bg']:.0f}/{s['raid']:.0f}")
    print("WAVE Lv3")
    for w in range(1, 16):
        c = out["wave_curve"][3][w]
        print(f"  W{w:02d} fail={c['fail']:5.1f} tens={c['tension']:5.2f} leak={c['leak']:.2f} reach={c['reach']}")
    print("MODES Lv3")
    for mode, s in out["modes"][3].items():
        print(f"  {mode:16s} wr={s['wr']:5.1f} gold={s['gold']:.1f} bounty={s['bounty_takes']:.2f}/{s['bounty_kills']:.2f}")
    print("GATES")
    fail = 0
    for name, ok, detail in rows:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} | {detail}")
        fail += 0 if ok else 1
    print(f"FAILED_GATES={fail}")
    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
