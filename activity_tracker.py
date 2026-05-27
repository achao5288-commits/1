"""
物理世界 Ctrl+Z - 活动追踪模块
追踪当前活动窗口标题和应用切换，记录用户的工作上下文
"""
import time
import threading
from collections import deque
from dataclasses import dataclass, field

import pygetwindow as gw
import psutil

import config


@dataclass
class ActivityEvent:
    """活动事件记录"""
    timestamp: float
    window_title: str
    app_name: str
    event_type: str  # "focus_change" | "active"

    @property
    def time_str(self) -> str:
        return time.strftime("%H:%M:%S", time.localtime(self.timestamp))


class ActivityTracker:
    """
    活动追踪器
    记录活动窗口标题变化、应用切换等上下文信息
    """

    def __init__(self):
        self.track_titles = config.TRACK_WINDOW_TITLES
        self.track_switches = config.TRACK_APP_SWITCHES
        self.buffer_seconds = config.SCREEN_BUFFER_SECONDS

        # 事件缓冲区
        max_events = self.buffer_seconds * 2  # 预估每秒最多2个事件
        self._events: deque[ActivityEvent] = deque(maxlen=max_events)
        self._lock = threading.Lock()

        # 状态
        self._running = False
        self._thread: threading.Thread | None = None
        self._last_window_title = ""
        self._last_app_name = ""

    def start(self):
        """启动活动追踪"""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._track_loop, daemon=True)
        self._thread.start()
        print("[活动追踪] 已启动")

    def stop(self):
        """停止追踪"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None
        print("[活动追踪] 已停止")

    def _get_active_window_info(self) -> tuple[str, str]:
        """获取当前活动窗口信息 (标题, 应用名)"""
        try:
            active_window = gw.getActiveWindow()
            if active_window is None:
                return ("", "")

            title = active_window.title or ""

            # 尝试获取进程名称
            app_name = self._get_process_name_from_window(active_window)
            return (title, app_name)
        except Exception:
            return ("", "")

    def _get_process_name_from_window(self, window) -> str:
        """从窗口对象获取进程名称"""
        try:
            # pygetwindow在Windows上可以获取hwnd
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            hwnd = window._hWnd

            # 获取进程ID
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

            # 通过psutil获取进程名
            process = psutil.Process(pid.value)
            return process.name()
        except Exception:
            # 回退：从窗口标题推断
            return self._infer_app_from_title(window.title or "")

    def _infer_app_from_title(self, title: str) -> str:
        """从窗口标题推断应用名称"""
        title_lower = title.lower()
        app_mapping = {
            "visual studio code": "VS Code",
            "- code": "VS Code",
            "pycharm": "PyCharm",
            "intellij": "IntelliJ IDEA",
            "chrome": "Chrome",
            "firefox": "Firefox",
            "edge": "Microsoft Edge",
            "飞书": "飞书",
            "微信": "微信",
            "钉钉": "钉钉",
            "notion": "Notion",
            "slack": "Slack",
            "word": "Microsoft Word",
            "excel": "Microsoft Excel",
            "powerpoint": "PowerPoint",
            "wps": "WPS Office",
            "terminal": "Terminal",
            "powershell": "PowerShell",
            "cmd": "CMD",
        }

        for keyword, app in app_mapping.items():
            if keyword in title_lower:
                return app
        return "未知应用"

    def _track_loop(self):
        """追踪循环 - 每秒检测一次窗口变化"""
        while self._running:
            try:
                title, app_name = self._get_active_window_info()

                # 检测窗口切换
                if title and title != self._last_window_title:
                    event = ActivityEvent(
                        timestamp=time.time(),
                        window_title=title,
                        app_name=app_name,
                        event_type="focus_change"
                    )
                    with self._lock:
                        self._events.append(event)

                    self._last_window_title = title
                    self._last_app_name = app_name

            except Exception as e:
                print(f"[活动追踪] 错误: {e}")

            time.sleep(1)  # 每秒检测一次

    def get_recent_events(self, seconds: int = None) -> list[ActivityEvent]:
        """获取最近N秒的活动事件"""
        if seconds is None:
            seconds = self.buffer_seconds

        now = time.time()
        cutoff = now - seconds

        with self._lock:
            return [e for e in self._events if e.timestamp >= cutoff]

    def get_activity_summary(self, seconds: int = None) -> dict:
        """获取活动摘要统计"""
        events = self.get_recent_events(seconds)
        if not events:
            return {"apps": [], "switches": 0, "duration": 0}

        # 统计各应用使用时间
        app_durations: dict[str, float] = {}
        for i, event in enumerate(events):
            next_ts = events[i + 1].timestamp if i + 1 < len(events) else time.time()
            duration = next_ts - event.timestamp
            app_name = event.app_name or "未知"
            app_durations[app_name] = app_durations.get(app_name, 0) + duration

        # 排序
        sorted_apps = sorted(app_durations.items(), key=lambda x: x[1], reverse=True)

        return {
            "apps": sorted_apps,
            "switches": len(events),
            "duration": sum(app_durations.values()),
            "top_app": sorted_apps[0][0] if sorted_apps else "无",
        }

    @property
    def is_running(self) -> bool:
        return self._running
