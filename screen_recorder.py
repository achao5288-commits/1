"""
物理世界 Ctrl+Z - 屏幕录制模块
使用 mss 进行低开销屏幕捕获，环形缓冲区保留最近N秒的帧
"""
import time
import threading
from collections import deque
from io import BytesIO

import mss
import numpy as np
from PIL import Image

import config


class ScreenFrame:
    """单帧屏幕截图数据"""
    def __init__(self, image: np.ndarray, timestamp: float):
        self.image = image          # numpy数组 (H, W, 3) BGR
        self.timestamp = timestamp  # Unix时间戳

    @property
    def time_str(self) -> str:
        return time.strftime("%H:%M:%S", time.localtime(self.timestamp))


class ScreenRecorder:
    """
    屏幕录制器 - 环形缓冲区实现
    以固定帧率捕获屏幕，自动丢弃超出缓冲时间的旧帧
    """

    def __init__(self):
        self.fps = config.SCREEN_FPS
        self.buffer_seconds = config.SCREEN_BUFFER_SECONDS
        self.quality = config.SCREEN_QUALITY
        self.scale = config.SCREEN_SCALE

        # 环形缓冲区：最大容量 = fps * buffer_seconds
        max_frames = self.fps * self.buffer_seconds
        self._buffer: deque[ScreenFrame] = deque(maxlen=max_frames)
        self._lock = threading.Lock()

        # 控制标志
        self._running = False
        self._thread: threading.Thread | None = None

    def start(self):
        """启动后台录制线程"""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        print(f"[屏幕录制] 已启动 | FPS={self.fps} | 缓冲={self.buffer_seconds}秒")

    def stop(self):
        """停止录制"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None
        print("[屏幕录制] 已停止")

    def _capture_loop(self):
        """捕获循环 - 在后台线程中运行"""
        interval = 1.0 / self.fps

        with mss.mss() as sct:
            # 获取主显示器
            monitor = sct.monitors[1]  # monitors[0]是全部屏幕, [1]是主屏

            while self._running:
                start_time = time.time()

                try:
                    # 捕获屏幕
                    screenshot = sct.grab(monitor)

                    # 转换为PIL Image
                    img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")

                    # 缩放以节省内存
                    if self.scale != 1.0:
                        new_size = (
                            int(img.width * self.scale),
                            int(img.height * self.scale)
                        )
                        img = img.resize(new_size, Image.LANCZOS)

                    # 转为numpy数组
                    frame_array = np.array(img)

                    # 创建帧对象并存入缓冲区
                    frame = ScreenFrame(image=frame_array, timestamp=time.time())

                    with self._lock:
                        self._buffer.append(frame)

                except Exception as e:
                    print(f"[屏幕录制] 捕获错误: {e}")

                # 精确控制帧率
                elapsed = time.time() - start_time
                sleep_time = max(0, interval - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)

    def get_buffer_snapshot(self) -> list[ScreenFrame]:
        """获取当前缓冲区中所有帧的快照（线程安全）"""
        with self._lock:
            return list(self._buffer)

    def get_recent_frames(self, seconds: int = None) -> list[ScreenFrame]:
        """获取最近N秒的帧"""
        if seconds is None:
            seconds = self.buffer_seconds

        now = time.time()
        cutoff = now - seconds

        with self._lock:
            return [f for f in self._buffer if f.timestamp >= cutoff]

    @property
    def frame_count(self) -> int:
        """当前缓冲区中的帧数"""
        with self._lock:
            return len(self._buffer)

    @property
    def is_running(self) -> bool:
        return self._running
