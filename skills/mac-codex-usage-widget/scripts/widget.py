#!/usr/bin/env python3
"""Local-only floating macOS widget for Codex weekly and daily usage."""

from __future__ import annotations

import json
import os
import sys
import tkinter as tk
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


@dataclass(frozen=True)
class LimitRecord:
    used: float
    window_minutes: int
    resets_at: datetime | None
    recorded_at: datetime

    @property
    def remaining(self) -> float:
        return max(0.0, min(100.0, 100.0 - self.used))

    @property
    def stale(self) -> bool:
        return (datetime.now(timezone.utc) - self.recorded_at).total_seconds() > 1800


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def load_records(days: int = 7) -> list[LimitRecord]:
    sessions = Path.home() / ".codex" / "sessions"
    if not sessions.exists():
        return []
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    files = []
    for path in sessions.rglob("*.jsonl"):
        try:
            if datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) >= cutoff - timedelta(days=1):
                files.append(path)
        except OSError:
            pass

    records: list[LimitRecord] = []
    seen: set[tuple[datetime, int, float]] = set()
    for path in files:
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for line in lines:
            if '"rate_limits"' not in line or '"token_count"' not in line:
                continue
            try:
                obj = json.loads(line)
                payload = obj.get("payload") or {}
                if payload.get("type") != "token_count":
                    continue
                limits = payload.get("rate_limits") or {}
                recorded = parse_time(obj.get("timestamp"))
                if not recorded or recorded < cutoff:
                    continue
            except (json.JSONDecodeError, AttributeError):
                continue
            for key in ("primary", "secondary"):
                item = limits.get(key)
                if not isinstance(item, dict):
                    continue
                used = item.get("used_percent")
                minutes = item.get("window_minutes")
                if not isinstance(used, (int, float)) or not isinstance(minutes, int):
                    continue
                reset_raw = item.get("resets_at")
                reset = datetime.fromtimestamp(reset_raw, timezone.utc) if isinstance(reset_raw, (int, float)) else None
                identity = (recorded, minutes, float(used))
                if identity not in seen:
                    seen.add(identity)
                    records.append(LimitRecord(float(used), minutes, reset, recorded))
    return sorted(records, key=lambda record: record.recorded_at)


def latest_weekly(records: list[LimitRecord]) -> LimitRecord | None:
    weekly = [record for record in records if 9000 <= record.window_minutes <= 11000]
    return weekly[-1] if weekly else None


def five_day_trend(records: list[LimitRecord]) -> list[tuple[date, float | None]]:
    today = datetime.now().astimezone().date()
    days = [today - timedelta(days=offset) for offset in range(4, -1, -1)]
    weekly = [record for record in records if 9000 <= record.window_minutes <= 11000]
    buckets: dict[date, dict[str, list[float]]] = {day: {} for day in days}
    for record in weekly:
        local_day = record.recorded_at.astimezone().date()
        if local_day not in buckets:
            continue
        reset_bucket = record.resets_at.astimezone().strftime("%Y-%m-%d-%H") if record.resets_at else "unknown"
        buckets[local_day].setdefault(reset_bucket, []).append(record.used)
    result: list[tuple[date, float | None]] = []
    for day in days:
        groups = buckets[day]
        if not groups:
            result.append((day, None))
            continue
        consumed = sum(max(values) - min(values) for values in groups.values() if values)
        result.append((day, round(max(0.0, consumed), 1)))
    return result


def today_metrics(records: list[LimitRecord], trend: list[tuple[date, float | None]]) -> tuple[int, float | None]:
    today = datetime.now().astimezone().date()
    times = sorted({
        record.recorded_at
        for record in records
        if 9000 <= record.window_minutes <= 11000
        and record.recorded_at.astimezone().date() == today
    })
    active_seconds = 0.0
    for earlier, later in zip(times, times[1:]):
        gap = (later - earlier).total_seconds()
        if 0 < gap <= 900:
            active_seconds += min(gap, 300)
    active_minutes = max(1, round(active_seconds / 60)) if times else 0
    consumed = trend[-1][1] if trend and trend[-1][0] == today else None
    return active_minutes, consumed


