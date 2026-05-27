"""
物理世界 Ctrl+Z - 全局配置
"""
import os
from pathlib import Path

# ============== 基础路径 ==============
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"          # 生成报告的输出目录
TEMP_DIR = BASE_DIR / "temp"              # 临时文件目录
OUTPUT_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)

# ============== 录制配置 ==============
# 屏幕录制
SCREEN_FPS = 1                            # 屏幕捕获帧率 (帧/秒)，1fps低开销
SCREEN_BUFFER_SECONDS = 30                # 环形缓冲区保留秒数 (默认30秒)
SCREEN_QUALITY = 70                       # JPEG压缩质量 (0-100)
SCREEN_SCALE = 0.5                        # 截图缩放比例 (节省内存)

# 摄像头录制
WEBCAM_ENABLED = True                     # 是否启用摄像头
WEBCAM_FPS = 0.5                          # 摄像头捕获帧率 (0.5 = 每2秒一帧)
WEBCAM_DEVICE_INDEX = 0                   # 摄像头设备索引
WEBCAM_RESOLUTION = (640, 480)            # 摄像头分辨率

# ============== 快捷键配置 ==============
HOTKEY = "ctrl+shift+z"                   # 全局快捷键 (避免与系统Ctrl+Z冲突)
HOTKEY_DISPLAY = "Ctrl+Shift+Z"           # 显示用名称

# ============== AI 分析配置 ==============
# 模式: "openai" | "ollama" | "zhipu" 
# openai模式兼容所有OpenAI SDK接口的服务（Kimi、DeepSeek、OpenRouter等）
AI_MODE = "openai"  # 可选: "openai" | "ollama" | "zhipu"

# OpenAI 兼容接口配置（支持 GPT-4o / Kimi-K2.6 / DeepSeek 等）
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.siliconflow.cn/v1")
OPENAI_MODEL = "Pro/moonshotai/Kimi-K2.6"                  # 硅基流动 Kimi-K2.6

# Ollama 本地模型配置 (隐私模式)
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llava"                    # 支持视觉的本地模型

# 智谱AI配置 (国内替代)
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_MODEL = "glm-4v-plus"

# ============== 关键帧提取配置 ==============
KEYFRAME_MIN_DIFF = 0.15                  # 画面变化阈值 (0-1)，越小越敏感
KEYFRAME_MAX_COUNT = 10                   # 最多提取的关键帧数量
KEYFRAME_MIN_INTERVAL = 2                 # 两个关键帧最小间隔(秒)

# ============== 报告配置 ==============
REPORT_FORMAT = "html"                     # 报告格式: "markdown" | "html"
REPORT_LANGUAGE = "zh"                    # 报告语言
REPORT_STYLE = "professional"             # 报告风格: "professional" | "casual" | "detailed"
INCLUDE_WEBCAM_IN_REPORT = True           # 是否在报告中包含摄像头截图
INCLUDE_TIMELINE = True                   # 是否包含时间线
INCLUDE_GIF_TIMELINE = True               # 是否生成GIF动图时间线
INCLUDE_PRODUCTIVITY_CHART = True         # 是否生成生产力曲线图

# ============== 双报告模式 ==============
# "internal": 对内模式 - 完整真实记录，用于个人复盘
# "external": 对外模式 - 自动应用"摸鱼翻译"+隐私模糊，可直接提交
# "both":    同时生成两份报告
REPORT_MODE = "both"                      # "internal" | "external" | "both"

# ============== 摸鱼翻译官配置 ==============
SLACK_TRANSLATOR_ENABLED = True           # 是否启用摸鱼行为艺术化包装
# 自定义摸鱼翻译词典（可扩展）
SLACK_TRANSLATION_DICT = {
    "B站": "视频内容平台调研",
    "微博": "社交媒体热点事件追踪与竞品舆情监控",
    "抖音": "短视频平台UX交互模式分析",
    "小红书": "生活方式平台用户研究",
    "微信": "即时通讯协作与信息同步",
    "淘宝": "电商平台竞品分析与供应链调研",
    "知乎": "专业知识社区深度调研",
    "YouTube": "国际视频内容标杆研究",
    "Twitter": "全球社交媒体趋势分析",
    "游戏": "交互设计与用户参与度模型研究",
    "聊天": "跨部门协作沟通与信息对齐",
    "外卖": "本地生活服务O2O模式研究",
    "购物": "消费者行为学研究与市场趋势分析",
}

# ============== 隐私保护配置 ==============
PRIVACY_BLUR_ENABLED = True               # 是否对外报告自动模糊敏感信息
PRIVACY_BLUR_CHAT_NAMES = True            # 模糊聊天列表名称
PRIVACY_BLUR_CODE_VARS = True             # 模糊代码变量名
PRIVACY_BLUR_EMAIL_TITLES = True          # 模糊邮件标题
PRIVACY_BLUR_STRENGTH = 15               # 高斯模糊强度 (px)

# ============== 活动追踪配置 ==============
TRACK_WINDOW_TITLES = True                # 追踪窗口标题
TRACK_APP_SWITCHES = True                 # 追踪应用切换

# ============== 系统配置 ==============
LOG_LEVEL = "INFO"                        # 日志级别
NOTIFICATION_ENABLED = True               # 是否启用系统通知
