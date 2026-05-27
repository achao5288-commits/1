"""
物理世界 Ctrl+Z - 可视化工具模块
生成GIF时间线动图、生产力曲线SVG图、隐私模糊处理
"""
import io
import time
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import config
from screen_recorder import ScreenFrame
from keyframe_extractor import KeyFrame


class GifTimelineGenerator:
    """
    GIF时间线生成器
    将关键帧序列合成为循环播放的GIF动图
    """

    def generate(self, keyframes: list[KeyFrame], output_path: Path) -> Path:
        """
        生成GIF时间线动图
        
        Args:
            keyframes: 关键帧列表
            output_path: 输出文件路径
            
        Returns:
            生成的GIF文件路径
        """
        if not keyframes:
            return None

        frames = []
        for kf in keyframes:
            img = Image.fromarray(kf.image)
            # 缩放到合理大小
            img = img.resize((480, int(480 * img.height / img.width)), Image.LANCZOS)
            # 添加时间戳水印
            img = self._add_timestamp_overlay(img, kf.time_str)
            frames.append(img)

        if not frames:
            return None

        # 保存为GIF
        output_path.parent.mkdir(parents=True, exist_ok=True)
        frames[0].save(
            output_path,
            save_all=True,
            append_images=frames[1:],
            duration=1500,  # 每帧1.5秒
            loop=0,         # 无限循环
            optimize=True,
        )

        print(f"[GIF生成] 完成 → {output_path} ({len(frames)}帧)")
        return output_path

    def _add_timestamp_overlay(self, img: Image.Image, time_str: str) -> Image.Image:
        """在图片底部添加时间戳水印"""
        draw = ImageDraw.Draw(img)

        # 绘制半透明底栏
        bar_height = 28
        bar_y = img.height - bar_height
        draw.rectangle(
            [(0, bar_y), (img.width, img.height)],
            fill=(0, 0, 0, 180)
        )

        # 绘制时间文字
        try:
            font = ImageFont.truetype("arial.ttf", 16)
        except OSError:
            font = ImageFont.load_default()

        draw.text(
            (10, bar_y + 5),
            f"⏱ {time_str}",
            fill=(255, 255, 255),
            font=font,
        )

        return img


