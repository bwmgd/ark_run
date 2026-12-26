#!/usr/bin/env python3
"""Deterministic v13.0 fully-coupled 15-wave simulator for 斯卡蒂快跑 (ark_run).

Rules source of truth: design/roster-and-numbers-v1.md (v13.0).
This module does not import or patch tools/sim_v12_ref/.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import random
from typing import Iterable

# =============================================================================
# Tunable parameters (surgical knobs only; core rules stay locked)
# =============================================================================
ITER_NAME = "v13.0-audit-final"
# Opportunistic bounty window. Tuned so fair-weather takes stay frequent without giving up the skilled baseline.
OPP_WAVES = (4, 5, 7, 8)
OPP_HP = 0.94

REFRESH_COST = 1
VOUCHER_COST = 2
EQUIP_SELL_GOLD = 1
SWARM_KILLS_PER_GOLD = 28
ELITE_STAT_MULT = 1.45
ELITE_SKILL_MULT = 1.30
SKADI_ELITE_STAT_MULT = 1.75
SKADI_ELITE_DEF_MULT = 1.50
CHAIN_DECAY = 0.70
HEAD_MODULE = 1.00
FUEL_MODULE = 0.40
MAIN_ATK_ABSORB = 0.55
AEGIR_BG_SYNERGY = 0.021
FINITE_POOL = {1: 5, 2: 5, 3: 5, 4: 5, 5: 4, 6: 3}
OP_PRICE = {1: 2, 2: 3, 3: 3, 4: 3, 5: 4, 6: 4}
EQUIP_SLOTS = {1: 2, 2: 3, 3: 4, 4: 5, 5: 6}
DEPLOY_CAP = {1: 1, 2: 4, 3: 6, 4: 7, 5: 8}
EQUIP_OFFERS = {1: 1, 2: 1, 3: 2, 4: 2, 5: 2}
PREP_GOLD = {1: 6, 2: 5, 3: 4, 4: 3, 5: 0}
SHOP_ODDS = {
    1: {1: 1.00},
    2: {1: 0.55, 2: 0.45},
    3: {1: 0.25, 2: 0.40, 3: 0.35},
    4: {1: 0.12, 2: 0.23, 3: 0.33, 4: 0.32},
    5: {1: 0.03, 2: 0.08, 3: 0.16, 4: 0.24, 5: 0.27, 6: 0.22},
}
PREP5_ODDS = {1: 0.02, 2: 0.05, 3: 0.12, 4: 0.20, 5: 0.31, 6: 0.30}
COMBO_WEIGHT = 1.35
ADV_WEIGHT = 1.45
MECH_SHOP_WEIGHT = 1.40
NORMAL_LIMIT = 60.0
BOSS_LIMIT = 75.0
DT = 0.25

# Swire calibration starts (document marked 待推演细化数值)
SWIRE_MOD_CD = 2.40
SWIRE_MOD_MULT = 1.65
SWIRE_SLOW = 0.25
SWIRE_SHRED = 0.15
SWIRE_ULT_SP = 16.0
SWIRE_ULT_MULT = 12.4
SWIRE_ULT_TARGETS = 6
SWIRE_ULT_FRAGILE = 0.22
SWIRE_ULT_SLOW = 0.30
SWIRE_GOLD = 1
SWIRE_GOLD_ELITE = 2

# Mechanist overload per counted piece. Start from v13.0 draft; free refresh is per prep.
MECH_ATK_PER = 0.095
MECH_ASPD_PER = 10.0
MECH_SHIELD = 0.15
MECH_DUR = 8.0
MECH_CD = 32.0
MECH_FREE_EQ_REFRESH = 2

# Strategy numbers start from the v13.0 draft. Last-round cuts compensated for cadence bugs.
JUSTIN_MIN_GOLD = 2
JUSTIN_MAX_GOLD = 5
JUSTIN_HIGH_CD = 5
GOLIATH_SHIELD_ATK = 0.22
GAVIAL_REVIVES = 2
GAVIAL_PERM_CAP = 0.20
GAVIAL_RAGE_DUR = 10.0
GAVIAL_RAGE_ATK = 0.35
GAVIAL_RAGE_ASPD = 25.0
DURNAR_STACKS = 5
DURNAR_SHIELD = 0.32
DURNAR_DUR = 12.0
DURNAR_SLOW = 0.35
DURNAR_FRAGILE = 0.25
DURNAR_DEBUFF_DUR = 6.0
QUINTUS_CD = 26.0
QUINTUS_ARTS = 2.15
QUINTUS_ATK = 0.64
QUINTUS_ATK_DUR = 6.0

# Star-gate weights (mechanism + numeric + bounty)
GATE_WEIGHTS = {
    "strike": 2.55,
    "slash": 1.85,
    "mod_cd": 1.35,
    "ult_ext": 1.10,
    "shred": 1.72,
    "bg_sp": 1.30,
    "atk": 1.72,
    "aspd": 1.48,
    "gold": 0.70,
    "repair": 0.70,
    "aegir": 1.20,
    "subcov": 1.05,
    "bounty": 2.90,
}
STAGE1_STRIKE_BONUS = 2.80

PROTOCOL_HP = {
    1: {1: 1.00, 2: 0.82, 3: 0.86, 4: 0.92, 5: 1.02},
    2: {1: 1.05, 2: 0.94, 3: 0.98, 4: 1.00, 5: 1.20},
    3: {1: 1.10, 2: 1.00, 3: 1.06, 4: 1.14, 5: 1.70},
}
PROTOCOL_ATK = {
    1: {1: 1.00, 2: 0.84, 3: 0.88, 4: 0.92, 5: 1.00},
    2: {1: 1.04, 2: 0.94, 3: 1.00, 4: 0.98, 5: 1.10},
    3: {1: 1.08, 2: 1.00, 3: 1.04, 4: 1.06, 5: 1.37},
}

ALL_COVS = ("aegir", "raid", "precision", "guard", "arcane", "agile", "converge", "support")
UNIQUE_EQ = {"beak", "heart", "xbow", "accel", "force_fld"}
COMBO_EQ = {"scythe", "heavy_xbow"}

STRATEGIES = {
    "justin": {"name": "小贾斯汀", "hp": 23},
    "goliath": {"name": "歌利亚", "hp": 40},
    "gavial": {"name": "百炼嘉维尔", "hp": 27},
    "mechanist": {"name": "Mechanist", "hp": 29},
    "durnar": {"name": "坚雷", "hp": 25},
    "quintus": {"name": "昆图斯", "hp": 24},
}

ARCHETYPE_FAV = {
    "default": set(),
    "raid": {"gravel", "spalter", "skadi_dup"},
    "precision": {"andreana", "underflow", "clementia"},
    "guard": {"gravel", "specter", "ulpianus"},
    "arcane": {"lucilla", "amiya", "swire"},
    "agile": {"myrtle", "mizuki", "gladiia"},
    "converge": {"amiya", "warfarin", "skalter"},
    "support": {"myrtle", "warfarin", "swire"},
}


@dataclass(frozen=True)
class OpDef:
    op_id: str
    name: str
    tier: int
    atk: float
    hp: float
    block: int
    covenants: tuple[str, str]
    extra: int = 0
    elite_extra: int = 0
    ranged: bool = False
    flying_ok: bool = False
    mod_cd: float = 99.0
    mod_mult: float = 0.0
    mod_type: str = "phys"
    mod_tgts: int = 1
    bg_sp: float = 15.0
    bg_init: float = 8.0
    bg_mult: float = 0.0
    bg_type: str = "phys"
    bg_tgts: int = 4


OPS: dict[str, OpDef] = {
    "lucilla": OpDef("lucilla", "海霓", 1, 45, 220, 1, ("aegir", "arcane"), ranged=True, flying_ok=True, mod_cd=2.2, mod_mult=1.85, mod_type="arts", mod_tgts=3, bg_sp=13, bg_init=7, bg_mult=10.5, bg_type="arts", bg_tgts=6),
    "gravel": OpDef("gravel", "砾", 1, 40, 320, 1, ("raid", "guard"), bg_sp=14, bg_init=10, bg_mult=0.0, bg_tgts=0),
    "myrtle": OpDef("myrtle", "桃金娘", 1, 38, 250, 1, ("support", "agile"), bg_sp=15, bg_init=8, bg_mult=0.0, bg_tgts=0),
    "andreana": OpDef("andreana", "安哲拉", 2, 82, 280, 1, ("aegir", "precision"), ranged=True, flying_ok=True, mod_cd=2.4, mod_mult=3.00, mod_type="phys", mod_tgts=1, bg_sp=13, bg_init=8, bg_mult=9.5, bg_type="phys", bg_tgts=3),
    "specter": OpDef("specter", "幽灵鲨", 2, 70, 440, 3, ("aegir", "guard"), extra=2, elite_extra=3, bg_sp=16, bg_init=8, bg_mult=14.0, bg_type="phys", bg_tgts=5),
    "warfarin": OpDef("warfarin", "华法琳", 2, 52, 270, 1, ("converge", "support"), bg_sp=16, bg_init=9, bg_mult=0.0, bg_tgts=0),
    "amiya": OpDef("amiya", "阿米娅", 2, 65, 300, 1, ("arcane", "converge"), flying_ok=True, mod_cd=2.5, mod_mult=1.35, mod_type="arts", mod_tgts=2, bg_sp=16, bg_init=9, bg_mult=19.0, bg_type="arts", bg_tgts=7),
    "underflow": OpDef("underflow", "深巡", 3, 88, 620, 3, ("aegir", "precision"), ranged=True, flying_ok=True, mod_cd=2.2, mod_mult=2.30, mod_type="arts", mod_tgts=4, bg_sp=14, bg_init=8, bg_mult=14.0, bg_type="arts", bg_tgts=5),
    "skadi_dup": OpDef("skadi_dup", "斯卡蒂", 3, 120, 650, 1, ("aegir", "raid"), bg_sp=16, bg_init=8, bg_mult=8.0, bg_type="phys", bg_tgts=3),
    "swire": OpDef("swire", "琳琅诗怀雅", 3, 78, 380, 1, ("arcane", "support"), ranged=True, flying_ok=True, mod_cd=SWIRE_MOD_CD, mod_mult=SWIRE_MOD_MULT, mod_type="arts", mod_tgts=2, bg_sp=SWIRE_ULT_SP, bg_init=8, bg_mult=SWIRE_ULT_MULT, bg_type="arts", bg_tgts=SWIRE_ULT_TARGETS),
    "spalter": OpDef("spalter", "归溟幽灵鲨", 4, 130, 720, 2, ("aegir", "raid"), mod_cd=3.0, mod_mult=1.65, mod_type="arts", mod_tgts=3, bg_sp=16, bg_init=8, bg_mult=16.0, bg_type="arts", bg_tgts=6),
    "mizuki": OpDef("mizuki", "水月", 4, 125, 560, 0, ("aegir", "agile"), flying_ok=True, mod_cd=1.5, mod_mult=1.45, mod_type="arts", mod_tgts=2, bg_sp=15, bg_init=8, bg_mult=19.0, bg_type="arts", bg_tgts=6),
    "gladiia": OpDef("gladiia", "歌蕾蒂娅", 5, 155, 860, 2, ("aegir", "agile"), ranged=True, flying_ok=True, mod_cd=2.5, mod_mult=2.50, mod_type="phys", mod_tgts=2, bg_sp=15, bg_init=8, bg_mult=18.5, bg_type="arts", bg_tgts=7),
    "ulpianus": OpDef("ulpianus", "乌尔比安", 5, 225, 1250, 2, ("aegir", "guard"), extra=2, elite_extra=3, mod_cd=3.2, mod_mult=2.60, mod_type="phys", mod_tgts=4, bg_sp=18, bg_init=9, bg_mult=20.0, bg_type="phys", bg_tgts=5),
    "skalter": OpDef("skalter", "浊心斯卡蒂", 6, 175, 900, 1, ("aegir", "converge"), flying_ok=True, mod_cd=1.0, mod_mult=1.05, mod_type="true", mod_tgts=6, bg_sp=17, bg_init=10, bg_mult=20.0, bg_type="true", bg_tgts=8),
    "clementia": OpDef("clementia", "克莱门莎", 6, 245, 1200, 2, ("aegir", "precision"), extra=3, elite_extra=4, ranged=True, flying_ok=True, mod_cd=2.5, mod_mult=3.25, mod_type="phys", mod_tgts=5, bg_sp=16, bg_init=8, bg_mult=22.0, bg_type="phys", bg_tgts=6),
}
OPS_BY_TIER: dict[int, list[str]] = {}
for _oid, _op in OPS.items():
    OPS_BY_TIER.setdefault(_op.tier, []).append(_oid)


@dataclass(frozen=True)
class EquipDef:
    eq_id: str
    name: str
    tier: int
    cost: int
    partner: str = ""
    result: str = ""


EQUIPS: dict[str, EquipDef] = {
    "hammer": EquipDef("hammer", "维式重锤", 1, 1),
    "shield": EquipDef("shield", "坚守盾牌", 1, 1),
    "tea": EquipDef("tea", "萨尔贡浓茶", 2, 2),
    "gloves": EquipDef("gloves", "灵巧涡轮手套", 2, 2),
    "medkit": EquipDef("medkit", "聚合急救箱", 2, 2),
    "aegir_bld": EquipDef("aegir_bld", "阿戈尔重刃", 3, 2),
    "ursus_rsp": EquipDef("ursus_rsp", "乌萨斯呼吸器", 3, 2),
    "drum": EquipDef("drum", "莱塔尼亚小鼓", 3, 2),
    "beak": EquipDef("beak", "汲取者之喙", 3, 2, "heart", "scythe"),
    "xbow": EquipDef("xbow", "动能单手弩", 3, 2, "accel", "heavy_xbow"),
    "m3_cocoon": EquipDef("m3_cocoon", "M3茧甲", 4, 3),
    "force_fld": EquipDef("force_fld", "不退者力场", 5, 3),
    "merc_badge": EquipDef("merc_badge", "佣兵名牌", 5, 3),
    "heart": EquipDef("heart", "汲取者之心", 5, 3, "beak", "scythe"),
    "accel": EquipDef("accel", "动能加速器", 5, 3, "xbow", "heavy_xbow"),
}
COMBO_NAMES = {"scythe": "汲取者之镰", "heavy_xbow": "动能轰击弩"}


@dataclass(frozen=True)
class EnemyDef:
    eid: str
    name: str
    hp: float
    defense: float
    res: float
    atk: float
    atk_cd: float
    speed: float
    atk_range: float
    dmg_type: str
    flying: bool = False
    hover: float = 0.0
    elite: bool = False
    boss: bool = False
    gate_dmg: int = 1
    gold: int = 0
    sea: bool = True


ENEMIES: dict[str, EnemyDef] = {
    "slug": EnemyDef("slug", "源石虫", 110, 5, 0, 26, 1.5, 8.5, 0, "phys", sea=False),
    "runner": EnemyDef("runner", "壳海狂奔者", 165, 10, 0, 38, 1.4, 10.2, 0, "phys"),
    "slider": EnemyDef("slider", "底海滑动者", 480, 25, 10, 60, 1.6, 7.5, 0, "phys", elite=True, gate_dmg=2, gold=1),
    "slug_a": EnemyDef("slug_a", "源石虫·α", 240, 20, 0, 40, 1.4, 9.0, 0, "phys", sea=False),
    "runner_n": EnemyDef("runner_n", "富营养的狂奔者", 310, 30, 5, 56, 1.3, 10.8, 0, "phys"),
    "spitter": EnemyDef("spitter", "脊海喷吐者", 280, 25, 15, 52, 1.7, 7.0, 38, "phys"),
    "glider": EnemyDef("glider", "浮海飘航者", 200, 12, 15, 44, 1.8, 6.8, 30, "phys", flying=True, hover=5.0),
    "slider_n": EnemyDef("slider_n", "富营养的滑动者", 920, 40, 12, 74, 1.6, 7.2, 0, "phys", elite=True, gate_dmg=2, gold=1),
    "acid_slug": EnemyDef("acid_slug", "酸液源石虫", 560, 45, 10, 72, 1.5, 9.0, 26, "phys", sea=False),
    "predator": EnemyDef("predator", "深溟猎食者", 760, 65, 10, 90, 1.3, 10.2, 0, "phys"),
    "reaper": EnemyDef("reaper", "钵海收割者", 3600, 185, 20, 175, 1.5, 6.8, 0, "phys", elite=True, gate_dmg=2, gold=1),
    "crawler": EnemyDef("crawler", "囊海爬行者", 3900, 225, 20, 155, 1.7, 6.2, 0, "arts", elite=True, gate_dmg=2, gold=1),
    "predator_n": EnemyDef("predator_n", "富营养的猎食者", 1950, 80, 15, 165, 1.3, 10.8, 0, "phys"),
    "spitter_n": EnemyDef("spitter_n", "富营养的喷吐者", 1650, 65, 20, 155, 1.6, 7.6, 40, "phys"),
    "glider_n": EnemyDef("glider_n", "富营养的飘航者", 1150, 45, 20, 125, 1.7, 7.2, 32, "phys", flying=True, hover=5.0),
    "piercer": EnemyDef("piercer", "始海穿刺者", 11000, 245, 25, 320, 1.5, 7.0, 0, "phys", elite=True, gate_dmg=2, gold=2),
    "founder": EnemyDef("founder", "深溟奠基者", 11800, 205, 30, 265, 1.7, 6.2, 30, "arts", elite=True, gate_dmg=2, gold=2),
    "tide_swarm": EnemyDef("tide_swarm", "深溟裂礁者", 3100, 100, 15, 225, 1.3, 11.0, 0, "phys"),
    "piercer_n": EnemyDef("piercer_n", "富营养的穿刺者", 16800, 265, 25, 400, 1.5, 6.8, 0, "phys", elite=True, gate_dmg=2, gold=2),
    "first_talker": EnemyDef("first_talker", "首言者", 145000, 265, 25, 640, 1.7, 4.4, 0, "phys", elite=True, boss=True, gate_dmg=20),
}

# Independent v12.2 baseline after sim_v12.py patches. Do not alias this to WAVES.
# W1 is the original opening wave; the previous simulator started at the old W2 and shifted W2-W9.
V12_WAVES = {
    1: [(0.5, 14.0, "slug", 6), (6.0, 16.0, "runner", 3)],
    2: [(0.5, 16.0, "slug", 7), (4.0, 17.0, "runner", 5)],
    3: [(0.5, 18.0, "slug", 7), (3.0, 19.0, "runner", 6), (12.0, 12.5, "slider", 1)],
    4: [(0.5, 18.0, "slug_a", 10), (4.0, 19.0, "runner_n", 5), (9.0, 16.0, "spitter", 2)],
    5: [(0.5, 19.0, "slug_a", 11), (3.0, 20.0, "runner_n", 7), (7.0, 18.0, "spitter", 2), (11.0, 17.0, "glider", 2)],
    6: [(0.5, 19.0, "runner_n", 10), (4.0, 19.0, "spitter", 3), (8.0, 18.0, "glider", 3), (12.0, 16.0, "slider_n", 2)],
    7: [(0.5, 20.0, "acid_slug", 12), (3.0, 21.0, "predator", 9), (11.0, 12.0, "reaper", 1)],
    8: [(0.5, 20.0, "acid_slug", 13), (2.5, 21.0, "predator", 10), (8.0, 18.0, "glider", 3), (12.0, 13.0, "crawler", 1)],
    9: [(0.5, 21.0, "predator", 14), (4.0, 20.0, "spitter", 4), (7.0, 18.0, "glider", 3), (10.0, 13.5, "reaper", 1), (13.0, 16.0, "crawler", 2)],
    10: [(0.5, 21.0, "predator_n", 20), (3.0, 20.0, "spitter_n", 5), (10.0, 15.0, "piercer", 1)],
    11: [(0.5, 22.0, "predator_n", 24), (4.0, 21.0, "glider_n", 6), (10.0, 16.0, "founder", 2)],
    12: [(0.5, 22.0, "predator_n", 24), (3.0, 21.0, "spitter_n", 5), (8.0, 16.0, "piercer", 2), (14.0, 15.0, "founder", 1)],
    13: [(0.5, 22.0, "tide_swarm", 30), (3.0, 21.0, "spitter_n", 6), (6.0, 20.0, "glider_n", 6), (10.0, 16.0, "piercer_n", 2)],
    14: [(0.5, 22.0, "tide_swarm", 34), (4.0, 21.0, "glider_n", 5), (8.0, 18.0, "piercer_n", 2), (12.0, 17.0, "founder", 1)],
    15: [(1.0, 1.5, "first_talker", 1), (4.0, 38.0, "tide_swarm", 32), (8.0, 34.0, "spitter_n", 6), (10.0, 32.0, "glider_n", 5), (14.0, 30.0, "piercer_n", 2), (20.0, 21.0, "founder", 1)],
}
V12_WAVE_DUR = {1: 20.0, 2: 22.0, 3: 25.0, 4: 24.0, 5: 25.0, 6: 26.0, 7: 26.0, 8: 28.0, 9: 28.0, 10: 28.0, 11: 30.0, 12: 30.0, 13: 30.0, 14: 30.0, 15: 50.0}

# v13.0 keeps the v12.2 wave table. W12/W14/W15 stay locked to the same compositions.
WAVES = {
    1: [(0.5, 14.0, "slug", 6), (6.0, 16.0, "runner", 3)],
    2: [(0.5, 16.0, "slug", 7), (4.0, 17.0, "runner", 5)],
    3: [(0.5, 18.0, "slug", 7), (3.0, 19.0, "runner", 6), (12.0, 12.5, "slider", 1)],
    4: [(0.5, 18.0, "slug_a", 10), (4.0, 19.0, "runner_n", 5), (9.0, 16.0, "spitter", 2)],
    5: [(0.5, 19.0, "slug_a", 11), (3.0, 20.0, "runner_n", 7), (7.0, 18.0, "spitter", 2), (11.0, 17.0, "glider", 2)],
    6: [(0.5, 19.0, "runner_n", 10), (4.0, 19.0, "spitter", 3), (8.0, 18.0, "glider", 3), (12.0, 16.0, "slider_n", 2)],
    7: [(0.5, 20.0, "acid_slug", 12), (3.0, 21.0, "predator", 9), (11.0, 12.0, "reaper", 1)],
    8: [(0.5, 20.0, "acid_slug", 13), (2.5, 21.0, "predator", 10), (8.0, 18.0, "glider", 3), (12.0, 13.0, "crawler", 1)],
    9: [(0.5, 21.0, "predator", 14), (4.0, 20.0, "spitter", 4), (7.0, 18.0, "glider", 3), (10.0, 13.5, "reaper", 1), (13.0, 16.0, "crawler", 2)],
    10: [(0.5, 21.0, "predator_n", 20), (3.0, 20.0, "spitter_n", 5), (10.0, 15.0, "piercer", 1)],
    11: [(0.5, 22.0, "predator_n", 24), (4.0, 21.0, "glider_n", 6), (10.0, 16.0, "founder", 2)],
    12: [(0.5, 22.0, "predator_n", 24), (3.0, 21.0, "spitter_n", 5), (8.0, 16.0, "piercer", 2), (14.0, 15.0, "founder", 1)],
    13: [(0.5, 22.0, "tide_swarm", 30), (3.0, 21.0, "spitter_n", 6), (6.0, 20.0, "glider_n", 6), (10.0, 16.0, "piercer_n", 2)],
    14: [(0.5, 22.0, "tide_swarm", 34), (4.0, 21.0, "glider_n", 5), (8.0, 18.0, "piercer_n", 2), (12.0, 17.0, "founder", 1)],
    15: [(1.0, 1.5, "first_talker", 1), (4.0, 38.0, "tide_swarm", 32), (8.0, 34.0, "spitter_n", 6), (10.0, 32.0, "glider_n", 5), (14.0, 30.0, "piercer_n", 2), (20.0, 21.0, "founder", 1)],
}
WAVE_DUR = {1: 20.0, 2: 22.0, 3: 25.0, 4: 24.0, 5: 25.0, 6: 26.0, 7: 26.0, 8: 28.0, 9: 28.0, 10: 28.0, 11: 30.0, 12: 30.0, 13: 30.0, 14: 30.0, 15: 50.0}
PREP_AFTER = {3, 6, 9, 12, 14}
PILLAR_WAVES = {5, 8, 11, 14}


def stage_of(wave: int) -> int:
    return (wave - 1) // 3 + 1


def protocol_mult(plv: int, stage: int) -> tuple[float, float]:
    return PROTOCOL_HP[plv][stage], PROTOCOL_ATK[plv][stage]


def phys_dmg(atk: float, defense: float, shred: float = 0.0, frag: float = 0.0, ignore: float = 0.0) -> float:
    eff = max(0.0, defense * (1.0 - shred) * (1.0 - ignore))
    return max(atk * 0.05, atk - eff) * (1.0 + frag)


def arts_dmg(atk: float, res: float, shred: float = 0.0, frag: float = 0.0, ignore: float = 0.0) -> float:
    eff = max(0.0, (res - shred) * (1.0 - ignore))
    return atk * max(0.05, 1.0 - eff / 100.0) * (1.0 + frag)


def wave_total_hp(wave: int, plv: int) -> float:
    hm, _ = protocol_mult(plv, stage_of(wave))
    return sum(ENEMIES[eid].hp * hm * cnt for _, _, eid, cnt in WAVES[wave])


def wave_composition_diff() -> list[str]:
    diffs = []
    for w in range(1, 16):
        if list(WAVES[w]) != list(V12_WAVES[w]):
            diffs.append(f"W{w}: {WAVES[w]} != {V12_WAVES[w]}")
        if WAVE_DUR[w] != V12_WAVE_DUR[w]:
            diffs.append(f"W{w} dur: {WAVE_DUR[w]} != {V12_WAVE_DUR[w]}")
    return diffs


def check_wave_monotonicity() -> bool:
    for plv in (1, 2, 3):
        prev = 0.0
        for w in range(1, 16):
            tot = wave_total_hp(w, plv)
            if tot <= prev:
                return False
            prev = tot
    return True


def slug_hits_to_kill() -> int:
    dmg = phys_dmg(75.0, ENEMIES["slug"].defense)
    return math.ceil(ENEMIES["slug"].hp / dmg)


@dataclass
class Unit:
    uid: str
    op_id: str
    elite: bool = False
    eats: str | None = None
    row: int = 0
    col: int = 0

    def natk(self) -> float:
        return OPS[self.op_id].atk * (ELITE_STAT_MULT if self.elite else 1.0)


@dataclass
class LiveEnemy:
    edef: EnemyDef
    x: float
    y: float
    hp: float
    atk: float
    hover_left: float = 0.0
    atk_timer: float = 0.0
    blocked: bool = False
    fragile: float = 0.0
    fragile_t: float = 0.0
    def_shred: float = 0.0
    def_shred_t: float = 0.0
    res_shred: float = 0.0
    slow: float = 0.0
    slow_t: float = 0.0
    stun_t: float = 0.0
    bounty: bool = False


def _grid_dims(shop_lv: int) -> tuple[int, int]:
    return {1: (1, 1), 2: (2, 2), 3: (2, 3), 4: (3, 3), 5: (3, 3)}[shop_lv]


def arrange_board(
    owned: list[tuple[str, bool]],
    shop_lv: int,
    stage: int,
    mode: str,
    archetype: str,
    deploy_dups: bool,
) -> tuple[list[Unit], str | None]:
    cap = DEPLOY_CAP[shop_lv]
    slots = max(0, cap - 1)
    fav = ARCHETYPE_FAV.get(archetype, set())

    def score(item: tuple[str, bool]) -> float:
        oid, el = item
        op = OPS[oid]
        s = op.tier * 10 + (15 if el else 0)
        if oid in fav:
            s += 45
        if "aegir" in op.covenants:
            s += 20
        if oid == "skadi_dup" and deploy_dups:
            s += 30
        if oid == "skadi_dup" and not deploy_dups:
            s -= 40
        return s

    pool = list(owned)
    if not deploy_dups:
        pool = [x for x in pool if x[0] != "skadi_dup"]
    chosen = sorted(pool, key=score, reverse=True)[:slots]
    rows, cols = _grid_dims(shop_lv)
    units: list[Unit] = []
    for i, (oid, el) in enumerate(chosen):
        units.append(Unit(f"u{i}", oid, el, row=i // cols, col=i % cols))

    if mode == "one_devour":
        target_len = 1 if units else 0
    elif mode == "feed_all":
        target_len = len(units)
    elif mode == "shared":
        target_len = min(len(units), max(2, stage))
    else:
        target_len = min(len(units), {1: 0, 2: 2, 3: 3, 4: 4, 5: 5}[stage])

    if target_len <= 0 or not units:
        return units, None

    aegir = [n for n in units if "aegir" in OPS[n.op_id].covenants]
    head_prio = {
        "clementia": 100, "andreana": 88, "underflow": 82, "skalter": 80,
        "lucilla": 72, "gladiia": 70, "ulpianus": 65, "specter": 60,
        "spalter": 55, "mizuki": 50, "skadi_dup": 48, "swire": 40,
    }
    fuel_prio = {
        "ulpianus": 100, "specter": 92, "underflow": 82, "skalter": 78,
        "spalter": 74, "gladiia": 70, "gravel": 62, "andreana": 55,
        "lucilla": 50, "mizuki": 45, "skadi_dup": 70, "swire": 42,
    }
    if aegir:
        head = max(aegir, key=lambda n: head_prio.get(n.op_id, 30) + (15 if n.elite else 0))
    else:
        head = max(units, key=lambda n: n.natk())

    chain = [head]
    used = {head.uid}
    while len(chain) < target_len:
        rem = [n for n in units if n.uid not in used]
        if mode != "feed_all":
            rem_a = [n for n in rem if "aegir" in OPS[n.op_id].covenants]
            rem_ok = rem_a or [n for n in rem if n.op_id in ("gravel", "myrtle", "swire")]
            rem = rem_ok or rem
        if not rem:
            break
        def fuel_key(n: Unit) -> float:
            score = fuel_prio.get(n.op_id, 20) + (12 if n.elite else 0)
            # Skilled play leaves high-multiplier casters in the backline.
            if mode == "skilled" and OPS[n.op_id].bg_mult >= 16:
                score -= 28
            return score
        nxt = max(rem, key=fuel_key)
        chain[-1].eats = nxt.uid
        chain.append(nxt)
        used.add(nxt.uid)

    if mode == "shared" and len(units) >= 3:
        # Keep the skilled main chain, then add a real shared-fuel pair and a background cycle.
        chained = {n.uid for n in chain}
        spare = [n for n in units if n.uid not in chained]
        spare.sort(key=lambda n: (n.row, n.col))
        if len(spare) >= 3:
            fuel = max(spare, key=lambda n: fuel_prio.get(n.op_id, 20) + (12 if n.elite else 0) + OPS[n.op_id].tier)
            eaters = [n for n in spare if n.uid != fuel.uid]
            eaters[0].eats = fuel.uid
            eaters[1].eats = fuel.uid
            fuel.eats = None
            rest = eaters[2:]
            if len(rest) >= 2:
                rest[0].eats = rest[1].uid
                rest[1].eats = rest[0].uid
        elif len(units) >= 3:
            fuel = chain[-1]
            others = [n for n in units if n.uid != fuel.uid and n.uid != head.uid]
            if len(others) >= 2:
                others[0].eats = fuel.uid
                others[1].eats = fuel.uid
    return units, head.uid


def resolve_devour(units: list[Unit], main_eats: str | None) -> dict:
    """Official raster order, main immune, cycles and shared devour allowed."""
    node = {u.uid: u for u in units}
    order = sorted(units, key=lambda u: (u.row, u.col))
    eaten_by: dict[str, list[str]] = {u.uid: [] for u in units}
    if main_eats and main_eats in node:
        eaten_by[main_eats].append("MAIN")
    for u in order:
        tgt = u.eats
        if not tgt or tgt == "MAIN" or tgt not in node:
            continue
        eaten_by[tgt].append(u.uid)

    main_chain: list[str] = []
    dist: dict[str, int] = {}
    if main_eats and main_eats in node:
        stack = [(main_eats, 1)]
        seen = set()
        while stack:
            uid, d = stack.pop()
            if uid in seen:
                continue
            seen.add(uid)
            main_chain.append(uid)
            dist[uid] = d
            nxt = node[uid].eats
            if nxt and nxt in node and nxt not in seen:
                stack.append((nxt, d + 1))

    chain_atk: dict[str, float] = {}
    depth: dict[str, int] = {}

    def walk(uid: str, vis: set[str]) -> tuple[float, int]:
        if uid in chain_atk:
            return chain_atk[uid], depth[uid]
        n = node[uid]
        sa, dep = n.natk(), 0
        nxt = n.eats
        if nxt and nxt in node and nxt not in vis:
            ca, cd = walk(nxt, vis | {uid})
            sa += CHAIN_DECAY * ca
            dep = cd + 1
        chain_atk[uid] = sa
        depth[uid] = dep
        return sa, dep

    for u in units:
        walk(u.uid, set())

    bg = [u for u in units if u.uid not in set(main_chain)]
    raw_atk = sum(node[uid].natk() for uid in main_chain)
    raw_block = sum(OPS[node[uid].op_id].block for uid in main_chain)
    extra = 0
    for uid in main_chain:
        n = node[uid]
        extra += OPS[n.op_id].elite_extra if n.elite else OPS[n.op_id].extra
        if n.elite:
            extra += 1
    return {
        "main_chain": main_chain,
        "dist": dist,
        "chain_atk": chain_atk,
        "depth": depth,
        "bg": bg,
        "raw_atk": raw_atk,
        "raw_block": raw_block,
        "extra_hits": extra,
        "eaten_by": eaten_by,
        "shared": any(len(v) > 1 for v in eaten_by.values()),
    }


def run_coupled_e2e(
    strat_id: str,
    protocol_lv: int,
    seed: int,
    *,
    mode: str = "skilled",
    archetype: str = "default",
    no_equips: bool = False,
    start_equips: dict[str, int] | None = None,
    ban_equips: set[str] | None = None,
    sell_probe: bool = False,
) -> dict:
    rng = random.Random(seed)
    start_hp = STRATEGIES[strat_id]["hp"]
    blue_hp = start_hp
    max_blue = start_hp
    fav = ARCHETYPE_FAV.get(archetype, set())

    pool = {oid: FINITE_POOL[op.tier] for oid, op in OPS.items()}
    empty_rolls = 0
    unique_viol = 0
    shop_lv = 1
    gold = 0
    total_gold = 0
    kill_counter = 0
    bench: list[tuple[str, bool]] = []
    owned_base: dict[str, int] = {}
    owned_elites: set[str] = set()
    skadi_dups_held = 0
    skadi_elite = False
    equips: dict[str, int] = dict(start_equips or {})
    finale = False
    timeouts = 0
    sell_profit_events = 0
    refreshes = 0
    bounty_takes = 0
    bounty_kills = 0

    gate_atk = 0.0
    gate_aspd = 0.0
    gate_targets = 0
    slash = 0.0
    mod_cd_mult = 1.0
    ult_extend = 0.0
    melee_shred = False
    bg_open_sp = 0.0

    stacks = {c: 0 for c in ALL_COVS}
    boss_ttk = -1.0
    failed_wave = 0
    goliath_healed = 0
    justin_cd_stages = 0
    justin_blocked = False
    gavial_perm = 0.0
    stage_cursor = 0
    stage_revives = 0
    stage_m3 = 0
    gavial_used_stage = False
    durnar_used_stage = False
    justin_used_stage = False
    sublime_used_stage = 0
    merge_event_prep = False
    mech_gift_prep = 0
    mech_gift_done_prep = 0
    mech_free_refreshes = 0
    mech_gifts = 0
    justin_triggers = 0
    gavial_triggers = 0
    durnar_triggers = 0
    aegir_stack_events = 0
    myrtle_stage_events = 0
    wave_flow = []
    dmg = {"melee": 0.0, "module": 0.0, "bg": 0.0, "raid_clone": 0.0}
    wave_timeouts_detail = []
    s1_fail = False
    active_covs: set[str] = set()
    last_nodes: list[Unit] = []

    def add_gold(n: int) -> None:
        nonlocal gold, total_gold
        if n <= 0:
            return
        gold += n
        total_gold += n

    def owned_list() -> list[tuple[str, bool]]:
        out = [(oid, True) for oid in sorted(owned_elites)] + [(oid, False) for oid in sorted(owned_base)]
        out.extend(bench)
        return out

    def try_merge() -> None:
        nonlocal skadi_elite, skadi_dups_held
        # Regular 2-merge
        for oid in list(owned_base):
            copies = owned_base.get(oid, 0) + sum(1 for b, _ in bench if b == oid)
            if copies >= 2 and oid not in owned_elites:
                # consume two bases
                removed = 0
                if owned_base.get(oid, 0) >= 2:
                    owned_base[oid] -= 2
                    if owned_base[oid] <= 0:
                        del owned_base[oid]
                    removed = 2
                else:
                    if oid in owned_base:
                        del owned_base[oid]
                        removed += 1
                    new_bench = []
                    for b, el in bench:
                        if b == oid and removed < 2:
                            removed += 1
                            continue
                        new_bench.append((b, el))
                    bench[:] = new_bench
                owned_elites.add(oid)
        # Skadi 3-merge: main counts as 1
        total_sk = 1 + skadi_dups_held + sum(1 for b, _ in bench if b == "skadi_dup") + owned_base.get("skadi_dup", 0)
        # dups live in bench or deployed via owned_base proxy
        if (not skadi_elite) and (1 + skadi_dups_held) >= 3:
            skadi_elite = True
            stacks["aegir"] += 6
            # recycle dup slots
            bench[:] = [(b, el) for b, el in bench if b != "skadi_dup"]
            owned_base.pop("skadi_dup", None)
            owned_elites.discard("skadi_dup")
            skadi_dups_held = 0
            pool["skadi_dup"] = 0

    def add_equip(eid: str) -> bool:
        nonlocal unique_viol, merge_event_prep
        if no_equips or (ban_equips and eid in ban_equips):
            return False
        if eid in COMBO_EQ:
            equips[eid] = 3
            merge_event_prep = True
            return True
        eq = EQUIPS[eid]
        if eq.partner and eq.partner in equips:
            del equips[eq.partner]
            equips[eq.result] = 3
            merge_event_prep = True
            return True
        if eid in equips:
            if eid in UNIQUE_EQ:
                return False
            if equips[eid] == 1:
                equips[eid] = 2
                merge_event_prep = True
                return True
            return False
        if len(equips) < EQUIP_SLOTS[shop_lv]:
            equips[eid] = 1
            return True
        return False

    def sell_worst_equip() -> None:
        nonlocal gold, sell_profit_events
        if not equips:
            return
        # Sell lowest-tier non-combo piece for +1g.
        ranked = sorted(
            equips.items(),
            key=lambda kv: (0 if kv[0] in COMBO_EQ else 1, EQUIPS[kv[0]].tier if kv[0] in EQUIPS else 9, kv[1]),
        )
        eid, _lv = ranked[0]
        if eid in COMBO_EQ:
            return
        cost = EQUIPS[eid].cost
        del equips[eid]
        gold += EQUIP_SELL_GOLD
        # Break-even resale of a 1g piece is slot management, not arbitrage profit.
        if EQUIP_SELL_GOLD > cost:
            sell_profit_events += 1

    def draw_ops(lv: int, prep5: bool) -> list[str]:
        nonlocal empty_rolls
        odds = PREP5_ODDS if prep5 else SHOP_ODDS[lv]
        res = []
        for _ in range(4):
            avail_t = []
            for t in odds:
                if any(
                    pool[oid] > 0 and oid not in owned_elites and not (oid == "skadi_dup" and skadi_elite)
                    for oid in OPS_BY_TIER[t]
                ):
                    avail_t.append(t)
            if not avail_t:
                res.append("__voucher__")
                continue
            ct = rng.choices(avail_t, weights=[odds[t] for t in avail_t], k=1)[0]
            cands = [
                oid for oid in OPS_BY_TIER[ct]
                if pool[oid] > 0 and oid not in owned_elites and not (oid == "skadi_dup" and skadi_elite)
            ]
            if not cands:
                res.append("__voucher__")
                continue
            res.append(rng.choices(cands, weights=[pool[oid] for oid in cands], k=1)[0])
        # EmptyRolls counts only true blank slots; vouchers are the legal fallback.
        if any(x == "" for x in res):
            empty_rolls += 1
        return res

    def draw_equips(lv: int) -> list[str]:
        if no_equips:
            return []
        max_t = 5 if lv >= 5 else lv
        cands = [eid for eid, eq in EQUIPS.items() if eq.tier <= max_t and (not ban_equips or eid not in ban_equips)]
        if not cands:
            return []
        weights = []
        for eid in cands:
            w = 1.0
            eq = EQUIPS[eid]
            if eq.partner and eq.partner in equips:
                w = COMBO_WEIGHT
            elif eid in equips and equips[eid] == 1 and eid not in UNIQUE_EQ and not eq.partner:
                w = ADV_WEIGHT
            if strat_id == "mechanist" and (eq.partner or (eid in equips and eid not in UNIQUE_EQ)):
                w *= MECH_SHOP_WEIGHT
            weights.append(w)
        n = EQUIP_OFFERS[lv]
        return rng.choices(cands, weights=weights, k=n)

    def buy_op(oid: str) -> bool:
        nonlocal gold, skadi_dups_held
        if oid == "__voucher__":
            if gold >= VOUCHER_COST and active_covs:
                gold -= VOUCHER_COST
                top = max(sorted(active_covs), key=lambda c: stacks[c])
                stacks[top] += 3
                return True
            return False
        price = OP_PRICE[OPS[oid].tier]
        if gold < price or pool[oid] <= 0 or oid in owned_elites:
            return False
        if oid == "skadi_dup":
            if skadi_elite:
                return False
            gold -= price
            pool[oid] -= 1
            skadi_dups_held += 1
            if len(bench) < 3:
                bench.append(("skadi_dup", False))
            else:
                owned_base["skadi_dup"] = owned_base.get("skadi_dup", 0) + 1
            try_merge()
            return True
        merge = oid in owned_base or any(b == oid for b, _ in bench)
        held = 1 + len(owned_elites) + sum(owned_base.values()) + len(bench)
        if (not merge) and held >= DEPLOY_CAP[shop_lv] + 3:
            return False
        gold -= price
        pool[oid] -= 1
        if merge:
            if oid in owned_base:
                del owned_base[oid]
            else:
                for i, (b, el) in enumerate(bench):
                    if b == oid:
                        bench.pop(i)
                        break
            owned_elites.add(oid)
        else:
            if len(bench) < 3 and (1 + len(owned_elites) + sum(1 for _ in owned_base)) >= DEPLOY_CAP[shop_lv]:
                bench.append((oid, False))
            else:
                owned_base[oid] = owned_base.get(oid, 0) + 1
        try_merge()
        return True

    def shop_ai(prep_idx: int) -> None:
        nonlocal gold, refreshes, shop_lv, finale
        nonlocal merge_event_prep, mech_gift_prep, mech_free_refreshes
        add_gold(PREP_GOLD[prep_idx])
        shop_lv = min(5, prep_idx + 1)
        merge_event_prep = False
        mech_gift_prep = prep_idx
        if prep_idx == 5:
            finale = True

        # Swire merchant income at prep start if present
        if "swire" in owned_elites or any(b == "swire" and el for b, el in bench):
            add_gold(SWIRE_GOLD_ELITE)
        elif "swire" in owned_base or any(b == "swire" for b, _ in bench):
            add_gold(SWIRE_GOLD)

        # Support prep stacks
        cov_cnt_preview = covenant_counts(owned_list())
        if cov_cnt_preview.get("support", 0) >= 2:
            add_s = 4 if cov_cnt_preview.get("support", 0) >= 3 else 2
            for c, n in cov_cnt_preview.items():
                if (c == "aegir" and n >= 3) or (c != "aegir" and n >= 2):
                    stacks[c] += add_s

        # Gladiia gift
        if any(oid == "gladiia" for oid, _ in owned_list()) and len(owned_list()) >= 3:
            cands = [o for o in ("lucilla", "andreana", "specter", "underflow") if pool[o] > 0 and o not in owned_elites]
            if cands and (len(owned_list()) < DEPLOY_CAP[shop_lv] + 2 or any(o in owned_base for o in cands)):
                go = rng.choice(cands)
                pool[go] -= 1
                if go in owned_base:
                    del owned_base[go]
                    owned_elites.add(go)
                else:
                    owned_base[go] = 1

        # Quintus evolve prep 2-4
        if strat_id == "quintus" and prep_idx in (2, 3, 4):
            cands_q = [k for k in owned_base if k != "skadi_dup" and OPS[k].tier < 6]
            if cands_q:
                src = rng.choice(cands_q)
                up_tier = OPS[src].tier + 1
                ups = [o for o in OPS_BY_TIER.get(up_tier, []) if o != "skadi_dup" and pool[o] > 0 and o not in owned_elites]
                aegir_ups = [o for o in ups if "aegir" in OPS[o].covenants]
                if aegir_ups:
                    ups = aegir_ups
                if ups:
                    up = rng.choice(ups)
                    del owned_base[src]
                    pool[src] += 1
                    pool[up] -= 1
                    if up in owned_base:
                        del owned_base[up]
                        owned_elites.add(up)
                    else:
                        owned_base[up] = 1

        frozen = False
        offers_ops: list[str] = []
        offers_eq: list[str] = []
        rolls = 1
        max_rolls = 1 if mode == "novice" else (3 if mode == "economy" else (6 if prep_idx <= 2 else 4))
        if mode == "economy":
            max_rolls = 2
        def fielded_count() -> int:
            return 1 + len(owned_elites) + sum(owned_base.values()) + len(bench)

        for r_i in range(max_rolls):
            if r_i > 0:
                reserve_buy = 6 if fielded_count() < DEPLOY_CAP[shop_lv] else 2
                if gold < REFRESH_COST + reserve_buy:
                    break
                gold -= REFRESH_COST
                refreshes += 1
            if not frozen or r_i == 0:
                offers_ops = draw_ops(shop_lv, prep_idx == 5)
                offers_eq = draw_equips(shop_lv)

            def op_key(oid: str) -> tuple:
                if oid == "__voucher__":
                    return (6,)
                if oid in fav:
                    return (0,)
                if oid == "skadi_dup":
                    # dual_skadi delays the second copy so two Skadis share the field.
                    if mode == "dual_skadi" and skadi_dups_held >= 1 and shop_lv < 5:
                        return (8,)
                    return (1 if skadi_dups_held >= 1 or mode != "dual_skadi" else 4,)
                if oid in owned_base:
                    # Prep 1-2: fill distinct bodies before spending gold on a second copy.
                    if prep_idx <= 2 and fielded_count() < DEPLOY_CAP[shop_lv]:
                        return (7,)
                    return (2,)
                if oid in ("myrtle", "gravel", "warfarin"):
                    return (6,)
                if "aegir" in OPS[oid].covenants:
                    return (3,)
                if OPS[oid].mod_type == "arts" or oid in ("lucilla", "amiya"):
                    return (4,)
                return (5,)

            def has_damage_core() -> bool:
                ids = sorted(owned_elites) + sorted(owned_base) + [b for b, _ in bench]
                return any(OPS[o].atk >= 80 or OPS[o].mod_type == "arts" for o in ids if o in OPS)

            def buy_operators() -> None:
                ranked = list(offers_ops)
                if mode != "novice":
                    ranked.sort(key=op_key)
                for oid in ranked:
                    if mode == "novice" and rng.random() < 0.35:
                        continue
                    if (
                        mode != "novice"
                        and prep_idx <= 2
                        and r_i < max_rolls - 1
                        and oid in ("myrtle", "gravel", "warfarin")
                        and not has_damage_core()
                    ):
                        continue
                    if mode == "economy" and oid not in ("myrtle", "swire", "skadi_dup") and oid not in owned_base:
                        if fielded_count() >= DEPLOY_CAP[shop_lv] and gold < 8:
                            continue
                        if gold < OP_PRICE[OPS[oid].tier] + 1:
                            continue
                    buy_op(oid)

            def buy_equipment() -> None:
                nonlocal gold
                local_eq = list(offers_eq)
                if (sell_probe or mode == "skilled") and len(equips) >= EQUIP_SLOTS[shop_lv]:
                    if any(EQUIPS[e].partner in equips for e in local_eq if e in EQUIPS):
                        sell_worst_equip()
                reserve = 4 if prep_idx == 1 else (0 if prep_idx == 5 else 2)
                if mode == "novice":
                    rng.shuffle(local_eq)
                for eid in local_eq:
                    if eid not in EQUIPS:
                        continue
                    # Fill deploy slots before spending the prep budget on equipment.
                    if mode != "novice" and fielded_count() < DEPLOY_CAP[shop_lv]:
                        break
                    eq = EQUIPS[eid]
                    want = (
                        (eq.partner and eq.partner in equips)
                        or (eid in equips and equips[eid] == 1 and eid not in UNIQUE_EQ and not eq.partner)
                        or eid in ("tea", "drum", "m3_cocoon", "aegir_bld", "force_fld", "merc_badge", "gloves", "hammer", "beak", "xbow")
                        or len(equips) < EQUIP_SLOTS[shop_lv]
                    )
                    if mode == "novice":
                        want = rng.random() < 0.45
                    if want and gold >= eq.cost + (0 if mode == "novice" else reserve):
                        if add_equip(eid):
                            gold -= eq.cost
                            _maybe_mech_gift()

            if mode == "novice":
                rng.shuffle(offers_ops)
                buy_equipment()
                buy_operators()
            else:
                buy_operators()
                buy_equipment()

            if mode == "skilled" and gold >= 8 and r_i == 0:
                frozen = False

        # Last-chance fill so a damage-core search cannot leave the board empty.
        if mode != "novice" and fielded_count() < DEPLOY_CAP[shop_lv]:
            offers_ops = draw_ops(shop_lv, prep_idx == 5)
            for oid in offers_ops:
                if fielded_count() >= DEPLOY_CAP[shop_lv]:
                    break
                buy_op(oid)
        try_merge()
        _maybe_mech_gift()
        # Mechanist: exactly 2 free equipment-only refreshes per prep, after the paid shop loop.
        if strat_id == "mechanist":
            for _ in range(MECH_FREE_EQ_REFRESH):
                mech_free_refreshes += 1
                free_eq = draw_equips(shop_lv)
                for eid in free_eq:
                    if eid not in EQUIPS:
                        continue
                    eq = EQUIPS[eid]
                    want = (
                        (eq.partner and eq.partner in equips)
                        or (eid in equips and equips[eid] == 1 and eid not in UNIQUE_EQ and not eq.partner)
                        or eid in ("tea", "drum", "m3_cocoon", "aegir_bld", "force_fld", "merc_badge", "gloves", "hammer", "beak", "xbow")
                        or len(equips) < EQUIP_SLOTS[shop_lv]
                    )
                    if want and gold >= eq.cost and add_equip(eid):
                        gold -= eq.cost
                        _maybe_mech_gift()
        _maybe_mech_gift()

    def _maybe_mech_gift() -> None:
        nonlocal mech_gifts, mech_gift_done_prep
        if strat_id != "mechanist":
            return
        # Gift only when this prep newly created a Lv2 or ultimate merge, once per prep.
        if (not merge_event_prep) or mech_gift_done_prep == mech_gift_prep:
            return
        mech_gift_done_prep = mech_gift_prep
        mech_gifts += 1
        max_t = 5 if shop_lv >= 5 else shop_lv
        cands = [eid for eid, eq in EQUIPS.items() if eq.tier == max_t or eq.tier == shop_lv]
        if not cands:
            cands = list(EQUIPS)
        gift = rng.choice(cands)
        if not add_equip(gift):
            add_gold(2)

    def covenant_counts(units: list[tuple[str, bool]]) -> dict[str, int]:
        cnt = {c: 0 for c in ALL_COVS}
        seen = {"skadi_main"}
        cnt["aegir"] += 1
        cnt["raid"] += 1
        for oid, _el in units:
            if oid in seen and oid != "skadi_dup":
                continue
            # skadi dups count as separate bodies if deployed/held
            key = oid if oid != "skadi_dup" else f"skadi_dup_{len(seen)}"
            seen.add(key)
            for c in OPS[oid].covenants:
                cnt[c] += 1
        return cnt

    def choose_gate(wave: int, board_power: float) -> str:
        stage = stage_of(wave)
        keys = ["strike", "slash", "mod_cd", "ult_ext", "shred", "bg_sp", "atk", "aspd", "gold", "repair", "aegir", "subcov"]
        weights = [GATE_WEIGHTS[k] for k in keys]
        if wave <= 3:
            weights = [w * (STAGE1_STRIKE_BONUS if k == "strike" else 1.0) for k, w in zip(keys, weights)]
            return rng.choices(keys, weights=weights, k=1)[0]
        keys.append("bounty")
        weights.append(GATE_WEIGHTS["bounty"])
        pick_a = rng.choices(keys, weights=weights, k=1)[0]
        pick_b = rng.choices(keys, weights=weights, k=1)[0]
        options = [pick_a, pick_b]
        if mode == "blind_bounty" and "bounty" in options:
            return "bounty"
        if mode == "blind_bounty":
            return "bounty" if rng.random() < 0.85 else options[0]
        prefer = ["strike", "slash", "shred", "atk", "aegir", "mod_cd", "bg_sp", "aspd", "subcov", "ult_ext", "repair", "gold", "bounty"]
        if wave <= 6 and gate_atk < 0.10:
            prefer = ["atk", "shred", "strike", "slash", "aspd", "aegir", "mod_cd", "bg_sp", "subcov", "ult_ext", "repair", "gold", "bounty"]
        if mode == "opportunistic":
            # 顺风择机：非 Boss 前夕、蓝门安全、有精锐或高战力时接悬赏；若另一扇是核心输出门且蓝门未满，则先拿强化。
            elites_ready = len(owned_elites) + (1 if skadi_elite else 0) >= 1
            power_ready = elites_ready or board_power >= 0.80
            safe_hp = blue_hp >= max_blue * OPP_HP
            # 非 Boss 前夕：波 11/13 的门通向尖峰波与 Boss 前夜，顺风也不接。
            fair_wave = wave in OPP_WAVES
            other = [k for k in options if k != "bounty"] or options
            if "bounty" in options and safe_hp and power_ready and fair_wave:
                return "bounty"
            return min(other, key=lambda k: prefer.index(k) if k in prefer else 99)
        if mode == "novice":
            return rng.choice(options)
        # skilled: 默认避开悬赏，除非两扇门都是悬赏
        if "bounty" in options:
            other = [k for k in options if k != "bounty"]
            if other:
                return min(other, key=lambda k: prefer.index(k) if k in prefer else 99)
        return min(options, key=lambda k: prefer.index(k) if k in prefer else 99)

    def apply_gate(kind: str) -> bool:
        nonlocal gate_atk, gate_aspd, gate_targets, slash, mod_cd_mult, ult_extend, melee_shred, bg_open_sp, blue_hp
        if kind == "strike":
            gate_targets += 1
        elif kind == "slash":
            slash += 0.30
            gate_targets += 1
        elif kind == "mod_cd":
            mod_cd_mult *= 0.85
        elif kind == "ult_ext":
            ult_extend += 0.4
        elif kind == "shred":
            melee_shred = True
        elif kind == "bg_sp":
            bg_open_sp += 4.0
        elif kind == "atk":
            gate_atk += 0.10
        elif kind == "aspd":
            gate_aspd += 12.0
        elif kind == "gold":
            add_gold(2)
        elif kind == "repair":
            blue_hp = min(max_blue, blue_hp + 2)
        elif kind == "aegir":
            stacks["aegir"] += 4
        elif kind == "subcov":
            for c in ALL_COVS:
                if c != "aegir":
                    stacks[c] += 3
        elif kind == "bounty":
            return True
        return False

    def simulate_wave(wave: int, bounty: bool) -> bool:
        nonlocal blue_hp, kill_counter, boss_ttk, timeouts, failed_wave, s1_fail, gold, total_gold
        nonlocal gavial_perm, justin_cd_stages, justin_blocked, goliath_healed, bounty_kills
        nonlocal stage_cursor, stage_revives, stage_m3, gavial_used_stage, durnar_used_stage
        nonlocal justin_used_stage, sublime_used_stage, justin_triggers, gavial_triggers
        nonlocal durnar_triggers, aegir_stack_events, myrtle_stage_events
        stage = stage_of(wave)
        hm, am = protocol_mult(protocol_lv, stage)
        if bounty:
            hm *= 1.25
            am *= 1.25

        # Bought Skadi dups are legal deployable bodies until the 3-merge consumes them.
        deploy_dups = not skadi_elite
        units, main_eats = arrange_board(owned_list(), shop_lv, stage, mode, archetype, deploy_dups)
        last_nodes[:] = units
        info = resolve_devour(units, main_eats)
        cov_cnt = covenant_counts([(u.op_id, u.elite) for u in units])
        active = {c for c, n in cov_cnt.items() if (c == "aegir" and n >= 3) or (c != "aegir" and n >= 2)}
        active_covs.clear()
        active_covs.update(active)
        aegir_on = "aegir" in active
        sacrifice = cov_cnt.get("aegir", 0) >= 5

        new_stage = stage != stage_cursor
        apply_stacks = new_stage
        if new_stage:
            stage_cursor = stage
            gavial_used_stage = False
            durnar_used_stage = False
            justin_used_stage = False
            sublime_used_stage = 0
            justin_blocked = justin_cd_stages > 0
            if justin_cd_stages > 0:
                justin_cd_stages -= 1

        # Aegir devour stacks settle once at stage start. Prep 5 rebuilds the board without restacking.
        if apply_stacks and aegir_on:
            aegir_stack_events += 1
            for uid in info["main_chain"]:
                u = next(x for x in units if x.uid == uid)
                if "aegir" in OPS[u.op_id].covenants:
                    gain = math.ceil(OPS[u.op_id].tier * 1.5) if u.elite else OPS[u.op_id].tier
                    if sacrifice:
                        gain *= 2
                    stacks["aegir"] += gain

        eq_atk = eq_hp = eq_aspd = eq_def_pct = eq_def_flat = 0.0
        eq_block = 0
        sp_rate = 0.0
        m3 = 0
        lifesteal = 0.0
        drum_sp = 0.0
        drum_kills = 0
        medkit = 0.0
        force_pct = 0.0
        cov_n = len(active)
        for eid, lv in equips.items():
            if eid == "hammer":
                eq_atk += 0.25 if lv >= 2 else 0.15
            elif eid == "shield":
                eq_def_pct += 0.55 if lv >= 2 else 0.35
                eq_def_flat += 30 if lv >= 2 else 18
            elif eid == "tea":
                sp_rate += 0.25 if lv >= 2 else 0.15
            elif eid == "gloves":
                eq_aspd += 28 if lv >= 2 else 18
                sp_rate += 0.15 if lv >= 2 else 0.08
            elif eid == "medkit":
                medkit = 0.60 if lv >= 2 else 0.40
            elif eid == "aegir_bld":
                eq_atk += 0.60 if lv >= 2 else 0.40
                eq_aspd -= 10
            elif eid == "ursus_rsp":
                eq_block += 1
                eq_atk += 0.30 if lv >= 2 else 0.20
            elif eid == "drum":
                drum_sp = 2.0 if lv >= 2 else 1.0
            elif eid == "beak":
                lifesteal += 0.025
            elif eid == "heart":
                eq_atk += 0.30
                eq_aspd += 30
            elif eid == "scythe":
                eq_atk += 0.40
                eq_aspd += 30
                lifesteal += 0.04
            elif eid == "xbow":
                eq_atk += 0.09
            elif eid == "accel":
                eq_aspd += 35
            elif eid == "heavy_xbow":
                eq_atk += 0.38
                eq_aspd += 45
            elif eid == "m3_cocoon":
                m3 = 2 if lv >= 2 else 1
            elif eid == "force_fld":
                eq_block += 2
                force_pct = 0.20
            elif eid == "merc_badge":
                per = 0.075 if lv >= 2 else 0.05
                bonus = per * min(8, cov_n)
                eq_atk += bonus
                eq_hp += bonus

        aura = 0.15 if finale else 0.0
        node = {u.uid: u for u in units}
        has_specter = any(node[uid].op_id == "specter" for uid in info["main_chain"])
        has_gravel = any(node[uid].op_id == "gravel" for uid in info["main_chain"])
        has_myrtle_dev = any(node[uid].op_id == "myrtle" for uid in info["main_chain"])
        if apply_stacks and has_myrtle_dev:
            myrtle_stage_events += 1
            add_gold(1)
            if active:
                stacks[max(sorted(active), key=lambda c: stacks[c])] += 1

        max_hp = 600.0 * (SKADI_ELITE_STAT_MULT if skadi_elite else 1.0)
        hp_m = 1.0 + aura + eq_hp
        if aegir_on:
            hp_m *= 1.0 + (35.0 + stacks["aegir"]) / 100.0
        if cov_cnt.get("guard", 0) >= 2:
            hp_m *= 1.0 + (25.0 + 1.2 * stacks["guard"]) / 100.0
        max_hp *= hp_m
        skadi_hp = max_hp
        base_def = (25.0 * (SKADI_ELITE_DEF_MULT if skadi_elite else 1.0) + eq_def_flat) * (1.0 + eq_def_pct)
        if cov_cnt.get("support", 0) >= 2:
            base_def *= 1.0 + (15.0 + 1.2 * stacks["support"]) / 100.0
        block = 1 + info["raw_block"] + eq_block
        hits = min(20, 1 + gate_targets + len(info["main_chain"]) + info["extra_hits"])
        base_atk = 75.0 * (SKADI_ELITE_STAT_MULT if skadi_elite else 1.0) + MAIN_ATK_ABSORB * info["raw_atk"]
        if cov_cnt.get("support", 0) >= 3:
            base_atk *= 1.20
            sp_rate += 0.18

        if new_stage:
            stage_revives = m3
            stage_m3 = m3
        elif wave == 15 and m3 > stage_m3:
            # Prep 5 may add newly bought M3 charges, and must not refill spent stage-5 revives.
            stage_revives += m3 - stage_m3
            stage_m3 = m3
        revives = stage_revives
        alive = True
        redeploy = 0.0
        ult_t = 0.0
        ult_sp = 15.0
        shield = 0.0
        mech_t = 0.0
        mech_cd = 0.0
        goliath_cd = 0.0
        gavial_used = gavial_used_stage
        durnar_used = durnar_used_stage
        quintus_cd = 0.0
        quintus_t = 0.0
        gavial_t = 0.0
        sublime_used = sublime_used_stage
        lock_t = 0.0
        lock_cd = 0.0
        medkit_used = False
        raid_t = 0.0
        raid_cd = 0.0
        raid_icd = 0.0
        wave_stack_gain = {c: 0 for c in ALL_COVS}
        cap = 8 + (2 * stage if strat_id == "durnar" else 0)
        train_t = 0.0
        inspire = 0.0
        if any(u.op_id == "skalter" for u in units):
            inspire = 0.12 * next(u.natk() for u in units if u.op_id == "skalter")

        bg_sp = {}
        for u in info["bg"]:
            bg_sp[u.uid] = OPS[u.op_id].bg_init + bg_open_sp
        mod_timers = {uid: 0.4 for uid in info["main_chain"] if OPS[node[uid].op_id].mod_mult > 0}

        spawn = []
        for t0, t1, eid, cnt in WAVES[wave]:
            for i in range(cnt):
                ts = t0 if cnt == 1 else t0 + (t1 - t0) * (i / max(1, cnt - 1))
                spawn.append((ts, eid, False))
        if bounty:
            spawn.append((10.0, "reaper" if stage <= 3 else "piercer", True))
            spawn.append((10.2, "spitter" if stage <= 3 else "spitter_n", False))
            spawn.append((10.4, "glider" if stage <= 3 else "glider_n", False))
            spawn.append((10.6, "spitter" if stage <= 3 else "spitter_n", False))
        spawn.sort(key=lambda x: x[0])
        enemies: list[LiveEnemy] = []
        sp_i = 0
        t = 0.0
        limit = BOSS_LIMIT if wave == 15 else NORMAL_LIMIT
        timed_out = False
        boss_spawn_t = -1.0
        p2 = False
        kills = 0
        ls_cd = 0.0
        pillar_hp = 1800.0 * hm if wave in PILLAR_WAVES else 0.0
        pillar_done = False
        melee_timer = 0.0
        raid_swing = 0.0
        guard_hits = 0
        agile_hits = 0
        arcane_acc = 0.0
        precision_kills = 0
        support_casts = 0
        converge_heal = 0.0

        def gain_stack(cov: str, n: int = 1) -> None:
            if cov not in active and cov != "aegir":
                return
            mul = 2 if train_t > 0 else 1
            add = n * mul
            room = max(0, cap - wave_stack_gain.get(cov, 0))
            add = min(add, room)
            if add <= 0:
                return
            stacks[cov] += add
            wave_stack_gain[cov] = wave_stack_gain.get(cov, 0) + add
            if strat_id == "durnar" and cov != "aegir":
                # every 3 sub stacks -> +1 aegir, no secondary self proc
                if stacks[cov] % 3 == 0:
                    stacks["aegir"] += 1

        def sublime() -> None:
            nonlocal sublime_used, sublime_used_stage
            if not sacrifice or sublime_used >= 3:
                return
            sublime_used += 1
            sublime_used_stage = sublime_used
            gain = 0
            for uid in info["main_chain"]:
                u = node[uid]
                if "aegir" in OPS[u.op_id].covenants:
                    gain += OPS[u.op_id].tier
            stacks["aegir"] += gain

        while (sp_i < len(spawn) or enemies) and t < limit + 20.0:
            if (not timed_out) and t >= limit and enemies:
                timed_out = True
                timeouts += 1
                wave_timeouts_detail.append(wave)
            while sp_i < len(spawn) and spawn[sp_i][0] <= t:
                _, eid, is_bounty = spawn[sp_i]
                ed = ENEMIES[eid]
                hp = ed.hp * hm * (1.8 if is_bounty else 1.0)
                atk = ed.atk * am * (1.5 if is_bounty else 1.0)
                enemies.append(LiveEnemy(ed, 50.0, 100.0, hp, atk, hover_left=ed.hover, bounty=is_bounty))
                if ed.boss:
                    boss_spawn_t = t
                sp_i += 1

            # timers
            if ult_t > 0:
                ult_t = max(0.0, ult_t - DT)
            if mech_t > 0:
                mech_t = max(0.0, mech_t - DT)
            if mech_cd > 0:
                mech_cd = max(0.0, mech_cd - DT)
            if goliath_cd > 0:
                goliath_cd = max(0.0, goliath_cd - DT)
            if quintus_cd > 0:
                quintus_cd = max(0.0, quintus_cd - DT)
            if train_t > 0:
                train_t = max(0.0, train_t - DT)
            if gavial_t > 0:
                gavial_t = max(0.0, gavial_t - DT)
            if quintus_t > 0:
                quintus_t = max(0.0, quintus_t - DT)
            if raid_t > 0:
                raid_t = max(0.0, raid_t - DT)
            if raid_cd > 0:
                raid_cd = max(0.0, raid_cd - DT)
            if raid_icd > 0:
                raid_icd = max(0.0, raid_icd - DT)
            if lock_t > 0:
                lock_t = max(0.0, lock_t - DT)
            if lock_cd > 0:
                lock_cd = max(0.0, lock_cd - DT)
            if ls_cd > 0:
                ls_cd = max(0.0, ls_cd - DT)
            if not alive:
                redeploy -= DT
                if redeploy <= 0:
                    alive = True
                    skadi_hp = max_hp
                    sublime()

            # strategy actives
            mech_pieces = 0
            for eid, lv in equips.items():
                mech_pieces += 2 if (lv >= 2 or eid in COMBO_EQ) else 1
            atk_pct = gate_atk + eq_atk + aura + gavial_perm
            aspd = gate_aspd + eq_aspd
            if mech_t > 0:
                atk_pct += MECH_ATK_PER * mech_pieces
                aspd += MECH_ASPD_PER * mech_pieces
            if ult_t > 0:
                atk_pct += 0.90
            if gavial_t > 0:
                atk_pct += GAVIAL_RAGE_ATK
                aspd += GAVIAL_RAGE_ASPD
            if quintus_t > 0:
                atk_pct += QUINTUS_ATK
            if strat_id == "mechanist" and mech_cd <= 0 and alive and enemies:
                mech_t = MECH_DUR
                mech_cd = MECH_CD
                shield = max(shield, max_hp * MECH_SHIELD)
            if strat_id == "goliath" and goliath_cd <= 0 and alive:
                goliath_cd = 32.0
                shield = max(shield, max_hp * 0.35)
                for uid in bg_sp:
                    bg_sp[uid] += 3.0
                if goliath_healed < 4 and blue_hp < max_blue:
                    blue_hp += 1
                    goliath_healed += 1
            if strat_id == "justin" and stage >= 2 and (not justin_used_stage) and (not justin_blocked) and t >= 5.0:
                justin_used_stage = True
                justin_triggers += 1
                got = rng.randint(JUSTIN_MIN_GOLD, JUSTIN_MAX_GOLD)
                add_gold(got)
                justin_cd_stages = 1 if got >= JUSTIN_HIGH_CD else 0
            if strat_id == "gavial" and (not gavial_used) and alive and skadi_hp < max_hp * 0.55:
                gavial_used = True
                gavial_used_stage = True
                gavial_triggers += 1
                skadi_hp = min(max_hp, skadi_hp + max_hp * 0.30)
                revives += GAVIAL_REVIVES
                stage_revives = revives
                gavial_t = GAVIAL_RAGE_DUR
                gavial_perm = min(GAVIAL_PERM_CAP, gavial_perm + 0.05)
            if strat_id == "durnar" and (not durnar_used) and enemies:
                durnar_used = True
                durnar_used_stage = True
                durnar_triggers += 1
                shield = max(shield, max_hp * DURNAR_SHIELD)
                train_t = DURNAR_DUR
                for e in enemies:
                    e.slow = max(e.slow, DURNAR_SLOW)
                    e.slow_t = max(e.slow_t, DURNAR_DEBUFF_DUR)
                    e.fragile = max(e.fragile, DURNAR_FRAGILE)
                    e.fragile_t = max(e.fragile_t, DURNAR_DEBUFF_DUR)
                for c in sorted(active) + ["aegir"]:
                    stacks[c] += DURNAR_STACKS
            if strat_id == "quintus" and quintus_cd <= 0 and enemies:
                quintus_cd = QUINTUS_CD
                roll = rng.random()
                if roll < 0.34 and bg_sp:
                    uid = rng.choice(list(bg_sp))
                    bg_sp[uid] = OPS[node[uid].op_id].bg_sp
                elif roll < 0.67:
                    for e in enemies[:6]:
                        e.hp -= arts_dmg(base_atk * QUINTUS_ARTS, e.edef.res, e.res_shred, e.fragile)
                        dmg["bg"] += base_atk * 0.4
                else:
                    quintus_t = QUINTUS_ATK_DUR

            if alive and ult_sp >= 30.0 and ult_t <= 0:
                ult_sp = 0.0
                ult_t = 12.0
                raid_cd = 0.0

            if strat_id == "goliath" and shield > 0:
                atk_pct += GOLIATH_SHIELD_ATK
            interval = 1.1 / ((100.0 + min(200.0, aspd)) / 100.0)
            cur_atk = base_atk * (1.0 + atk_pct) + inspire
            cur_def = base_def * (2.0 if ult_t > 0 else 1.0)
            cur_max = max_hp * (2.0 if ult_t > 0 else 1.0)
            cur_hits = hits + ((6 if skadi_elite else 4) if ult_t > 0 else 0)
            cur_hits = min(20, cur_hits)

            # enemy status + movement + attacks
            blocked_n = 0
            for e in enemies:
                if e.fragile_t > 0:
                    e.fragile_t -= DT
                else:
                    e.fragile = 0.0
                if e.def_shred_t > 0:
                    e.def_shred_t -= DT
                else:
                    e.def_shred = 0.0
                if e.slow_t > 0:
                    e.slow_t -= DT
                else:
                    e.slow = 0.0
                if e.stun_t > 0:
                    e.stun_t -= DT
                e.blocked = False
            if alive:
                ground = [e for e in enemies if not e.edef.flying and 12.0 <= e.y <= 28.0]
                ground.sort(key=lambda x: x.y)
                for e in ground:
                    if blocked_n < block:
                        e.blocked = True
                        blocked_n += 1
            ff = force_pct * min(4, max(0, blocked_n))
            if ff:
                cur_max *= 1.0 + ff
                cur_def *= 1.0 + ff

            for e in enemies:
                if e.stun_t > 0:
                    continue
                stop = False
                if e.edef.flying and e.hover_left > 0 and e.y <= 18.0 + e.edef.atk_range and alive:
                    e.hover_left = max(0.0, e.hover_left - DT)
                    stop = True
                elif alive and (not e.edef.flying) and e.edef.atk_range > 0 and e.y <= 18.0 + e.edef.atk_range and e.y > 18.0:
                    stop = True
                if timed_out:
                    e.y -= e.edef.speed * (2.5 if e.edef.boss else 2.0) * DT
                    e.blocked = False
                elif not e.blocked and not stop:
                    e.y -= e.edef.speed * (1.0 - e.slow) * DT
                elif stop and (not e.edef.flying) and e.y > 22.0:
                    e.y -= e.edef.speed * 0.30 * (1.0 - e.slow) * DT
                if alive and (e.blocked or stop):
                    e.atk_timer += DT
                    if e.atk_timer >= e.edef.atk_cd:
                        e.atk_timer -= e.edef.atk_cd
                        if cov_cnt.get("guard", 0) >= 2:
                            guard_hits += 1
                            if guard_hits >= 3:
                                guard_hits = 0
                                gain_stack("guard", 1)
                        inc = e.atk * (2.0 if timed_out and e.edef.boss else 1.0)
                        if e.edef.dmg_type == "arts":
                            inc *= 0.85
                        else:
                            inc = max(inc * 0.05, inc - cur_def)
                        if shield > 0:
                            ab = min(shield, inc)
                            shield -= ab
                            inc -= ab
                        skadi_hp -= inc
                        if (not medkit_used) and medkit > 0 and 0 < skadi_hp <= cur_max * 0.5:
                            medkit_used = True
                            skadi_hp = min(cur_max, skadi_hp + cur_max * medkit)
                            gain_stack("converge", 1)
                        if skadi_hp <= 1.0:
                            if lock_t > 0:
                                skadi_hp = 1.0
                            elif has_specter and lock_cd <= 0:
                                skadi_hp = 1.0
                                lock_t = 5.0
                                lock_cd = 22.0
                                gain_stack("guard", 2)
                            elif revives > 0:
                                revives -= 1
                                stage_revives = revives
                                skadi_hp = cur_max
                                sublime()
                                if strat_id == "gavial":
                                    gavial_perm = min(GAVIAL_PERM_CAP, gavial_perm + 0.05)
                                if has_gravel:
                                    shield = max(shield, cur_max * 0.45)
                            else:
                                alive = False
                                sublime()
                                redeploy = 8.0 * (0.70 if cov_cnt.get("support", 0) >= 2 else 1.0)

            # melee
            if alive:
                melee_timer += DT
                if melee_timer >= interval:
                    melee_timer -= interval
                    reach = [e for e in enemies if (not e.edef.flying) and e.y <= 32.0 + 8.0 * slash]
                    reach.sort(key=lambda x: (0 if x.blocked else 1, x.y))
                    if reach:
                        agile_hits += 1
                        if agile_hits >= 5:
                            agile_hits = 0
                            gain_stack("agile", 1)
                        ult_sp += 1.0
                        for e in reach[:cur_hits]:
                            if melee_shred:
                                e.def_shred = max(e.def_shred, 0.15)
                                e.def_shred_t = max(e.def_shred_t, 3.0)
                            dmg_v = phys_dmg(cur_atk, e.edef.defense, e.def_shred, e.fragile)
                            e.hp -= dmg_v
                            dmg["melee"] += dmg_v
                            if lifesteal > 0 and ls_cd <= 0:
                                ls_cd = 0.45
                                skadi_hp = min(cur_max, skadi_hp + min(cur_max * lifesteal, dmg_v * lifesteal))

            # devour modules
            for uid in list(mod_timers):
                mod_timers[uid] -= DT
                if mod_timers[uid] > 0:
                    continue
                u = node[uid]
                op = OPS[u.op_id]
                cands = [e for e in enemies if op.flying_ok or not e.edef.flying]
                if not cands:
                    mod_timers[uid] = 0.25
                    continue
                mod_timers[uid] = op.mod_cd * mod_cd_mult
                pos = HEAD_MODULE if info["dist"].get(uid, 9) == 1 else FUEL_MODULE
                res_m = 1.0 + min(0.40, 0.08 * info["depth"].get(uid, 0))
                skill = ELITE_SKILL_MULT if u.elite else 1.0
                natk = info["chain_atk"].get(uid, u.natk()) * res_m * skill * pos * (1.0 + 0.5 * eq_atk + aura)
                if "precision" in op.covenants and cov_cnt.get("precision", 0) >= 2:
                    natk *= 1.0 + (10.0 + 1.2 * stacks["precision"]) / 100.0
                ignore = 0.30 if cov_cnt.get("precision", 0) >= 3 and op.ranged else 0.0
                if u.op_id == "andreana":
                    cands.sort(key=lambda x: (0 if (x.edef.flying or x.edef.atk_range > 0 or x.edef.elite) else 1, -x.hp))
                elif u.op_id == "mizuki":
                    cands.sort(key=lambda x: x.hp)
                    tgts = 3 if u.elite else 2
                else:
                    cands.sort(key=lambda x: x.y)
                    tgts = op.mod_tgts
                if u.op_id != "mizuki":
                    tgts = op.mod_tgts
                for e in cands[:tgts]:
                    raw = natk * op.mod_mult
                    if op.mod_type == "arts":
                        dv = arts_dmg(raw, e.edef.res, e.res_shred, e.fragile, ignore)
                    elif op.mod_type == "true":
                        dv = raw * (1.0 + e.fragile)
                    else:
                        dv = phys_dmg(raw, e.edef.defense, e.def_shred, e.fragile, ignore)
                    if e.edef.sea and u.op_id == "underflow":
                        dv *= 1.25
                    e.hp -= dv
                    dmg["module"] += dv
                    if u.op_id == "swire":
                        e.slow = max(e.slow, SWIRE_SLOW)
                        e.slow_t = max(e.slow_t, 2.0)
                        e.def_shred = max(e.def_shred, SWIRE_SHRED)
                        e.def_shred_t = max(e.def_shred_t, 3.0)
                    if u.op_id == "lucilla":
                        e.fragile = max(e.fragile, 0.20)
                        e.fragile_t = max(e.fragile_t, 3.0)
                        e.slow = max(e.slow, 0.30)
                        e.slow_t = max(e.slow_t, 2.5)
                    if "arcane" in op.covenants and cov_cnt.get("arcane", 0) >= 2:
                        extra = arts_dmg(raw * (0.25 + 0.005 * stacks["arcane"]), e.edef.res, e.res_shred, e.fragile)
                        e.hp -= extra
                        dmg["module"] += extra
                        arcane_acc += dv + extra
                        step = {1: 700.0, 2: 1800.0, 3: 4200.0, 4: 9500.0, 5: 20000.0}[stage]
                        while arcane_acc >= step:
                            arcane_acc -= step
                            gain_stack("arcane", 1)
                if pillar_hp > 0 and not pillar_done and op.ranged:
                    pillar_hp -= natk * op.mod_mult
                    if pillar_hp <= 0:
                        pillar_done = True
                        add_gold(2)
                        stacks["aegir"] += 2

            # background ults
            for u in info["bg"]:
                op = OPS[u.op_id]
                bg_sp[u.uid] = bg_sp.get(u.uid, 0.0) + DT * (1.0 + sp_rate) * (1.18 if cov_cnt.get("support", 0) >= 3 else 1.0)
                if bg_sp[u.uid] < op.bg_sp:
                    continue
                bg_sp[u.uid] = 0.0
                support_casts += 1
                if support_casts % 2 == 0:
                    gain_stack("support", 1)
                gain_stack("agile", 1)
                syn = 1.0 + AEGIR_BG_SYNERGY * stacks["aegir"]
                skill = ELITE_SKILL_MULT if u.elite else 1.0
                power = info["chain_atk"].get(u.uid, u.natk()) * skill * syn * (1.0 + aura)
                if u.op_id == "myrtle":
                    add_gold(2 if u.elite else 1)
                    skadi_hp = min(cur_max, skadi_hp + cur_max * 0.12)
                    continue
                if u.op_id == "gravel":
                    shield = max(shield, cur_max * (0.60 if u.elite else 0.45))
                    continue
                if u.op_id == "warfarin":
                    skadi_hp = min(cur_max, skadi_hp + cur_max * 0.30)
                    gain_stack("converge", 1)
                    continue
                cands = [e for e in enemies if op.flying_ok or u.op_id != "specter" or not e.edef.flying]
                if u.op_id == "andreana":
                    cands.sort(key=lambda x: (0 if (x.edef.flying or x.edef.elite) else 1, x.y))
                else:
                    cands.sort(key=lambda x: x.y)
                mult = op.bg_mult if u.op_id != "swire" else SWIRE_ULT_MULT
                tgts = op.bg_tgts if u.op_id != "swire" else SWIRE_ULT_TARGETS
                for e in cands[: max(1, tgts)]:
                    raw = power * max(mult, 1.0)
                    if op.bg_type == "arts" or u.op_id == "swire":
                        dv = arts_dmg(raw, e.edef.res, e.res_shred, e.fragile)
                    elif op.bg_type == "true":
                        dv = raw
                    else:
                        dv = phys_dmg(raw, e.edef.defense, e.def_shred, e.fragile)
                    e.hp -= dv
                    dmg["bg"] += dv
                    if u.op_id == "swire":
                        e.fragile = max(e.fragile, SWIRE_ULT_FRAGILE)
                        e.fragile_t = max(e.fragile_t, 4.0)
                        e.slow = max(e.slow, SWIRE_ULT_SLOW)
                        e.slow_t = max(e.slow_t, 3.0)
                    if u.op_id == "amiya":
                        e.res_shred = min(30.0, e.res_shred + (15.0 if u.elite else 10.0))
                if pillar_hp > 0 and not pillar_done:
                    pillar_hp -= power * 2.0
                    if pillar_hp <= 0:
                        pillar_done = True
                        add_gold(2)
                        stacks["aegir"] += 2

            # raid clone
            if cov_cnt.get("raid", 0) >= 2 and raid_cd <= 0 and enemies and raid_icd <= 0:
                raid_cd = 16.0
                raid_icd = 6.0
                gain_stack("raid", 1)
                dur = min(10.0, 4.0 + 0.08 * stacks["raid"]) + (1.0 if skadi_elite else 0.0)
                raid_t = max(raid_t, dur)
            if raid_t > 0 and enemies:
                raid_swing += DT
                if raid_swing >= interval:
                    raid_swing -= interval
                    ratio = 0.85 if (cov_cnt.get("raid", 0) >= 3 or stacks["raid"] >= 40) else 0.65
                    catk = cur_atk * ratio
                    cands = [e for e in enemies if not e.edef.flying] or enemies
                    cands.sort(key=lambda x: (0 if x.edef.boss else (1 if x.edef.elite else 2), x.y))
                    swing_hits = 3 if (cov_cnt.get("raid", 0) >= 3 or stacks["raid"] >= 40) else 1
                    for e in cands[:swing_hits]:
                        dv = phys_dmg(catk, e.edef.defense, e.def_shred, e.fragile)
                        e.hp -= dv
                        dmg["raid_clone"] += dv
            else:
                raid_swing = 0.0

            # regen / deaths
            if has_specter and alive:
                skadi_hp = min(cur_max, skadi_hp + cur_max * 0.025 * DT)
            if cov_cnt.get("converge", 0) >= 2 and alive:
                skadi_hp = min(cur_max, skadi_hp + cur_max * 0.012 * DT)
            ult_sp += DT * (1.0 + sp_rate)

            alive_e = []
            for e in enemies:
                if e.hp <= 0:
                    kills += 1
                    if e.edef.gold:
                        add_gold(e.edef.gold)
                    else:
                        kill_counter += 1
                        if kill_counter >= SWARM_KILLS_PER_GOLD:
                            kill_counter -= SWARM_KILLS_PER_GOLD
                            add_gold(1)
                    if drum_sp:
                        drum_kills += 1
                        if drum_kills >= 4:
                            drum_kills -= 4
                            ult_sp += drum_sp
                            for uid in bg_sp:
                                bg_sp[uid] += drum_sp
                    if ult_t > 0 and ult_extend > 0:
                        ult_t = min(12.0 + 6.0, ult_t + min(0.4, ult_extend))
                    if e.edef.elite or e.edef.flying:
                        precision_kills += 1
                        if precision_kills >= 1:
                            gain_stack("precision", 2)
                            precision_kills = 0
                    if e.bounty:
                        bounty_kills += 1
                        add_gold(4)
                        if active:
                            stacks[max(sorted(active), key=lambda c: stacks[c])] += 6
                    if e.edef.boss and boss_spawn_t >= 0:
                        boss_ttk = t - boss_spawn_t
                elif e.y <= 0:
                    leak = 3 if e.bounty else e.edef.gate_dmg
                    blue_hp -= leak
                else:
                    if e.edef.boss and (not p2) and e.hp <= e.edef.hp * hm * 0.50:
                        p2 = True
                        e.stun_t = 1.5
                        e.hp += 0.15 * e.edef.hp * hm
                        e.atk *= 1.12
                        spawn.append((t + 0.1, "tide_swarm", False))
                        spawn.append((t + 0.2, "tide_swarm", False))
                        spawn.append((t + 0.3, "tide_swarm", False))
                        spawn.append((t + 0.4, "tide_swarm", False))
                        spawn.append((t + 0.5, "tide_swarm", False))
                        spawn.append((t + 0.6, "tide_swarm", False))
                        spawn.append((t + 0.7, "glider_n", False))
                        spawn.append((t + 0.8, "glider_n", False))
                        spawn.sort(key=lambda x: x[0])
                    alive_e.append(e)
            enemies = alive_e
            if blue_hp <= 0:
                failed_wave = wave
                if wave <= 3:
                    s1_fail = True
                stage_revives = revives
                return False
            t += DT
        stage_revives = revives
        return True

    # ----- run waves -----
    pending_bounty = False
    for wave in range(1, 16):
        if wave in (4, 7, 10, 13):
            shop_ai({4: 1, 7: 2, 10: 3, 13: 4}[wave])
        if wave == 15:
            shop_ai(5)
        blue_before = blue_hp
        ok = simulate_wave(wave, pending_bounty)
        leak = max(0, blue_before - blue_hp)
        timed = wave in wave_timeouts_detail
        tension = leak + (8.0 if timed else 0.0) + (12.0 if not ok else 0.0)
        wave_flow.append({
            "wave": wave,
            "fail": 0 if ok else 1,
            "leak": leak,
            "timeout": 1 if timed else 0,
            "tension": tension,
            "blue_after": max(0, blue_hp),
        })
        pending_bounty = False
        if not ok:
            break
        if wave < 15 and wave not in PREP_AFTER:
            power = 0.6 + 0.08 * (len(owned_elites) + len(owned_base))
            pending_bounty = apply_gate(choose_gate(wave, power))
            if pending_bounty:
                bounty_takes += 1
        if wave in PREP_AFTER and wave != 15:
            # prep happens at the start of next combat wave
            pass

    tot = max(1.0, sum(dmg.values()))
    return {
        "cleared": blue_hp > 0 and failed_wave == 0,
        "failed_wave": failed_wave,
        "blue_hp": max(0, blue_hp),
        "max_blue_hp": max_blue,
        "gold": total_gold,
        "elites": len(owned_elites) + (1 if skadi_elite else 0),
        "skadi_elite": skadi_elite,
        "stacks": stacks["aegir"],
        "all_stacks": dict(stacks),
        "boss_ttk": boss_ttk,
        "timeouts": timeouts,
        "timeout_waves": list(wave_timeouts_detail),
        "empty_rolls": empty_rolls,
        "unique_viol": unique_viol,
        "s1_fail": s1_fail,
        "final_equips": dict(equips),
        "active_covs": sorted(active_covs),
        "sell_profit_events": sell_profit_events,
        "refreshes": refreshes,
        "bounty_takes": bounty_takes,
        "bounty_kills": bounty_kills,
        "justin_triggers": justin_triggers,
        "gavial_triggers": gavial_triggers,
        "durnar_triggers": durnar_triggers,
        "mech_free_refreshes": mech_free_refreshes,
        "mech_gifts": mech_gifts,
        "aegir_stack_events": aegir_stack_events,
        "myrtle_stage_events": myrtle_stage_events,
        "wave_flow": list(wave_flow),
        "dmg_shares": {k: v / tot for k, v in dmg.items()},
        "mode": mode,
        "strat": strat_id,
        "plv": protocol_lv,
    }


def apply_params(params: dict) -> None:
    g = globals()
    for k, v in params.items():
        if k in g:
            g[k] = v
    # keep swire op skill fields in sync
    sw = OPS["swire"]
    OPS["swire"] = OpDef(
        sw.op_id, sw.name, sw.tier, sw.atk, sw.hp, sw.block, sw.covenants,
        ranged=True, flying_ok=True, mod_cd=SWIRE_MOD_CD, mod_mult=SWIRE_MOD_MULT,
        mod_type="arts", mod_tgts=2, bg_sp=SWIRE_ULT_SP, bg_init=8,
        bg_mult=SWIRE_ULT_MULT, bg_type="arts", bg_tgts=SWIRE_ULT_TARGETS,
    )


if __name__ == "__main__":
    print("monotonic", check_wave_monotonicity(), "slug_hits", slug_hits_to_kill())
    for plv in (1, 2, 3):
        print("Lv", plv, [round(wave_total_hp(w, plv), 1) for w in range(1, 16)])
    r = run_coupled_e2e("goliath", 1, 42)
    print(r)
