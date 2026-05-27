"""
物理世界 Ctrl+Z - 关键帧提取模块
从屏幕录制缓冲区中提取画面变化显著的关键帧，减少AI分析数据量
"""
import time
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim

import config
from screen_recorder import ScreenFrame


class KeyFrame:
    """关键帧数据"""
    def __init__(self, frame: ScreenFrame, diff_score: float, index: int):
        self.frame = frame
        self.diff_score = diff_score  # 与前一帧的差异分数 (0-1)
        self.index = index            # 在原始序列中的索引

    @property
    def timestamp(self) -> float:
        return self.frame.timestamp

    @property
    def time_str(self) -> str:
        return self.frame.time_str

    @property
    def image(self) -> np.ndarray:
        return self.frame.image


class KeyframeExtractor:
    """
    关键帧提取器
    基于结构相似性(SSIM)检测画面变化，提取变化显著的帧作为关键帧
    """

    def __init__(self):
        self.min_diff = config.KEYFRAME_MIN_DIFF
        self.max_count = config.KEYFRAME_MAX_COUNT
        self.min_interval = config.KEYFRAME_MIN_INTERVAL

    def extract(self, frames: list[ScreenFrame]) -> list[KeyFrame]:
        """
        从帧序列中提取关键帧
        
        策略：
        1. 第一帧始终作为关键帧
        2. 后续帧与前一关键帧比较，差异超过阈值则标记为新关键帧
        3. 两个关键帧之间需要满足最小时间间隔
        4. 总数不超过最大关键帧数量
        """
        if not frames:
            return []

        keyframes: list[KeyFrame] = []

        # 第一帧作为关键帧
        keyframes.append(KeyFrame(frame=frames[0], diff_score=1.0, index=0))
        last_keyframe_img = self._to_grayscale(frames[0].image)
        last_keyframe_time = frames[0].timestamp

        for i in range(1, len(frames)):
            current_frame = frames[i]

            # 检查时间间隔
            time_since_last = current_frame.timestamp - last_keyframe_time
            if time_since_last < self.min_interval:
                continue

            # 计算与上一关键帧的差异
            current_gray = self._to_grayscale(current_frame.image)
            diff_score = self._compute_difference(last_keyframe_img, current_gray)

            # 差异超过阈值，标记为关键帧
            if diff_score >= self.min_diff:
                keyframes.append(KeyFrame(
                    frame=current_frame,
                    diff_score=diff_score,
                    index=i
                ))
                last_keyframe_img = current_gray
                last_keyframe_time = current_frame.timestamp

                # 达到最大数量限制
                if len(keyframes) >= self.max_count:
                    break

        # 最后一帧也作为关键帧（如果不是已有关键帧）
        if len(frames) > 1 and frames[-1].timestamp != keyframes[-1].timestamp:
            last_gray = self._to_grayscale(frames[-1].image)
            diff = self._compute_difference(last_keyframe_img, last_gray)
            if diff > 0.05:  # 很小的阈值，确保最后一帧有变化就加入
                keyframes.append(KeyFrame(
                    frame=frames[-1],
                    diff_score=diff,
                    index=len(frames) - 1
                ))

        # 如果关键帧太少（只有首尾），均匀采样补充
        if len(keyframes) < 3 and len(frames) > 5:
            keyframes = self._uniform_sample(frames, min(5, len(frames)))

        print(f"[关键帧提取] 从 {len(frames)} 帧中提取了 {len(keyframes)} 个关键帧")
        return keyframes

    def _to_grayscale(self, image: np.ndarray) -> np.ndarray:
        """转换为灰度图（用于SSIM计算）"""
        if len(image.shape) == 3:
            # RGB to grayscale
            return np.dot(image[..., :3], [0.2989, 0.5870, 0.1140]).astype(np.uint8)
        return image

    def _compute_difference(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """
        计算两帧之间的差异分数 (0-1)
        使用SSIM的互补值：1 - SSIM
        """
        try:
            # 确保尺寸一致
            if img1.shape != img2.shape:
                # 缩放到相同大小
                from PIL import Image as PILImage
                h, w = min(img1.shape[0], img2.shape[0]), min(img1.shape[1], img2.shape[1])
                img1 = np.array(PILImage.fromarray(img1).resize((w, h)))
                img2 = np.array(PILImage.fromarray(img2).resize((w, h)))

            # 计算SSIM
            score = ssim(img1, img2, data_range=255)
            # 返回差异分数（1-SSIM）
            return 1.0 - score
        except Exception as e:
            print(f"[关键帧提取] SSIM计算错误: {e}")
            # 回退到简单像素差异
            return self._simple_diff(img1, img2)

    def _simple_diff(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """简单像素差异计算（回退方案）"""
        try:
            diff = np.abs(img1.astype(float) - img2.astype(float))
            return float(np.mean(diff) / 255.0)
        except Exception:
            return 0.0

    def _uniform_sample(self, frames: list[ScreenFrame], count: int) -> list[KeyFrame]:
        """均匀采样帧"""
        if len(frames) <= count:
            return [KeyFrame(f, 0.5, i) for i, f in enumerate(frames)]

        step = len(frames) / count
        keyframes = []
        for i in range(count):
            idx = int(i * step)
            keyframes.append(KeyFrame(
                frame=frames[idx],
                diff_score=0.5,
                index=idx
            ))
        return keyframes

    @staticmethod
    def save_keyframes(keyframes: list[KeyFrame], output_dir: Path) -> list[Path]:
        """将关键帧保存为图片文件"""
        output_dir.mkdir(parents=True, exist_ok=True)
        saved_paths = []

        for i, kf in enumerate(keyframes):
            filename = f"keyframe_{i:02d}_{kf.time_str.replace(':', '')}.jpg"
            filepath = output_dir / filename

            img = Image.fromarray(kf.image)
            img.save(filepath, "JPEG", quality=config.SCREEN_QUALITY)
            saved_paths.append(filepath)

        return saved_paths
