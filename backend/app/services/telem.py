from __future__ import annotations
import sqlite3
from app.services.common import now


def get_policy(conn: sqlite3.Connection) -> sqlite3.Row:
    return conn.execute("SELECT * FROM policy WHERE id=1").fetchone()


def active_depth(conn: sqlite3.Connection) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM buffer_rows WHERE status IN ('在缓','待补')"
    ).fetchone()
    return int(row["c"] or 0)


def device_depths(conn: sqlite3.Connection) -> dict[int, int]:
    rows = conn.execute(
        "SELECT device_id, COUNT(*) AS c FROM buffer_rows "
        "WHERE status IN ('在缓','待补') GROUP BY device_id"
    ).fetchall()
    return {int(r["device_id"]): int(r["c"]) for r in rows}


def named_depths(conn: sqlite3.Connection) -> list[dict]:
    depths = device_depths(conn)
    rows = conn.execute("SELECT id, name FROM devices ORDER BY id").fetchall()
    return [
        {"id": int(r["id"]), "name": r["name"], "depth": depths.get(int(r["id"]), 0)}
        for r in rows
    ]


def next_seq(conn: sqlite3.Connection, device_id: int) -> int:
    row = conn.execute(
        "SELECT COALESCE(MAX(seq),0) AS m FROM buffer_rows WHERE device_id=?",
        (device_id,),
    ).fetchone()
    return int(row["m"] or 0) + 1


def add_event(conn: sqlite3.Connection, device_id: int | None, kind: str, detail: str) -> None:
    conn.execute(
        "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
        (device_id, kind, detail, now()),
    )


def refresh_verify(conn: sqlite3.Connection) -> None:
    pol = get_policy(conn)
    depth = active_depth(conn)
    cells = named_depths(conn)
    per_device = ";".join(f"{c['name']}={c['depth']}" for c in cells)
    online = conn.execute("SELECT COUNT(*) AS c FROM devices WHERE online='是'").fetchone()["c"]
    pending = conn.execute("SELECT COALESCE(SUM(pending),0) AS c FROM disconnects").fetchone()["c"]
    acked = conn.execute("SELECT COUNT(*) AS c FROM acks").fetchone()["c"]
    proj = (
        f"深度={depth}/{pol['buffer_cap']};{per_device};软={pol['soft_water']};硬={pol['hard_water']};"
        f"背压={pol['backpressure']};跨端={pol['cross_hard']};稀样每{pol['downsample_n']}条;"
        f"在线端={online};断线积压={pending};回执数={acked}"
    )
    conn.execute("DELETE FROM verify_proj")
    conn.execute(
        "INSERT INTO verify_proj(kind, projection, at) VALUES (?,?,?)",
        ("综合", proj, now()),
    )


def should_downsample(conn: sqlite3.Connection, device_id: int, seq: int) -> bool:
    pol = get_policy(conn)
    n = max(1, int(pol["downsample_n"]))
    if pol["backpressure"] != "降采样":
        return False
    return seq % n != 1


def admit_sample(conn: sqlite3.Connection, device_id: int, payload: str) -> dict:
    pol = get_policy(conn)
    if pol["frozen"] == "是":
        return {"ok": False, "reason": "策略冻结", "status": "拒收"}
    hard = int(pol["hard_water"])
    depths = device_depths(conn)
    own = depths.get(device_id, 0)
    seq = next_seq(conn, device_id)
    disc = conn.execute(
        "SELECT since FROM disconnects WHERE device_id=?", (device_id,)
    ).fetchone()
    offline = disc and disc["since"]

    if own >= hard:
        mode = pol["backpressure"]
        if mode == "丢弃":
            add_event(conn, device_id, "背压丢弃", f"seq={seq}|depth={own}")
            refresh_verify(conn)
            return {"ok": False, "reason": "硬水位丢弃", "status": "丢弃", "seq": seq, "own_depth": own}
        if mode == "降采样" and should_downsample(conn, device_id, seq):
            add_event(conn, device_id, "稀样跳过", f"seq={seq}")
            refresh_verify(conn)
            return {"ok": False, "reason": "稀样跳过", "status": "稀样", "seq": seq, "own_depth": own}
        if mode == "拒收":
            add_event(conn, device_id, "背压拒收", f"seq={seq}|depth={own}")
            refresh_verify(conn)
            return {"ok": False, "reason": "硬水位拒收", "status": "拒收", "seq": seq, "own_depth": own}

    if pol["cross_hard"] == "连坐":
        names = {
            int(r["id"]): r["name"]
            for r in conn.execute("SELECT id, name FROM devices").fetchall()
        }
        blocking = [
            {"id": d, "name": names.get(d, str(d)), "depth": dep}
            for d, dep in sorted(depths.items())
            if d != device_id and dep >= hard
        ]
        if blocking:
            tag = ",".join(f"{b['name']}@{b['depth']}" for b in blocking)
            add_event(conn, device_id, "连坐拒收", f"seq={seq}|own={own}|blocking={tag}")
            refresh_verify(conn)
            return {
                "ok": False,
                "reason": "连坐硬水",
                "status": "拒收",
                "seq": seq,
                "own_depth": own,
                "blocking": blocking,
            }

    status = "待补" if offline else "在缓"
    conn.execute(
        "INSERT INTO buffer_rows(device_id, seq, payload, status, at) VALUES (?,?,?,?,?)",
        (device_id, seq, payload, status, now()),
    )
    if offline:
        conn.execute(
            "UPDATE disconnects SET pending=pending+1 WHERE device_id=?",
            (device_id,),
        )
    add_event(conn, device_id, "入缓", f"seq={seq}|{status}")
    refresh_verify(conn)
    return {
        "ok": True,
        "reason": "已入缓",
        "status": status,
        "seq": seq,
        "depth": active_depth(conn),
        "own_depth": own + 1,
    }
