"""
物理世界 Ctrl+Z - 主程序入口
整合所有模块：后台录制 → 快捷键触发 → 关键帧提取 → AI分析 → 生成报告
"""
import os
import sys
import time
import threading
from pathlib import Path

import keyboard

import config
from screen_recorder import ScreenRecorder
from webcam_recorder import WebcamRecorder
from activity_tracker import ActivityTracker
from keyframe_extractor import KeyframeExtractor
from ai_analyzer import AIAnalyzer
from report_generator import ReportGenerator


class PhysicalCtrlZ:
    """
    物理世界 Ctrl+Z 主控制器
    
    核心流程：
    1. 启动后台静默录制（屏幕 + 摄像头 + 活动追踪）
    2. 监听全局快捷键
    3. 触发时：提取关键帧 → AI分析 → 生成报告
    """

    def __init__(self):
        # 初始化各模块
        self.screen_recorder = ScreenRecorder()
        self.webcam_recorder = WebcamRecorder()
        self.activity_tracker = ActivityTracker()
        self.keyframe_extractor = KeyframeExtractor()
        self.ai_analyzer = AIAnalyzer()
        self.report_generator = ReportGenerator()

        # 状态
        self._running = False
        self._generating = False  # 防止重复触发

    def start(self):
        """启动所有后台服务"""
        print("=" * 60)
        print("  🎬 物理世界 Ctrl+Z - 启动中...")
        print("=" * 60)
        print()

        # 启动录制模块
        self.screen_recorder.start()
        self.webcam_recorder.start()
        self.activity_tracker.start()

        # 注册全局快捷键
        keyboard.add_hotkey(config.HOTKEY, self._on_hotkey_triggered)
        self._running = True

        print()
        print("=" * 60)
        print(f"  ✅ 系统就绪！按 [{config.HOTKEY_DISPLAY}] 生成工作报告")
        print(f"  📹 屏幕录制: {config.SCREEN_FPS} FPS | 缓冲 {config.SCREEN_BUFFER_SECONDS}秒")
        print(f"  📷 摄像头: {'已启用' if self.webcam_recorder.is_running else '已禁用'}")
        print(f"  🤖 AI模式: {config.AI_MODE} ({self.ai_analyzer._get_model()})")
        print(f"  📁 输出目录: {config.OUTPUT_DIR}")
        print("  ❌ 按 [Ctrl+C] 退出程序")
        print("=" * 60)
        print()

    def stop(self):
        """停止所有服务"""
        print("\n[系统] 正在关闭...")
        self._running = False
        keyboard.unhook_all()
        self.screen_recorder.stop()
        self.webcam_recorder.stop()
        self.activity_tracker.stop()
        print("[系统] 已安全退出")

    def _on_hotkey_triggered(self):
        """快捷键触发回调"""
        if self._generating:
            print("[系统] 报告正在生成中，请稍候...")
            return

        # 在新线程中执行生成，避免阻塞快捷键监听
        thread = threading.Thread(target=self._generate_report, daemon=True)
        thread.start()

    def _generate_report(self):
        """执行完整的报告生成流程（升级版 - 支持双报告模式）"""
        self._generating = True
        start_time = time.time()

        try:
            print()
            print("🚀" + "=" * 50)
            print(f"  [{config.HOTKEY_DISPLAY}] 触发！开始生成工作报告...")
            print(f"  🎯 报告模式: {config.REPORT_MODE}")
            print("=" * 52)

            # Step 1: 获取缓冲区数据
            print("\n[Step 1/4] 📦 获取录制数据...")
            screen_frames = self.screen_recorder.get_recent_frames()
            webcam_frames = self.webcam_recorder.get_recent_frames()
            activity_events = self.activity_tracker.get_recent_events()

            print(f"  • 屏幕帧: {len(screen_frames)}")
            print(f"  • 摄像头帧: {len(webcam_frames)}")
            print(f"  • 活动事件: {len(activity_events)}")

            if not screen_frames:
                print("  ⚠️ 缓冲区为空，请等待几秒再试")
                return

            # Step 2: 提取关键帧
            print("\n[Step 2/4] 🔍 提取关键帧...")
            keyframes = self.keyframe_extractor.extract(screen_frames)
            print(f"  • 提取关键帧: {len(keyframes)} 个")

            # Step 3: AI分析（双模式）
            print("\n[Step 3/4] 🤖 AI分析中（请稍候）...")
            ai_results = self.ai_analyzer.analyze(
                keyframes=keyframes,
                activity_events=activity_events,
                webcam_frames=webcam_frames,
            )

            # 输出分析结果摘要
            for mode_key in ("internal", "external"):
                if mode_key in ai_results:
                    r = ai_results[mode_key]
                    label = "对内" if mode_key == "internal" else "对外"
                    print(f"  • [{label}] {r.get('summary', '分析完成')[:40]}")
                    print(f"    生产力: {r.get('productivity_score', 'N/A')}/100")

            # Step 4: 生成报告（含 GIF + 生产力图 + 隐私模糊）
            print("\n[Step 4/4] 📝 生成报告...")
            report_paths = self.report_generator.generate(
                ai_results=ai_results,
                keyframes=keyframes,
                webcam_frames=webcam_frames,
            )

            # 完成
            elapsed = time.time() - start_time
            print()
            print("✅" + "=" * 50)
            print(f"  报告生成完成！耗时 {elapsed:.1f} 秒")
            for mode_key, path in report_paths.items():
                label = "🔒 对内真实版" if mode_key == "internal" else "📊 对外汇报版"
                print(f"  {label}: {path}")
            print("=" * 52)
            print()

            # 打开对外版（如果有），否则打开对内版
            open_path = report_paths.get("external") or report_paths.get("internal")
            if open_path:
                self._open_report(open_path)

            if config.NOTIFICATION_ENABLED:
                self._send_notification(open_path)

        except Exception as e:
            print(f"\n❌ 报告生成失败: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self._generating = False

    def _open_report(self, report_path: Path):
        """尝试在系统默认应用中打开报告"""
        try:
            os.startfile(str(report_path))
        except Exception:
            pass  # 非Windows系统或无法打开

    def _send_notification(self, report_path: Path):
        """发送系统通知"""
        try:
            # Windows Toast通知
            from ctypes import windll
            windll.user32.MessageBeep(0x00000040)  # 播放提示音
        except Exception:
            pass

    def run_forever(self):
        """主循环 - 保持程序运行"""
        self.start()
        try:
            while self._running:
                time.sleep(0.5)
                # 定期输出状态（可选）
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()


def check_environment():
    """检查运行环境"""
    print("[环境检查]")

    # 检查API配置
    if config.AI_MODE == "openai" and not config.OPENAI_API_KEY:
        print("  ⚠️  未设置 OPENAI_API_KEY 环境变量")
        print("     请设置: set OPENAI_API_KEY=你的密钥")
        print("     或修改 config.py 中的 AI_MODE 为 'ollama' 使用本地模型")
        print()

    if config.AI_MODE == "zhipu" and not config.ZHIPU_API_KEY:
        print("  ⚠️  未设置 ZHIPU_API_KEY 环境变量")
        print()

    # 检查输出目录
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    config.TEMP_DIR.mkdir(exist_ok=True)
    print(f"  ✅ 输出目录: {config.OUTPUT_DIR}")
    print()


def main():
    """主入口函数"""
    print()
    print("╔══════════════════════════════════════════════════════╗")
    print("║          🎬 物理世界 Ctrl+Z                          ║")
    print("║    实时录制屏幕 → 一键生成AI工作报告                   ║")
    print("╚══════════════════════════════════════════════════════╝")
    print()

    # 环境检查
    check_environment()

    # 创建并启动主控制器
    app = PhysicalCtrlZ()
    app.run_forever()


if __name__ == "__main__":
    main()
