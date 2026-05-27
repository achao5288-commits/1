"""
物理世界 Ctrl+Z - 报告生成模块 (升级版)
支持双报告模式、并行任务卡片、GIF时间线、生产力曲线
"""
import time
import shutil
from pathlib import Path
from datetime import datetime

from jinja2 import Template
from PIL import Image
import numpy as np

import config
from keyframe_extractor import KeyFrame
from visual_tools import GifTimelineGenerator, ProductivityChartGenerator, PrivacyBlurProcessor


# ============== HTML报告模板（升级版 - 并行任务卡片 + 可视化）==============
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title_prefix }}工作报告 | {{ report_time }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, {{ theme_gradient }});
            min-height: 100vh; padding: 20px;
        }
        .container {
            max-width: 960px; margin: 0 auto;
            background: white; border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            padding: 40px; overflow: hidden;
        }
        .header {
            text-align: center; margin-bottom: 30px;
            border-bottom: 2px solid #eee; padding-bottom: 20px;
        }
        .header h1 { color: #333; font-size: 28px; margin-bottom: 8px; }
        .header .subtitle { color: #666; font-size: 14px; }
        .header .badge {
            display: inline-block; padding: 4px 12px; border-radius: 20px;
            font-size: 11px; font-weight: bold; margin-top: 8px;
            background: {{ badge_bg }}; color: {{ badge_color }};
        }

        /* 核心指标卡片 */
        .metrics {
            display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px;
            margin: 20px 0;
        }
        .metric-card {
            background: #f8f9fa; border-radius: 12px; padding: 16px;
            text-align: center; border: 1px solid #eee;
        }
        .metric-card .value { font-size: 24px; font-weight: bold; color: #333; }
        .metric-card .label { font-size: 11px; color: #888; margin-top: 4px; }

        /* 并行任务卡片 */
        .parallel-tasks { margin: 30px 0; }
        .parallel-tasks h2 { color: #333; margin-bottom: 16px; font-size: 20px; }
        .task-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }
        .task-card {
            border-radius: 12px; padding: 20px; position: relative;
            border-left: 4px solid; transition: transform 0.2s;
        }
        .task-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
        .task-card.deep_coding { border-color: #667eea; background: #f0f0ff; }
        .task-card.doc_writing { border-color: #10b981; background: #f0fdf4; }
        .task-card.communication { border-color: #f59e0b; background: #fffbeb; }
        .task-card.research { border-color: #8b5cf6; background: #faf5ff; }
        .task-card.entertainment { border-color: #ec4899; background: #fdf2f8; }
        .task-card.development { border-color: #667eea; background: #f0f0ff; }
        .task-card.design { border-color: #06b6d4; background: #ecfeff; }
        .task-card.strategy { border-color: #f97316; background: #fff7ed; }
        .task-card.other { border-color: #6b7280; background: #f9fafb; }
        .task-card .task-header { display: flex; justify-content: space-between; align-items: center; }
        .task-card .task-id {
            font-size: 11px; font-weight: bold; padding: 2px 8px;
            border-radius: 10px; background: rgba(0,0,0,0.1);
        }
        .task-card .task-duration { font-size: 11px; color: #666; }
        .task-card .task-desc { font-size: 15px; font-weight: 600; margin: 10px 0 6px; color: #333; }
        .task-card .task-detail { font-size: 13px; color: #666; line-height: 1.5; }
        .task-card .task-app { font-size: 11px; color: #999; margin-top: 8px; }
        .task-card .task-score {
            position: absolute; top: 16px; right: 16px;
            font-size: 20px; font-weight: bold;
        }

        /* GIF时间线 */
        .gif-section { margin: 30px 0; text-align: center; }
        .gif-section img {
            max-width: 100%; border-radius: 12px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.15);
        }

        /* 生产力曲线 */
        .chart-section { margin: 30px 0; text-align: center; }
        .chart-section img, .chart-section object {
            max-width: 100%; border-radius: 12px;
        }

        /* 时间线 */
        .timeline { margin: 30px 0; }
        .timeline h2 { color: #333; margin-bottom: 20px; font-size: 20px; }
        .timeline-item {
            display: flex; margin-bottom: 16px;
            border-left: 3px solid #667eea; padding-left: 20px;
            padding-bottom: 8px;
        }
        .timeline-item .time {
            font-size: 12px; color: #667eea; font-weight: bold;
            min-width: 65px; padding-top: 2px;
        }
        .timeline-item .content { flex: 1; }
        .timeline-item .content h4 { color: #333; margin-bottom: 4px; font-size: 14px; }
        .timeline-item .content p { color: #666; font-size: 13px; }

        /* 截图网格 */
        .screenshots { margin: 30px 0; }
        .screenshots h2 { color: #333; margin-bottom: 16px; }
        .screenshot-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
        .screenshot-card {
            border-radius: 8px; overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08); border: 1px solid #eee;
        }
        .screenshot-card img { width: 100%; height: auto; display: block; }
        .screenshot-card .caption {
            padding: 10px 12px; font-size: 12px; color: #666;
            background: #f9f9f9; border-top: 1px solid #eee;
        }

        /* 摄像头 */
        .webcam-section { margin: 24px 0; text-align: center; }
        .webcam-section h3 { color: #333; margin-bottom: 12px; }
        .webcam-section img {
            width: 100px; height: 100px; border-radius: 50%;
            object-fit: cover; border: 3px solid #667eea; margin: 5px;
        }

        /* 亮点 */
        .highlights {
            background: linear-gradient(135deg, #f0f9ff, #e0f2fe);
            border-radius: 12px; padding: 20px; margin: 24px 0;
        }
        .highlights h3 { color: #0369a1; margin-bottom: 12px; font-size: 16px; }
        .highlights li {
            color: #333; margin: 8px 0; list-style: none;
            font-size: 14px; padding-left: 20px; position: relative;
        }
        .highlights li::before { content: "✨ "; position: absolute; left: 0; }

        /* 洞察 */
        .insight {
            background: #fef3c7; border-radius: 12px; padding: 16px 20px;
            margin: 20px 0; border-left: 4px solid #f59e0b;
        }
        .insight .label { font-size: 11px; color: #92400e; font-weight: bold; }
        .insight .text { font-size: 14px; color: #78350f; margin-top: 4px; }

        .footer {
            text-align: center; margin-top: 30px; padding-top: 20px;
            border-top: 1px solid #eee; color: #999; font-size: 12px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{{ title_emoji }} {{ title_prefix }}工作报告</h1>
            <div class="subtitle">{{ time_range }} | 物理世界 Ctrl+Z 自动生成</div>
            <div class="badge">{{ mode_badge }}</div>
        </div>

        <!-- 核心指标 -->
        <div class="metrics">
            <div class="metric-card">
                <div class="value" style="color:{{ score_color }}">{{ productivity_score }}</div>
                <div class="label">生产力评分</div>
            </div>
            <div class="metric-card">
                <div class="value">{{ task_count }}</div>
                <div class="label">并行任务数</div>
            </div>
            <div class="metric-card">
                <div class="value">{{ tools_count }}</div>
                <div class="label">使用工具</div>
            </div>
            <div class="metric-card">
                <div class="value">{{ work_category }}</div>
                <div class="label">工作类别</div>
            </div>
        </div>

        <!-- 一句话摘要 -->
        <div class="insight">
            <div class="label">📋 工作摘要</div>
            <div class="text">{{ summary }}</div>
        </div>

        {% if parallel_tasks %}
        <!-- 并行任务卡片 -->
        <div class="parallel-tasks">
            <h2>🎯 任务分解</h2>
            <div class="task-grid">
                {% for task in parallel_tasks %}
                <div class="task-card {{ task.category }}">
                    <div class="task-header">
                        <span class="task-id">任务 {{ task.task_id }}</span>
                        <span class="task-duration">{{ task.duration_seconds }}秒</span>
                    </div>
                    <div class="task-score" style="color:{{ task.score_color }}">{{ task.productivity }}</div>
                    <div class="task-desc">{{ task.description }}</div>
                    <div class="task-detail">{{ task.detail }}</div>
                    <div class="task-app">📱 {{ task.app }} | ⏱ {{ task.time_range }}</div>
                </div>
                {% endfor %}
            </div>
        </div>
        {% endif %}

        {% if gif_path %}
        <!-- GIF时间线 -->
        <div class="gif-section">
            <h2>🎬 操作回放</h2>
            <img src="{{ gif_path }}" alt="屏幕操作GIF回放">
        </div>
        {% endif %}

        {% if chart_path %}
        <!-- 生产力曲线 -->
        <div class="chart-section">
            <h2>📈 生产力曲线</h2>
            <object type="image/svg+xml" data="{{ chart_path }}"></object>
        </div>
        {% endif %}

        {% if tasks %}
        <!-- 详细时间线 -->
        <div class="timeline">
            <h2>📋 详细时间线</h2>
            {% for task in tasks %}
            <div class="timeline-item">
                <div class="time">{{ task.time }}</div>
                <div class="content">
                    <h4>{{ task.description }}</h4>
                    <p>{{ task.app }} | {{ task.detail }}</p>
                </div>
            </div>
            {% endfor %}
        </div>
        {% endif %}

        {% if screenshots %}
        <!-- 关键截图 -->
        <div class="screenshots">
            <h2>🖼️ 关键截图</h2>
            <div class="screenshot-grid">
                {% for img in screenshots %}
                <div class="screenshot-card">
                    <img src="{{ img.path }}" alt="截图{{ loop.index }}">
                    <div class="caption">{{ img.time }} - {{ img.description }}</div>
                </div>
                {% endfor %}
            </div>
        </div>
        {% endif %}

        {% if webcam_shots %}
        <div class="webcam-section">
            <h3>👤 在岗证明</h3>
            {% for cam in webcam_shots %}
            <img src="{{ cam.path }}" alt="在岗照片">
            {% endfor %}
        </div>
        {% endif %}

        {% if highlights %}
        <div class="highlights">
            <h3>工作亮点</h3>
            <ul>
                {% for highlight in highlights %}
                <li>{{ highlight }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}

        {% if professional_insight %}
        <div class="insight">
            <div class="label">💡 专业洞察</div>
            <div class="text">{{ professional_insight }}</div>
        </div>
        {% endif %}

        <div class="footer">
            报告由 <strong>物理世界 Ctrl+Z</strong> 自动生成 | {{ generation_time }}
        </div>
    </div>
</body>
</html>
"""


class ReportGenerator:
    """
    报告生成器（升级版）
    支持双报告模式、并行任务卡片、GIF时间线、生产力曲线
    """

    def __init__(self):
        self.format = config.REPORT_FORMAT
        self.output_dir = config.OUTPUT_DIR
        self.gif_generator = GifTimelineGenerator()
        self.chart_generator = ProductivityChartGenerator()
        self.privacy_processor = PrivacyBlurProcessor()

    def generate(
        self,
        ai_results: dict,
        keyframes: list[KeyFrame],
        webcam_frames: list = None,
    ) -> dict[str, Path]:
        """
        生成报告（支持双模式）
        
        Args:
            ai_results: AI分析结果，包含 "internal" 和/或 "external" 键
            keyframes: 关键帧列表
            webcam_frames: 摄像头帧列表
            
        Returns:
            dict: {"internal": Path, "external": Path} 生成的报告路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_dir = self.output_dir / f"report_{timestamp}"
        report_dir.mkdir(parents=True, exist_ok=True)

        generated_reports = {}

        # 生成对内报告
        if "internal" in ai_results:
            internal_dir = report_dir / "internal"
            internal_dir.mkdir(exist_ok=True)
            path = self._generate_single_report(
                ai_result=ai_results["internal"],
                keyframes=keyframes,
                webcam_frames=webcam_frames,
                output_dir=internal_dir,
                mode="internal",
            )
            generated_reports["internal"] = path

        # 生成对外报告（含隐私模糊）
        if "external" in ai_results:
            external_dir = report_dir / "external"
            external_dir.mkdir(exist_ok=True)

            # 对外模式使用隐私模糊后的关键帧
            external_keyframes = self.privacy_processor.process_keyframes_for_external(keyframes)

            path = self._generate_single_report(
                ai_result=ai_results["external"],
                keyframes=external_keyframes,
                webcam_frames=webcam_frames,
                output_dir=external_dir,
                mode="external",
            )
            generated_reports["external"] = path

        return generated_reports

    def _generate_single_report(
        self,
        ai_result: dict,
        keyframes: list[KeyFrame],
        webcam_frames: list,
        output_dir: Path,
        mode: str,
    ) -> Path:
        """生成单份报告"""

        # 保存截图
        screenshots_dir = output_dir / "screenshots"
        screenshots_dir.mkdir(exist_ok=True)
        screenshot_info = self._save_screenshots(keyframes, screenshots_dir, ai_result)

        # 保存摄像头
        webcam_info = []
        if webcam_frames and config.INCLUDE_WEBCAM_IN_REPORT:
            webcam_dir = output_dir / "webcam"
            webcam_dir.mkdir(exist_ok=True)
            webcam_info = self._save_webcam_frames(webcam_frames, webcam_dir)

        # 生成GIF时间线
        gif_path = None
        if config.INCLUDE_GIF_TIMELINE and keyframes:
            gif_file = output_dir / "timeline.gif"
            result = self.gif_generator.generate(keyframes, gif_file)
            if result:
                gif_path = "timeline.gif"

        # 生成生产力曲线
        chart_path = None
        if config.INCLUDE_PRODUCTIVITY_CHART:
            chart_file = output_dir / "productivity.svg"
            timeline_data = ai_result.get("productivity_timeline", [])
            result = self.chart_generator.generate(timeline_data, chart_file)
            if result:
                chart_path = "productivity.svg"

        # 准备模板数据
        template_data = self._prepare_template_data(
            ai_result, screenshot_info, webcam_info, gif_path, chart_path, mode
        )

        # 渲染HTML报告
        report_path = self._render_html(template_data, output_dir)

        print(f"[报告生成] {mode}模式 → {report_path}")
        return report_path

    def _save_screenshots(self, keyframes: list[KeyFrame], output_dir: Path, ai_result: dict) -> list[dict]:
        """保存关键帧截图"""
        frame_descriptions = ai_result.get("frame_descriptions", [])
        info_list = []

        for i, kf in enumerate(keyframes):
            filename = f"screen_{i:02d}.jpg"
            filepath = output_dir / filename

            img = Image.fromarray(kf.image)
            img.save(filepath, "JPEG", quality=config.SCREEN_QUALITY)

            description = "工作截图"
            for fd in frame_descriptions:
                if fd.get("index") == i:
                    description = fd.get("description", description)
                    break

            info_list.append({
                "path": f"screenshots/{filename}",
                "time": kf.time_str,
                "description": description,
            })

        return info_list

    def _save_webcam_frames(self, webcam_frames: list, output_dir: Path) -> list[dict]:
        """保存摄像头帧"""
        info_list = []
        count = min(3, len(webcam_frames))
        step = max(1, len(webcam_frames) // count)

        for i in range(0, len(webcam_frames), step):
            if len(info_list) >= count:
                break
            wf = webcam_frames[i]
            filename = f"webcam_{len(info_list):02d}.jpg"
            filepath = output_dir / filename

            img_rgb = wf.image[:, :, ::-1] if len(wf.image.shape) == 3 else wf.image
            img = Image.fromarray(img_rgb)
            img.save(filepath, "JPEG", quality=70)
            info_list.append({"path": f"webcam/{filename}", "time": wf.time_str})

        return info_list

    def _prepare_template_data(
        self, ai_result: dict, screenshots: list, webcam_shots: list,
        gif_path: str, chart_path: str, mode: str
    ) -> dict:
        """准备模板渲染数据"""
        now = datetime.now()
        score = ai_result.get("productivity_score", 70)

        # 根据模式设置主题
        if mode == "external":
            theme_gradient = "#667eea 0%, #764ba2 100%"
            title_prefix = "📊 "
            title_emoji = "📊"
            badge_bg = "#dbeafe"
            badge_color = "#1e40af"
            mode_badge = "🎯 对外汇报版 · 可直接提交"
        else:
            theme_gradient = "#0f2027 0%, #203a43 50%, #2c5364 100%"
            title_prefix = "🔍 "
            title_emoji = "🔍"
            badge_bg = "#fef3c7"
            badge_color = "#92400e"
            mode_badge = "🔒 对内真实版 · 仅供个人复盘"

        # 分数颜色
        if score >= 80:
            score_color = "#10b981"
        elif score >= 60:
            score_color = "#f59e0b"
        else:
            score_color = "#ef4444"

        # 处理并行任务卡片
        parallel_tasks = ai_result.get("parallel_tasks", [])
        for task in parallel_tasks:
            task_score = task.get("productivity", 70)
            if task_score >= 80:
                task["score_color"] = "#10b981"
            elif task_score >= 60:
                task["score_color"] = "#f59e0b"
            else:
                task["score_color"] = "#ef4444"

        tools_used = ai_result.get("tools_used", [])

        return {
            "report_time": now.strftime("%Y年%m月%d日 %H:%M"),
            "time_range": f"过去 {config.SCREEN_BUFFER_SECONDS} 秒",
            "generation_time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "theme_gradient": theme_gradient,
            "title_prefix": title_prefix,
            "title_emoji": title_emoji,
            "badge_bg": badge_bg,
            "badge_color": badge_color,
            "mode_badge": mode_badge,
            "summary": ai_result.get("summary", "工作进行中"),
            "work_category": ai_result.get("work_category", "综合工作"),
            "productivity_score": score,
            "score_color": score_color,
            "task_count": len(parallel_tasks) or len(ai_result.get("tasks", [])),
            "tools_count": len(tools_used),
            "tools_used": ", ".join(tools_used) if tools_used else "—",
            "parallel_tasks": parallel_tasks,
            "tasks": ai_result.get("tasks", []),
            "screenshots": screenshots,
            "webcam_shots": webcam_shots,
            "gif_path": gif_path,
            "chart_path": chart_path,
            "highlights": ai_result.get("highlights", []),
            "professional_insight": ai_result.get("professional_insight", ""),
        }

    def _render_html(self, data: dict, report_dir: Path) -> Path:
        """渲染HTML报告"""
        template = Template(HTML_TEMPLATE)
        content = template.render(**data)
        report_path = report_dir / "report.html"
        report_path.write_text(content, encoding="utf-8")
        return report_path
