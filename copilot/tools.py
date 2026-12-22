"""Tools the copilot can call. Each returns plain text the model can read."""
import os
from pathlib import Path

import chromadb
import psycopg
from langchain_core.tools import tool
from langgraph.types import interrupt

DB_URL = os.getenv("DB_URL", "postgresql://postgres:factory@localhost:5432/factory")
LOCAL_TZ = os.getenv("LOCAL_TZ", "America/New_York")    # show times in your time zone, not UTC
CHROMA_PATH = Path(__file__).parent / "chroma_db"


def query(sql, params=()):
    with psycopg.connect(DB_URL) as conn:
        conn.execute(f"SET TIME ZONE '{LOCAL_TZ}'")
        return conn.execute(sql, params).fetchall()


@tool
def get_machine_status(machine: str) -> str:
    """Current state, alarm, temperature, spindle speed and part count for one machine, e.g. 'cnc2'."""
    events = query("""
        SELECT DISTINCT ON (tag) tag, value, time FROM events
        WHERE machine = %s AND tag IN ('State', 'Alarm')
        ORDER BY tag, time DESC""", (machine,))
    readings = query("""
        SELECT DISTINCT ON (tag) tag, value, time FROM telemetry
        WHERE machine = %s ORDER BY tag, time DESC""", (machine,))
    if not events and not readings:
        return f"No data found for machine '{machine}'. Valid names look like cnc1, cnc2, cnc3."
    lines = [f"Machine {machine}:"]
    for tag, value, t in events:
        lines.append(f"- {tag}: {value or 'none'} (since {t:%Y-%m-%d %H:%M:%S %Z})")
    for tag, value, t in readings:
        lines.append(f"- {tag}: {value:.1f} (last reading {t:%H:%M:%S %Z})")
    return "\n".join(lines)


@tool
def get_temperature_trend(machine: str, minutes: int = 10) -> str:
    """Temperature min, max, average and rate of change (C per minute) for a machine over the last N minutes.
    Use this to spot slow rises (bearing wear) that have not raised an alarm yet."""
    rows = query("""
        SELECT min(value), max(value), avg(value),
               regr_slope(value, extract(epoch FROM time)) * 60 AS slope_per_min,
               count(*)
        FROM telemetry
        WHERE machine = %s AND tag = 'Temperature' AND time > now() - make_interval(mins => %s)""",
        (machine, minutes))
    lo, hi, avg, slope, n = rows[0]
    if not n:
        return f"No temperature readings for {machine} in the last {minutes} minutes."
    return (f"{machine} temperature over the last {minutes} min ({n} readings): "
            f"min {lo:.1f} C, max {hi:.1f} C, avg {avg:.1f} C, trend {slope:+.2f} C/min. "
            f"Normal range is 60-70 C; alarm at 90 C.")


@tool
def get_alarm_history(machine: str, hours: int = 24) -> str:
    """All state changes and alarms for a machine in the last N hours, newest first."""
    rows = query("""
        SELECT time, tag, value FROM events
        WHERE machine = %s AND time > now() - make_interval(hours => %s)
        ORDER BY time DESC LIMIT 30""", (machine, hours))
    if not rows:
        return f"No state changes or alarms for {machine} in the last {hours} hours."
    return "\n".join(f"{t:%Y-%m-%d %H:%M:%S} {tag} -> {value or 'cleared'}" for t, tag, value in rows)


@tool
def search_manuals(question: str) -> str:
    """Search the maintenance manuals for causes, troubleshooting steps and priorities."""
    col = chromadb.PersistentClient(path=str(CHROMA_PATH)).get_collection("manuals")
    res = col.query(query_texts=[question], n_results=3)
    parts = []
    for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
        parts.append(f"[Source: {meta['source']}, section '{meta['section']}']\n{doc}")
    return "\n\n".join(parts)


@tool
def search_past_work_orders(machine: str = "", keyword: str = "") -> str:
    """Past work orders, optionally filtered by machine and/or a keyword like 'OVER_TEMP' or 'jam'."""
    rows = query("""
        SELECT id, created_at, machine, issue, action_taken, priority, status FROM work_orders
        WHERE (%s = '' OR machine = %s)
          AND (%s = '' OR issue ILIKE %s OR action_taken ILIKE %s)
        ORDER BY created_at DESC LIMIT 5""",
        (machine, machine, keyword, f"%{keyword}%", f"%{keyword}%"))
    if not rows:
        return "No matching past work orders."
    return "\n".join(
        f"WO-{i} {c:%Y-%m-%d} {m} [{p}, {s}]: {issue}. Fix: {action or 'n/a'}"
        for i, c, m, issue, action, p, s in rows)


@tool
def create_work_order(machine: str, issue: str, recommended_action: str, priority: str) -> str:
    """Draft a maintenance work order. A technician must approve it before it is saved.
    priority must be low, medium or high."""
    decision = interrupt({                       # pauses the agent until a person answers
        "machine": machine, "issue": issue,
        "recommended_action": recommended_action, "priority": priority,
    })
    if not decision.get("approved"):
        return "Technician rejected the work order. Nothing was saved."
    rows = query("""
        INSERT INTO work_orders (machine, issue, action_taken, priority, created_by)
        VALUES (%s, %s, %s, %s, 'copilot') RETURNING id""",
        (machine, issue, recommended_action, priority))
    return f"Work order WO-{rows[0][0]} saved for {machine} with {priority} priority."


TOOLS = [get_machine_status, get_temperature_trend, get_alarm_history,
         search_manuals, search_past_work_orders, create_work_order]