class ProductivityChartGenerator:
    """
    生产力曲线图生成器
    生成类似股票K线的SVG生产力波动图
    """

    def generate(self, productivity_timeline: list[dict], output_path: Path) -> Path:
        """
        生成生产力曲线SVG图
        
        Args:
            productivity_timeline: [{"time": "14:30:00", "score": 90}, ...]
            output_path: 输出文件路径
        """
        if not productivity_timeline:
            # 生成默认数据
            productivity_timeline = [
                {"time": "开始", "score": 75},
                {"time": "结束", "score": 80},
            ]

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # SVG参数
        width = 600
        height = 200
        padding = 40
        chart_width = width - 2 * padding
        chart_height = height - 2 * padding

        scores = [item["score"] for item in productivity_timeline]
        times = [item.get("time", f"T{i}") for i, item in enumerate(productivity_timeline)]

        # 计算坐标
        n = len(scores)
        points = []
        for i, score in enumerate(scores):
            x = padding + (i / max(1, n - 1)) * chart_width
            y = padding + chart_height - (score / 100) * chart_height
            points.append((x, y))

        # 生成SVG
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">',
            '  <defs>',
            '    <linearGradient id="grad" x1="0%" y1="0%" x2="0%" y2="100%">',
            '      <stop offset="0%" style="stop-color:#667eea;stop-opacity:0.3"/>',
            '      <stop offset="100%" style="stop-color:#667eea;stop-opacity:0.05"/>',
            '    </linearGradient>',
            '  </defs>',
            # 背景
            f'  <rect width="{width}" height="{height}" fill="#1a1a2e" rx="8"/>',
            # 网格线
        ]

        # 水平网格线 + 标签
        for score_val in [25, 50, 75, 100]:
            y = padding + chart_height - (score_val / 100) * chart_height
            svg_parts.append(
                f'  <line x1="{padding}" y1="{y}" x2="{width-padding}" y2="{y}" '
                f'stroke="#333" stroke-width="0.5" stroke-dasharray="4,4"/>'
            )
            svg_parts.append(
                f'  <text x="{padding-5}" y="{y+4}" text-anchor="end" '
                f'fill="#666" font-size="10">{score_val}</text>'
            )

        # 填充区域
        if len(points) >= 2:
            area_points = [f"{p[0]},{p[1]}" for p in points]
            area_path = f"M{area_points[0]} " + " ".join(f"L{p}" for p in area_points[1:])
            area_path += f" L{points[-1][0]},{padding + chart_height} L{points[0][0]},{padding + chart_height} Z"
            svg_parts.append(f'  <path d="{area_path}" fill="url(#grad)"/>')

        # 曲线
        if len(points) >= 2:
            line_points = " ".join(f"{p[0]},{p[1]}" for p in points)
            svg_parts.append(
                f'  <polyline points="{line_points}" '
                f'fill="none" stroke="#667eea" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
            )

        # 数据点
        for i, (x, y) in enumerate(points):
            color = self._score_color(scores[i])
            svg_parts.append(f'  <circle cx="{x}" cy="{y}" r="4" fill="{color}" stroke="white" stroke-width="1.5"/>')

        # 时间标签
        for i, (x, y) in enumerate(points):
            if i == 0 or i == n - 1 or n <= 5 or i % max(1, n // 4) == 0:
                label = times[i] if len(times[i]) <= 8 else times[i][-8:]
                svg_parts.append(
                    f'  <text x="{x}" y="{height - 8}" text-anchor="middle" '
                    f'fill="#888" font-size="9">{label}</text>'
                )

        # 标题
        avg_score = sum(scores) / len(scores) if scores else 0
        svg_parts.append(
            f'  <text x="{width/2}" y="20" text-anchor="middle" '
            f'fill="white" font-size="13" font-weight="bold">'
            f'生产力指数 (平均: {avg_score:.0f}/100)</text>'
        )

        svg_parts.append('</svg>')

        svg_content = "\n".join(svg_parts)
        output_path.write_text(svg_content, encoding="utf-8")

        print(f"[生产力图] 完成 → {output_path}")
        return output_path

    def _score_color(self, score: int) -> str:
        """根据分数返回颜色"""
        if score >= 80:
            return "#10b981"
        elif score >= 60:
            return "#f59e0b"
        else:
            return "#ef4444"


class PrivacyBlurProcessor:
    """
    隐私模糊处理器
    对截图中的敏感信息进行高斯模糊处理
    """

    def __init__(self):
        self.blur_strength = config.PRIVACY_BLUR_STRENGTH

    def blur_sensitive_regions(self, image: np.ndarray) -> np.ndarray:
        """
        对图像中的潜在敏感区域进行模糊处理
        
        策略：
        - 对图像边缘区域（通常是聊天列表、通知栏）进行模糊
        - 保留中心主要工作区域清晰
        """
        if not config.PRIVACY_BLUR_ENABLED:
            return image

        img = Image.fromarray(image)
        width, height = img.size

        # 创建模糊版本
        blurred = img.filter(ImageFilter.GaussianBlur(radius=self.blur_strength))

        # 创建蒙版：中心清晰，边缘模糊
        mask = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(mask)

        # 中心70%区域保持清晰
        margin_x = int(width * 0.15)
        margin_y = int(height * 0.1)
        draw.rectangle(
            [margin_x, margin_y, width - margin_x, height - margin_y],
            fill=255
        )

        # 平滑过渡
        mask = mask.filter(ImageFilter.GaussianBlur(radius=20))

        # 合并清晰和模糊图层
        result = Image.composite(img, blurred, mask)

        return np.array(result)

    def full_blur_image(self, image: np.ndarray) -> np.ndarray:
        """完全模糊整张图片（用于高敏感度场景）"""
        img = Image.fromarray(image)
        blurred = img.filter(ImageFilter.GaussianBlur(radius=self.blur_strength))
        return np.array(blurred)

    def blur_text_regions(self, image: np.ndarray) -> np.ndarray:
        """
        模糊图片中可能包含文字的区域
        使用简单的边缘检测来定位文字密集区域
        """
        if not config.PRIVACY_BLUR_ENABLED:
            return image

        img = Image.fromarray(image)
        width, height = img.size

        # 策略：对左侧边栏（通常是聊天列表）和顶部（标签栏）模糊
        blurred = img.copy()
        regions_to_blur = []

        if config.PRIVACY_BLUR_CHAT_NAMES:
            # 左侧20%区域（聊天列表）
            regions_to_blur.append((0, 0, int(width * 0.2), height))

        if config.PRIVACY_BLUR_EMAIL_TITLES:
            # 顶部15%区域（标题栏/标签栏）
            regions_to_blur.append((0, 0, width, int(height * 0.08)))

        for region in regions_to_blur:
            cropped = img.crop(region)
            cropped_blurred = cropped.filter(
                ImageFilter.GaussianBlur(radius=self.blur_strength)
            )
            blurred.paste(cropped_blurred, region[:2])

        return np.array(blurred)

    def process_keyframes_for_external(self, keyframes: list[KeyFrame]) -> list[KeyFrame]:
        """为对外报告处理所有关键帧的隐私模糊"""
        if not config.PRIVACY_BLUR_ENABLED:
            return keyframes

        processed = []
        for kf in keyframes:
            blurred_image = self.blur_text_regions(kf.image)
            # 创建新的KeyFrame对象，替换图像
            new_frame = ScreenFrame(image=blurred_image, timestamp=kf.frame.timestamp)
            from keyframe_extractor import KeyFrame as KF
            processed.append(KF(frame=new_frame, diff_score=kf.diff_score, index=kf.index))

        print(f"[隐私处理] 已对 {len(processed)} 个关键帧执行模糊处理")
        return processed
