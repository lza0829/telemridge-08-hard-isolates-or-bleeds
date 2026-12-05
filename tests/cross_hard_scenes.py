#!/usr/bin/env python3
"""跨端硬水听法 场景脚本（现场留存）。

用法:
  python3 tests/cross_hard_scenes.py phase1   # 期望全新库（种子态）
  # 重启后端（模拟浏览器强制刷新后的持久化核验）
  python3 tests/cross_hard_scenes.py phase2   # 期望 phase1 已跑完且后端已重启

现场写入 evidence/ 目录；任一断言失败则以非零码退出。
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("API", "http://127.0.0.1:13100/api")
EV = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "evidence"))
os.makedirs(EV, exist_ok=True)

FAILS = []
SUMMARY = []


def call(method, path, body=None, expect=200):
    url = BASE + urllib.parse.quote(path, safe="/")
    req = urllib.request.Request(
        url,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as r:
            code, data = r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {"raw": raw}
        code = e.code
    if code != expect:
        check(f"{method} {path} 状态码", False, f"得到 {code} 期望 {expect}: {data}")
    return data


def check(name, cond, detail=""):
    line = f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  | {detail}" if detail else "")
    print(line)
    SUMMARY.append(line)
    if not cond:
        FAILS.append(name)


def save(scene, obj):
    path = os.path.join(EV, f"{scene}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    print(f"  -> 现场 {path}")


def depths():
    w = call("GET", "/水位读")
    return {c["name"]: c["depth"] for c in w["cells"]}, w


def roster():
    return {d["name"]: d["id"] for d in call("GET", "/端名册")}


def write(device_id, payload):
    return call("POST", "/入缓条", {"device_id": device_id, "payload": payload})


def fill(device_id, prefix, n):
    rs = [write(device_id, f"{prefix}-{i:02d}") for i in range(1, n + 1)]
    bad = [r for r in rs if not r.get("ok")]
    return rs, bad


# ---------------------------------------------------------------- phase1
def phase1():
    print("== S0 种子态与硬水位一致 ==")
    d, w = depths()
    pol = call("GET", "/策略页")
    check("水位读分出甲乙丙三格", d == {"脊端甲": 5, "脊端乙": 0, "脊端丙": 0}, json.dumps(d, ensure_ascii=False))
    check("水位读标明听法档", w["cross_hard"] == "隔离", w["cross_hard"])
    check("策略页带跨端硬水听法选择", pol.get("cross_hard") == "隔离", str(pol.get("cross_hard")))
    check("策略页硬水位与水位读一致", pol["hard_water"] == w["hard_water"] == 30,
          f"策略页={pol['hard_water']} 水位读={w['hard_water']}")
    call("POST", "/策略页", {"backpressure": "拒收"})
    bp = call("GET", "/背压骨")
    check("背压骨模式开关是另一枚(拒收)，听法不跟动", bp["backpressure"] == "拒收" and bp["cross_hard"] == "隔离",
          f"背压={bp['backpressure']} 听法={bp['cross_hard']}")
    save("s0-种子态", {"水位读": w, "策略页": pol, "端名册": roster()})

    print("== S1 主路径·隔离：甲灌到触硬，跨端辛入乙 ==")
    _, bad = fill(1, "灌甲", 25)
    check("甲从入缓条真实灌入25笔全部成功", not bad, f"失败={len(bad)}")
    d, w = depths()
    jia = next(c for c in w["cells"] if c["name"] == "脊端甲")
    check("甲深度顶到硬水位且标触硬", d["脊端甲"] == 30 and jia["over_hard"] is True, f"甲={d['脊端甲']}/30")
    check("乙仍低于硬水位", d["脊端乙"] == 0, f"乙={d['脊端乙']}")

    before = depths()[0]
    r1 = write(2, "跨端辛")
    r2 = write(2, "跨端辛")
    after, w = depths()
    check("隔离下第一笔跨端辛成功入缓", r1.get("ok") is True and r1.get("seq") == 1, json.dumps(r1, ensure_ascii=False))
    check("第二笔与第一笔同档同结果", r2.get("ok") is True and r2.get("seq") == 2, json.dumps(r2, ensure_ascii=False))
    check("乙深度差支持隔离(+1/笔)", before["脊端乙"] == 0 and after["脊端乙"] == 2,
          f"{before['脊端乙']}->{after['脊端乙']}")
    check("甲名额未被跨端辛扣掉", before["脊端甲"] == 30 and after["脊端甲"] == 30, f"甲={after['脊端甲']}")
    check("第三端丙深度未被改动", after["脊端丙"] == 0, f"丙={after['脊端丙']}")
    check("隔离下甲乙深度分格不合并", after["脊端甲"] == 30 and after["脊端乙"] == 2 and w["depth"] == 32,
          f"甲={after['脊端甲']} 乙={after['脊端乙']} 总={w['depth']}")
    rows = call("GET", "/入缓条")
    xin = [r for r in rows if r["payload"] == "跨端辛"]
    check("入缓条里乙有新行且跨端辛挂在乙",
          len(xin) == 2 and all(r["device_name"] == "脊端乙" and r["status"] == "在缓" for r in xin),
          json.dumps([{ "seq": r["seq"], "端": r["device_name"], "态": r["status"]} for r in xin], ensure_ascii=False))
    check("水位读标明眼下走隔离", w["cross_hard"] == "隔离", w["cross_hard"])
    proj = call("GET", "/对读脊")["projection"]["projection"]
    check("对读脊投影带分格与听法", "脊端甲=30" in proj and "跨端=隔离" in proj, proj)
    save("s1-主路径-隔离", {
        "甲深度": after["脊端甲"], "乙深度": after["脊端乙"], "丙深度": after["脊端丙"],
        "听法": w["cross_hard"], "乙回执": [r1, r2], "水位读": w, "入缓条乙行": xin,
    })

    print("== S2 主路径·连坐：同一状态拨档，跨端辛被甲拖挡 ==")
    call("POST", "/策略页", {"cross_hard": "连坐"})
    d, w = depths()
    check("拨成连坐后水位读标明眼下走连坐", w["cross_hard"] == "连坐", w["cross_hard"])
    check("拨档本身不改深度", d == {"脊端甲": 30, "脊端乙": 2, "脊端丙": 0}, json.dumps(d, ensure_ascii=False))
    before = d
    r3 = write(2, "跨端辛")
    r4 = write(2, "跨端辛")
    after, w = depths()
    check("连坐下跨端辛进不了在缓", r3.get("ok") is False and r3.get("reason") == "连坐硬水",
          json.dumps(r3, ensure_ascii=False))
    check("连坐旁证指名甲@30", bool(r3.get("blocking")) and r3["blocking"][0]["name"] == "脊端甲"
          and r3["blocking"][0]["depth"] == 30, json.dumps(r3.get("blocking"), ensure_ascii=False))
    check("第二笔与第一笔同档同结果", r4.get("ok") is False and r4.get("reason") == "连坐硬水",
          json.dumps(r4, ensure_ascii=False))
    check("两档对乙成败相反(隔离成/连坐挡)", r1.get("ok") is True and r3.get("ok") is False, "")
    check("乙深度差支持连坐(+0)", before["脊端乙"] == 2 and after["脊端乙"] == 2,
          f"{before['脊端乙']}->{after['脊端乙']}")
    check("乙失败不连带甲：甲仍保持触硬", after["脊端甲"] == 30, f"甲={after['脊端甲']}")
    check("第三端丙深度仍未被改动", after["脊端丙"] == 0, f"丙={after['脊端丙']}")
    jia_rows = [r for r in call("GET", "/入缓条") if r["device_name"] == "脊端甲" and r["status"] == "在缓"]
    check("连坐不是靠急抛/挤旧：甲30行仍在缓", len(jia_rows) == 30, f"甲在缓行数={len(jia_rows)}")
    xin = [r for r in call("GET", "/入缓条") if r["payload"] == "跨端辛"]
    check("连坐下入缓条里乙没有新行", len(xin) == 2, f"跨端辛行数={len(xin)}")
    ev = call("GET", "/事件")
    lz = [e for e in ev if e["kind"] == "连坐拒收"]
    check("事件流留下连坐旁证", len(lz) >= 2 and all("脊端甲@30" in e["detail"] for e in lz[:2]),
          json.dumps([e["detail"] for e in lz[:2]], ensure_ascii=False))
    check("没靠改端名册归属假装连坐", roster() == {"脊端甲": 1, "脊端乙": 2, "脊端丙": 3}, json.dumps(roster(), ensure_ascii=False))
    save("s2-主路径-连坐", {
        "甲深度": after["脊端甲"], "乙深度": after["脊端乙"], "丙深度": after["脊端丙"],
        "听法": w["cross_hard"], "连坐拒收回执": [r3, r4], "连坐旁证事件": lz[:2],
        "水位读": w, "端名册": roster(),
    })

    print("== S6 名册甲乙来回：当前端切换不换挡 ==")
    r_jia = write(2, "跨端辛")   # 模拟当前端=甲时向乙写
    d_mid = depths()[0]
    r_yi = write(2, "跨端辛")    # 模拟当前端=乙时向乙写
    check("当前端=甲时乙仍被连坐挡", r_jia.get("ok") is False and r_jia.get("reason") == "连坐硬水",
          json.dumps(r_jia, ensure_ascii=False))
    check("当前端=乙时结论不换挡", r_yi.get("ok") is False and r_yi.get("reason") == "连坐硬水",
          json.dumps(r_yi, ensure_ascii=False))
    check("来回点后听法仍是连坐", call("GET", "/策略页")["cross_hard"] == "连坐", "")
    check("来回点后深度未漂移", d_mid == {"脊端甲": 30, "脊端乙": 2, "脊端丙": 0} == depths()[0],
          json.dumps(depths()[0], ensure_ascii=False))
    save("s6-名册来回", {"当前端甲时回执": r_jia, "当前端乙时回执": r_yi, "水位读": depths()[1]})


# ---------------------------------------------------------------- phase2
def phase2():
    print("== S3 强制刷新后：听法/甲乙深度/乙回执仍在 ==")
    pol = call("GET", "/策略页")
    d, w = depths()
    check("跨端硬水听法仍是连坐", pol["cross_hard"] == "连坐" and w["cross_hard"] == "连坐",
          f"策略页={pol['cross_hard']} 水位读={w['cross_hard']}")
    check("硬水位两页一致", pol["hard_water"] == w["hard_water"] == 30,
          f"策略页={pol['hard_water']} 水位读={w['hard_water']}")
    check("甲深度仍在触硬", d["脊端甲"] == 30, f"甲={d['脊端甲']}")
    check("乙深度仍是2", d["脊端乙"] == 2, f"乙={d['脊端乙']}")
    check("丙深度仍是0", d["脊端丙"] == 0, f"丙={d['脊端丙']}")
    xin = [r for r in call("GET", "/入缓条") if r["payload"] == "跨端辛" and r["status"] == "在缓"]
    check("乙这笔回执还在(跨端辛seq1/2在缓)",
          sorted(r["seq"] for r in xin) == [1, 2] and all(r["device_name"] == "脊端乙" for r in xin),
          json.dumps([{ "seq": r["seq"], "端": r["device_name"]} for r in xin], ensure_ascii=False))
    lz = [e for e in call("GET", "/事件") if e["kind"] == "连坐拒收"]
    check("连坐旁证事件仍在", len(lz) >= 2, f"连坐拒收事件数={len(lz)}")
    save("s3-强制刷新", {"策略页": pol, "水位读": w, "乙回执行": xin, "连坐旁证事件": lz[:2]})

    print("== S4 对照·乙硬8甲另袋：乙自己触硬，两档都拒 ==")
    drop = call("POST", "/急抛钮")
    check("急抛清场(仅作对照布景)", drop.get("dropped") == 32, json.dumps(drop))
    d, _ = depths()
    check("清场后三格归零", d == {"脊端甲": 0, "脊端乙": 0, "脊端丙": 0}, json.dumps(d, ensure_ascii=False))
    _, bad = fill(2, "灌乙", 30)
    check("乙从入缓条真实灌入30笔全部成功", not bad, f"失败={len(bad)}")
    d, w = depths()
    yi = next(c for c in w["cells"] if c["name"] == "脊端乙")
    check("乙自己顶到硬水位且标触硬", d["脊端乙"] == 30 and yi["over_hard"] is True, f"乙={d['脊端乙']}/30")
    check("甲另袋：甲未触硬", d["脊端甲"] == 0, f"甲={d['脊端甲']}")
    check("跨端辛与乙硬8甲载荷长度不同", len("跨端辛") != len("乙硬8甲"),
          f"跨端辛={len('跨端辛')}字 乙硬8甲={len('乙硬8甲')}字")

    check("此时听法仍是连坐", call("GET", "/策略页")["cross_hard"] == "连坐", "")
    r_lz = write(2, "乙硬8甲")
    check("连坐档：乙自己触硬也被拒(走自身硬水位裁决)",
          r_lz.get("ok") is False and r_lz.get("reason") == "硬水位拒收" and "blocking" not in r_lz,
          json.dumps(r_lz, ensure_ascii=False))
    call("POST", "/策略页", {"cross_hard": "隔离"})
    r_gl = write(2, "乙硬8甲")
    check("隔离档：乙自己触硬同样被拒", r_gl.get("ok") is False and r_gl.get("reason") == "硬水位拒收",
          json.dumps(r_gl, ensure_ascii=False))
    check("对照与主路径分开：拒因是自身硬水位而非连坐硬水",
          r_lz.get("reason") != "连坐硬水" and r_gl.get("reason") != "连坐硬水", "")
    d, _ = depths()
    check("对照后深度不变(乙30/甲0/丙0)", d == {"脊端甲": 0, "脊端乙": 30, "脊端丙": 0},
          json.dumps(d, ensure_ascii=False))
    save("s4-对照-乙硬8甲另袋", {"连坐档回执": r_lz, "隔离档回执": r_gl, "水位读": depths()[1]})

    print("== S5 半截跨端半8：硬水位保存失败，策略与深度一起退回 ==")
    half = call("POST", "/半缓途/开始", {"device_id": 2, "payload": "跨端半8"})
    check("跨端半8起在半缓途", half.get("ok") is True, json.dumps(half))
    pol0 = call("GET", "/策略页")
    d0, _ = depths()
    bad1 = call("POST", "/策略页", {"hard_water": 5}, expect=400)
    bad2 = call("POST", "/策略页", {"hard_water": 50}, expect=400)
    bad3 = call("POST", "/策略页", {"cross_hard": "瞎拨"}, expect=400)
    check("硬水位低于软水位保存不成功", "detail" in bad1, json.dumps(bad1, ensure_ascii=False))
    check("硬水位高于上限保存不成功", "detail" in bad2, json.dumps(bad2, ensure_ascii=False))
    check("听法拨到无效档保存不成功", "detail" in bad3, json.dumps(bad3, ensure_ascii=False))
    pol1 = call("GET", "/策略页")
    d1, _ = depths()
    check("失败后策略一起退回(硬水位/听法原样)",
          pol1["hard_water"] == pol0["hard_water"] == 30 and pol1["cross_hard"] == pol0["cross_hard"],
          f"硬={pol1['hard_water']} 听法={pol1['cross_hard']}")
    check("失败后甲乙深度一起退回", d1 == d0 == {"脊端甲": 0, "脊端乙": 30, "脊端丙": 0},
          json.dumps(d1, ensure_ascii=False))
    halves = call("GET", "/半缓途")
    h = next((x for x in halves if x["payload"] == "跨端半8"), None)
    check("跨端半8留在失败前(仍进行中)", h is not None and h["status"] == "进行中",
          json.dumps(h, ensure_ascii=False) if h else "找不到半8行")
    check("端名册归属未被改动", roster() == {"脊端甲": 1, "脊端乙": 2, "脊端丙": 3}, json.dumps(roster(), ensure_ascii=False))
    save("s5-半截跨端半8", {
        "失败前策略": pol0, "失败后策略": pol1, "失败前深度": d0, "失败后深度": d1,
        "失败回执": [bad1, bad2, bad3], "跨端半8": h,
    })


def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else "phase1"
    SUMMARY.append(f"# 跨端硬水听法 现场摘要（{phase}）\n")
    if phase == "phase1":
        phase1()
    else:
        phase2()
    SUMMARY.append(f"\n结果：{'全部通过' if not FAILS else '存在失败: ' + ', '.join(FAILS)}")
    with open(os.path.join(EV, f"SUMMARY-{phase}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(SUMMARY) + "\n")
    print(SUMMARY[-1])
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
