"""
物理世界 Ctrl+Z - 摄像头录制模块
使用 OpenCV 捕获摄像头画面，环形缓冲区保留最近N秒的帧
"""
import time
import threading
from collections import deque

import cv2
import numpy as np

import config


class WebcamFrame:
    """单帧摄像头数据"""
    def __init__(self, image: np.ndarray, timestamp: float):
        self.image = image          # numpy数组 (H, W, 3) BGR
        self.timestamp = timestamp

    @property
    def time_str(self) -> str:
        return time.strftime("%H:%M:%S", time.localtime(self.timestamp))


class WebcamRecorder:
    """
    摄像头录制器 - 环形缓冲区实现
    以低帧率捕获摄像头画面，作为"真人露脸"证据
    """

    def __init__(self):
        self.enabled = config.WEBCAM_ENABLED
        self.fps = config.WEBCAM_FPS
        self.device_index = config.WEBCAM_DEVICE_INDEX
        self.resolution = config.WEBCAM_RESOLUTION
        self.buffer_seconds = config.SCREEN_BUFFER_SECONDS

        # 环形缓冲区
        max_frames = max(1, int(self.fps * self.buffer_seconds))
        self._buffer: deque[WebcamFrame] = deque(maxlen=max_frames)
        self._lock = threading.Lock()

        # 控制标志
        self._running = False
        self._thread: threading.Thread | None = None
        self._cap: cv2.VideoCapture | None = None

    def start(self):
        """启动后台摄像头录制"""
        if not self.enabled:
            print("[摄像头] 已禁用，跳过启动")
            return
        if self._running:
            return

        # 打开摄像头
        self._cap = cv2.VideoCapture(self.device_index)
        if not self._cap.isOpened():
            print(f"[摄像头] 无法打开设备 {self.device_index}，已禁用摄像头录制")
            self.enabled = False
            return

        # 设置分辨率
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])

        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        print(f"[摄像头] 已启动 | FPS={self.fps} | 设备={self.device_index}")

    def stop(self):
        """停止录制并释放摄像头"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None
        if self._cap:
            self._cap.release()
            self._cap = None
        print("[摄像头] 已停止")

    def _capture_loop(self):
        """捕获循环"""
        interval = 1.0 / self.fps

        while self._running and self._cap and self._cap.isOpened():
            start_time = time.time()

            try:
                ret, frame = self._cap.read()
                if ret and frame is not None:
                    webcam_frame = WebcamFrame(
                        image=frame,
                        timestamp=time.time()
                    )
                    with self._lock:
                        self._buffer.append(webcam_frame)
            except Exception as e:
                print(f"[摄像头] 捕获错误: {e}")

            # 控制帧率
            elapsed = time.time() - start_time
            sleep_time = max(0, interval - elapsed)
            if sleep_time > 0:
                time.sleep(sleep_time)

    def get_buffer_snapshot(self) -> list[WebcamFrame]:
        """获取缓冲区快照"""
        with self._lock:
            return list(self._buffer)

    def get_recent_frames(self, seconds: int = None) -> list[WebcamFrame]:
        """获取最近N秒的帧"""
        if seconds is None:
            seconds = self.buffer_seconds

        now = time.time()
        cutoff = now - seconds

        with self._lock:
            return [f for f in self._buffer if f.timestamp >= cutoff]

    @property
    def frame_count(self) -> int:
        with self._lock:
            return len(self._buffer)

    @property
    def is_running(self) -> bool:
        return self._running