def format_duration(minutes: int) -> str:
    if minutes < 60:
        return f"{minutes} 分钟"
    hours, rest = divmod(minutes, 60)
    return f"{hours}小时{rest:02d}分"


def format_reset(value: datetime | None) -> str:
    return value.astimezone().strftime("%m月%d日 %H:%M") if value else "暂不可用"


def print_snapshot() -> int:
    records = load_records()
    weekly = latest_weekly(records)
    trend = five_day_trend(records)
    active_minutes, consumed = today_metrics(records, trend)
    def summary(record: LimitRecord | None) -> str:
        if not record:
            return "unavailable"
        return f"used={record.used:.0f},remaining={record.remaining:.0f},reset={record.resets_at.isoformat() if record.resets_at else 'unknown'}"
    trend_text = ",".join(f"{day.isoformat()}={'na' if value is None else value}" for day, value in trend)
    print(f"weekly[{summary(weekly)}] today[active_minutes={active_minutes},consumed_points={'na' if consumed is None else consumed}] trend[{trend_text}]")
    return 0


class Widget:
    WIDTH = 342
    HEIGHT = 445
    BG = "#17191d"
    CARD = "#22252b"
    MUTED = "#9da3ae"
    GREEN = "#39d98a"
    ORANGE = "#ffae42"

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Codex 用量")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.97)
        self.root.configure(bg=self.BG)
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.root.geometry(f"{self.WIDTH}x{self.HEIGHT}+{screen_w-self.WIDTH-28}+{screen_h-self.HEIGHT-92}")
        self.canvas = tk.Canvas(self.root, width=self.WIDTH, height=self.HEIGHT, bg=self.BG, highlightthickness=1, highlightbackground="#363a42")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.drag_x = self.drag_y = 0
        self.refresh()

    def start_drag(self, event: tk.Event) -> None:
        self.drag_x, self.drag_y = event.x, event.y

    def drag(self, event: tk.Event) -> None:
        self.root.geometry(f"+{self.root.winfo_x()+event.x-self.drag_x}+{self.root.winfo_y()+event.y-self.drag_y}")

    def refresh(self) -> None:
        records = load_records()
        weekly = latest_weekly(records)
        trend = five_day_trend(records)
        active_minutes, consumed = today_metrics(records, trend)
        self.draw(weekly, active_minutes, consumed, trend)
        self.root.after(60_000, self.refresh)

    def draw(self, weekly: LimitRecord | None, active_minutes: int, consumed: float | None, trend: list[tuple[date, float | None]]) -> None:
        c = self.canvas
        c.delete("all")
        c.create_text(20, 22, text="Codex 用量", anchor="w", fill="white", font=("Helvetica Neue", 16, "bold"))
        c.create_text(315, 22, text="×", anchor="center", fill=self.MUTED, font=("Helvetica Neue", 16), tags="close")
        c.tag_bind("close", "<Button-1>", lambda _e: self.root.destroy())
        newest = weekly.recorded_at if weekly else None
        status = "每分钟自动刷新"
        if newest and (datetime.now(timezone.utc) - newest).total_seconds() > 1800:
            status = "数据较旧 · 打开 Codex 后更新"
        c.create_text(20, 48, text=status, anchor="w", fill=self.ORANGE if "较旧" in status else self.MUTED, font=("Helvetica Neue", 11))

        self.draw_limit_card(16, 68, 310, 116, "本周剩余容量", weekly)
        self.draw_metric_card(16, 198, 151, 82, "今日活跃时长（估算）", format_duration(active_minutes))
        consumed_text = "暂无记录" if consumed is None else f"{consumed:g} 个百分点"
        self.draw_metric_card(175, 198, 151, 82, "今日消耗量", consumed_text)

        c.create_text(20, 309, text="近 5 天使用趋势", anchor="w", fill="white", font=("Helvetica Neue", 14, "bold"))
        c.create_text(320, 309, text="周限额百分点/天", anchor="e", fill=self.MUTED, font=("Helvetica Neue", 10))
        self.draw_trend(20, 331, 300, 86, trend)
        c.create_text(20, 431, text="活跃时长为本地活动快照估算", anchor="w", fill=self.MUTED, font=("Helvetica Neue", 10))

    def draw_limit_card(self, x: int, y: int, width: int, height: int, title: str, record: LimitRecord | None) -> None:
        c = self.canvas
        c.create_rectangle(x, y, x + width, y + height, fill=self.CARD, outline="#343840", width=1)
        c.create_text(x + 12, y + 17, text=title, anchor="w", fill=self.MUTED, font=("Helvetica Neue", 11, "bold"))
        if not record:
            c.create_text(x + 12, y + 51, text="暂未提供", anchor="w", fill="white", font=("Helvetica Neue", 20, "bold"))
            c.create_text(x + 12, y + 82, text="等待客户端返回", anchor="w", fill=self.MUTED, font=("Helvetica Neue", 10))
            return
        color = self.GREEN if record.remaining > 25 else self.ORANGE
        c.create_text(x + 12, y + 49, text=f"{record.remaining:.0f}%", anchor="w", fill="white", font=("Helvetica Neue", 25, "bold"))
        c.create_text(x + width - 12, y + 49, text="剩余", anchor="e", fill=self.MUTED, font=("Helvetica Neue", 10))
        bar_x1, bar_x2, bar_y = x + 12, x + width - 12, y + 72
        c.create_line(bar_x1, bar_y, bar_x2, bar_y, fill="#3a3e46", width=7)
        c.create_line(bar_x1, bar_y, bar_x1 + (bar_x2 - bar_x1) * record.remaining / 100, bar_y, fill=color, width=7)
        c.create_text(x + 12, y + 96, text=f"重置 {format_reset(record.resets_at)}", anchor="w", fill=self.MUTED, font=("Helvetica Neue", 9))

    def draw_metric_card(self, x: int, y: int, width: int, height: int, title: str, value: str) -> None:
        c = self.canvas
        c.create_rectangle(x, y, x + width, y + height, fill=self.CARD, outline="#343840", width=1)
        c.create_text(x + 12, y + 17, text=title, anchor="w", fill=self.MUTED, font=("Helvetica Neue", 9, "bold"))
        c.create_text(x + 12, y + 51, text=value, anchor="w", fill="white", font=("Helvetica Neue", 17, "bold"))

    def draw_trend(self, x: int, y: int, width: int, height: int, trend: list[tuple[date, float | None]]) -> None:
        c = self.canvas
        values = [value for _, value in trend if value is not None]
        maximum = max(values, default=1.0)
        maximum = max(maximum, 1.0)
        slot = width / 5
        baseline = y + height - 22
        c.create_line(x, baseline, x + width, baseline, fill="#343840", width=1)
        points: list[float] = []
        for index, (day, value) in enumerate(trend):
            center = x + slot * index + slot / 2
            if value is None:
                c.create_text(center, baseline - 18, text="—", fill="#565b65", font=("Helvetica Neue", 12))
            else:
                point_y = baseline - max(3, (height - 40) * value / maximum)
                points.extend((center, point_y))
                c.create_text(center, point_y - 11, text=f"{value:g}", fill="white", font=("Helvetica Neue", 9))
            c.create_text(center, baseline + 13, text=day.strftime("%m/%d"), fill=self.MUTED, font=("Helvetica Neue", 9))
        if len(points) >= 4:
            c.create_line(*points, fill=self.GREEN, width=3, smooth=True, splinesteps=18)
        for point_x, point_y in zip(points[0::2], points[1::2]):
            c.create_oval(point_x - 4, point_y - 4, point_x + 4, point_y + 4, fill=self.GREEN, outline=self.BG, width=2)

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    if "--print" in sys.argv:
        raise SystemExit(print_snapshot())
    Widget().run()
