# v13.0 确定性模拟套件

规则唯一事实源：`design/roster-and-numbers-v1.md`。  
`tools/sim_v12_ref/` 只作工程参考，本目录不导入、不改写其中的旧规则。

## 运行

```bash
python3 tools/sim_v13/sim_v13.py
python3 tools/sim_v13/audit_v13.py
python3 tools/sim_v13/selfcheck_v13.py
python3 tools/sim_v13/run_matrix.py --n-strat 150 --n-ab 20 --n-arch 60 --n-mode 120 --workers 4 --out /tmp/v13_final.json
```

终审命令总样本不少于 6000 局。所有入口使用固定整数种子，结果可复现。决策模式在同一规程内共用种子，便于对照熟练、盲贪和择机悬赏。

## 文件

- `sim_v13.py`：15 波全耦合模拟器与可调参数
- `run_matrix.py`：6 策略矩阵、17 装备 A/B、8 盟约流派、决策模式与硬不变量
- `audit_v13.py`：单调性、源石虫两下、EmptyRolls、唯一装、波次对照、共享吞噬与成环、有限抽样
- `selfcheck_v13.py`：调参前核对波次 diff、阶段机制触发次数、假波 6 超时和择机悬赏接取
