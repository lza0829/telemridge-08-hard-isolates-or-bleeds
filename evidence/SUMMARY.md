# 跨端硬水听法 · 现场总目

新选择 `cross_hard`（隔离 / 连坐）落在策略页，与背压骨的模式开关相互独立。
裁决按各端分格深度：自身深度触硬两档都拒；连坐档下他端触硬同挡；隔离档下他端触硬不拖。

## 复现

```bash
# 后端（全新库）
rm -f /tmp/telemridge.db
cd backend && TELEMRIDGE_DB=/tmp/telemridge.db uvicorn app.main:app --port 13100 &
# 第一拍
python3 tests/cross_hard_scenes.py phase1
# 重启后端（模拟浏览器强制刷新）
pkill -f "uvicorn app.main"; cd backend && TELEMRIDGE_DB=/tmp/telemridge.db uvicorn app.main:app --port 13100 &
# 第二拍
python3 tests/cross_hard_scenes.py phase2
```

## 现场与条款对照

| 现场 | 文件 | 落下的条款 |
| --- | --- | --- |
| S0 种子态 | `s0-种子态.json` + `SUMMARY-phase1.md` | 水位读分出甲乙丙三格；策略页带新选择；两页硬水位一致；背压骨开关是另一枚 |
| S1 主路径·隔离 | `s1-主路径-隔离.json` | 甲从入缓条真实灌入25笔顶到硬水位；跨端辛入乙成功（两笔同档）；乙深度0→2；甲名额不扣；丙不动；甲乙分格不合并；入缓条乙有新行、跨端辛挂在乙；水位读标明走隔离 |
| S2 主路径·连坐 | `s2-主路径-连坐.json` | 同一状态拨档后乙成败相反（连坐硬水拒收，blocking指名甲@30）；乙深度差+0；甲仍保持触硬、30行在缓（非急抛非挤旧）；入缓条乙无新行；事件流连坐旁证；端名册归属未改 |
| S6 名册来回 | `s6-名册来回.json` | 当前端甲/乙来回点，连坐结论不换挡；深度不漂移 |
| S3 强制刷新 | `s3-强制刷新.json` + `SUMMARY-phase2.md` | 后端重启后：听法仍是连坐、甲30/乙2/丙0、乙这笔回执（跨端辛seq1/2在缓）与连坐旁证事件都在 |
| S4 对照·乙硬8甲另袋 | `s4-对照-乙硬8甲另袋.json` | 乙自己触硬（甲另袋=0）时两档都拒，拒因是自身硬水位而非连坐硬水，与主路径分开；跨端辛(3字)与乙硬8甲(4字)载荷长度不同 |
| S5 半截跨端半8 | `s5-半截跨端半8.json` | 硬水位保存不成功（低于软/高于上限/无效听法档，均400）后策略与甲乙深度一起退回；跨端半8留在失败前（仍进行中） |

两拍校验全部通过，明细见 `SUMMARY-phase1.md` / `SUMMARY-phase2.md`。
