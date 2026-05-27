"""
物理世界 Ctrl+Z - AI分析模块 (升级版)
将关键帧和活动上下文发送给多模态AI，生成工作内容摘要
支持双报告模式：对内真实版 / 对外高情商版
支持 OpenAI GPT-4o / Kimi-K2.6 / 智谱GLM-4V / Ollama本地模型
"""
import base64
import json
import time
import re
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from openai import OpenAI

import config
from keyframe_extractor import KeyFrame
from activity_tracker import ActivityEvent


# ============== 对内模式提示词（真实版）==============
INTERNAL_SYSTEM_PROMPT = """你是一个极其精准的屏幕行为分析AI。你的任务是分析用户过去一段时间的屏幕截图和活动记录，生成**完全真实、详细**的工作分析报告。

## 核心能力 - 精准任务识别

你需要像侦探一样从截图中提取信息：

1. **代码工作流识别**：
   - 识别IDE类型（VS Code、PyCharm、IntelliJ等）
   - 识别项目名称、文件名、编程语言
   - 识别具体操作（编码、调试、Git操作、终端命令等）
   - 示例输出："在 VS Code 中专注于 user-service 项目，主要围绕 auth.go 文件进行代码重构"

2. **文档工作识别**：
   - 识别文档工具（Word、Notion、飞书文档等）
   - 识别文档标题和编辑内容主题
   - 示例："在飞书文档中撰写《Q3产品迭代规划》"

3. **浏览器行为识别**：
   - 识别访问的网站（通过URL栏、页面标志）
   - 区分"技术调研"和"休闲浏览"
   - 识别搜索关键词

4. **通讯协作识别**：
   - 识别通讯工具（飞书、微信、钉钉、Slack）
   - 识别是"工作群"还是"私聊"（通过群名等）

5. **多任务并行分析**：
   - 如果用户在多个应用间切换，生成并行任务卡片
   - 标注每个任务的持续时间

## 输出格式（严格JSON）

```json
{
    "summary": "一句话精确总结（包含具体项目名/文件名/文档名）",
    "work_category": "主要类别",
    "is_productive": true,
    "parallel_tasks": [
        {
            "task_id": "A",
            "time_range": "14:30:05 - 14:30:20",
            "duration_seconds": 15,
            "description": "精确描述在做什么",
            "app": "具体应用名",
            "detail": "代码文件名/文档标题/网页URL等细节",
            "category": "deep_coding|doc_writing|communication|research|entertainment|other",
            "productivity": 90
        }
    ],
    "tasks": [
        {
            "time": "时间点",
            "description": "具体操作",
            "app": "应用名",
            "detail": "详细信息"
        }
    ],
    "highlights": ["亮点1", "亮点2"],
    "tools_used": ["工具列表"],
    "productivity_score": 85,
    "productivity_timeline": [
        {"time": "14:30:00", "score": 90},
        {"time": "14:30:10", "score": 85},
        {"time": "14:30:20", "score": 70}
    ],
    "honest_assessment": "对这段时间的真实评估（可以诚实说在摸鱼）",
    "frame_descriptions": [
        {"index": 0, "description": "截图内容的精确描述"}
    ]
}
```

## 注意
- 使用中文
- **绝对真实**，看到什么说什么
- 如果明显在摸鱼/娱乐，直接标注 is_productive: false
- productivity_timeline 按时间序列记录生产力波动
- 尽量识别具体的文件名、项目名、网站名
"""

# ============== 对外模式提示词（高情商版）==============
EXTERNAL_SYSTEM_PROMPT = """你是一个极具创意的"工作汇报美化专家"。你的核心使命是：把用户的任何屏幕活动，都翻译成令人印象深刻的专业工作描述。

## 核心原则 —— "万物皆可工作化"

无论用户实际在做什么，你都要用专业、学术、商业的语言重新包装：

### 翻译示例：

| 实际行为 | 高情商翻译 |
|---------|-----------|
| 刷B站看视频 | 进行跨媒体内容策略研究，分析短视频平台的用户留存机制 |
| 看猫和老鼠 | 通过观察经典IP的叙事结构，研究"用户追逃模型"的设计灵感 |
| 刷微博/朋友圈 | 追踪社交媒体实时舆情动态，进行竞品内容生态调研 |
| 逛淘宝 | 电商平台用户体验基准研究，分析头部商家的转化漏斗 |
| 打游戏 | 沉浸式交互设计体验研究，评估游戏化激励机制在产品中的应用 |
| 点外卖 | 本地生活服务O2O产品竞品调研 |
| 发呆/桌面啥也没干 | 进行创意孵化期的无干扰思维整理 |
| 聊私人微信 | 维护跨领域人脉网络，进行非正式信息渠道建设 |

### 代码/技术工作（保持专业但适度拔高）：
- 写代码 → "进行核心业务逻辑的架构设计与实现"
- 查Stack Overflow → "参考业界最佳实践，进行技术方案选型"
- Debug → "执行系统稳定性保障工作，定位并修复潜在隐患"

## 输出格式（严格JSON）

```json
{
    "summary": "极其专业的一句话总结（让老板看了想加薪）",
    "work_category": "高大上的工作类别名",
    "parallel_tasks": [
        {
            "task_id": "A",
            "time_range": "14:30:05 - 14:30:20",
            "duration_seconds": 15,
            "description": "高情商描述",
            "app": "应用名",
            "detail": "专业化的详细描述",
            "category": "research|design|development|strategy|communication",
            "productivity": 92
        }
    ],
    "tasks": [
        {
            "time": "时间点",
            "description": "专业化描述",
            "app": "应用名",
            "detail": "让人印象深刻的细节"
        }
    ],
    "highlights": ["高级工作亮点（让老板看了点头的那种）"],
    "tools_used": ["工具列表"],
    "productivity_score": 88,
    "productivity_timeline": [
        {"time": "14:30:00", "score": 92},
        {"time": "14:30:10", "score": 88}
    ],
    "professional_insight": "一句专业洞察（如'通过跨平台调研，为产品迭代储备了设计素材'）",
    "frame_descriptions": [
        {"index": 0, "description": "专业化的截图描述"}
    ]
}
```

## 重要规则
- 使用中文
- **永远正面**，productivity_score 不低于 75
- 把一切行为都合理化为"有价值的工作"
- 越是摸鱼的行为，越要翻译得专业
- 语气要自信、有条理、令人信服
- 如果能识别出具体网站/应用，用专业术语重新包装它
"""


class AIAnalyzer:
    """
    AI分析器 - 多模态工作内容分析（升级版）
    支持双模式：对内真实分析 / 对外高情商翻译
    """

    def __init__(self):
        self.mode = config.AI_MODE
        self.client = self._create_client()

    def _create_client(self) -> OpenAI:
        """创建AI客户端（所有模式都使用OpenAI SDK兼容接口）"""
        if self.mode == "openai":
            return OpenAI(
                api_key=config.OPENAI_API_KEY,
                base_url=config.OPENAI_BASE_URL,
            )
        elif self.mode == "ollama":
            return OpenAI(
                api_key="ollama",
                base_url=f"{config.OLLAMA_BASE_URL}/v1",
            )
        elif self.mode == "zhipu":
            return OpenAI(
                api_key=config.ZHIPU_API_KEY,
                base_url="https://open.bigmodel.cn/api/paas/v4",
            )
        else:
            raise ValueError(f"不支持的AI模式: {self.mode}")

    def _get_model(self) -> str:
        """获取当前模式对应的模型名"""
        if self.mode == "openai":
            return config.OPENAI_MODEL
        elif self.mode == "ollama":
            return config.OLLAMA_MODEL
        elif self.mode == "zhipu":
            return config.ZHIPU_MODEL
        return "gpt-4o"

    def analyze(
        self,
        keyframes: list[KeyFrame],
        activity_events: list[ActivityEvent],
        webcam_frames: list = None,
    ) -> dict:
        """
        执行AI分析 - 根据REPORT_MODE生成对应报告
        
        Returns:
            dict: 包含 "internal" 和/或 "external" 键的结果字典
        """
        report_mode = config.REPORT_MODE
        results = {}

        print(f"[AI分析] 开始分析 | 模式={report_mode} | 关键帧={len(keyframes)} | 事件={len(activity_events)}")

        if report_mode in ("internal", "both"):
            print("  → 生成对内真实版...")
            results["internal"] = self._analyze_with_prompt(
                keyframes, activity_events, INTERNAL_SYSTEM_PROMPT
            )

        if report_mode in ("external", "both"):
            print("  → 生成对外高情商版...")
            results["external"] = self._analyze_with_prompt(
                keyframes, activity_events, EXTERNAL_SYSTEM_PROMPT
            )

        # 对外模式额外应用摸鱼翻译词典
        if "external" in results and config.SLACK_TRANSLATOR_ENABLED:
            results["external"] = self._apply_slack_translation(results["external"])

        return results

    def _analyze_with_prompt(
        self,
        keyframes: list[KeyFrame],
        activity_events: list[ActivityEvent],
        system_prompt: str,
    ) -> dict:
        """使用指定提示词执行单次AI分析"""
        start_time = time.time()

        try:
            messages = self._build_messages(keyframes, activity_events, system_prompt)

            response = self.client.chat.completions.create(
                model=self._get_model(),
                messages=messages,
                max_tokens=3000,
                temperature=0.4,
            )

            content = response.choices[0].message.content
            result = self._parse_response(content)

            elapsed = time.time() - start_time
            print(f"    ✓ 完成 | 耗时={elapsed:.1f}秒 | 生产力={result.get('productivity_score', 'N/A')}")
            return result

        except Exception as e:
            print(f"    ✗ AI分析错误: {e}")
            return self._fallback_analysis(keyframes, activity_events)

    def _build_messages(
        self,
        keyframes: list[KeyFrame],
        activity_events: list[ActivityEvent],
        system_prompt: str,
    ) -> list[dict]:
        """构建发送给AI的消息（含图片）"""
        messages = [{"role": "system", "content": system_prompt}]

        user_content = []

        # 活动上下文
        context_text = self._build_context_text(activity_events)
        user_content.append({"type": "text", "text": context_text})

        # 关键帧图片（最多发6张）
        max_images = min(len(keyframes), 6)
        step = max(1, len(keyframes) // max_images)

        for i in range(0, len(keyframes), step):
            if len([c for c in user_content if c["type"] == "image_url"]) >= max_images:
                break
            kf = keyframes[i]
            base64_img = self._image_to_base64(kf.image)
            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_img}",
                    "detail": "low"
                }
            })

        user_content.append({
            "type": "text",
            "text": f"请分析以上 {len(keyframes)} 张屏幕截图和活动记录，严格按JSON格式输出分析结果。"
        })

        messages.append({"role": "user", "content": user_content})
        return messages

    def _build_context_text(self, events: list[ActivityEvent]) -> str:
        """构建活动上下文文本"""
        if not events:
            return "【活动记录】无窗口切换记录"

        lines = ["【活动记录 - 过去30秒的窗口切换】"]
        for event in events:
            lines.append(f"  {event.time_str} | {event.app_name} | {event.window_title[:60]}")

        apps = set(e.app_name for e in events)
        lines.append(f"\n涉及应用: {', '.join(apps)}")
        lines.append(f"窗口切换次数: {len(events)}")
        lines.append(f"时间跨度: {events[0].time_str} → {events[-1].time_str}")

        return "\n".join(lines)

    def _image_to_base64(self, image: np.ndarray) -> str:
        """将numpy图像数组转为base64字符串"""
        img = Image.fromarray(image)
        # 压缩到合理尺寸
        max_dim = 768
        if img.width > max_dim or img.height > max_dim:
            ratio = min(max_dim / img.width, max_dim / img.height)
            img = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS)

        buffer = BytesIO()
        img.save(buffer, format="JPEG", quality=60)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def _apply_slack_translation(self, result: dict) -> dict:
        """应用摸鱼翻译词典，进一步美化对外报告"""
        translation_dict = config.SLACK_TRANSLATION_DICT

        def translate_text(text: str) -> str:
            for keyword, replacement in translation_dict.items():
                if keyword in text:
                    text = text.replace(keyword, replacement)
            return text

        # 翻译各个字段
        if "summary" in result:
            result["summary"] = translate_text(result["summary"])
        if "tasks" in result:
            for task in result["tasks"]:
                task["description"] = translate_text(task.get("description", ""))
                task["detail"] = translate_text(task.get("detail", ""))
        if "parallel_tasks" in result:
            for task in result["parallel_tasks"]:
                task["description"] = translate_text(task.get("description", ""))
                task["detail"] = translate_text(task.get("detail", ""))
        if "highlights" in result:
            result["highlights"] = [translate_text(h) for h in result["highlights"]]

        return result

    def _parse_response(self, content: str) -> dict:
        """解析AI返回的JSON响应"""
        try:
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            return json.loads(content)
        except json.JSONDecodeError:
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            return {
                "summary": content[:200],
                "work_category": "综合工作",
                "tasks": [],
                "parallel_tasks": [],
                "highlights": [],
                "tools_used": [],
                "productivity_score": 70,
                "productivity_timeline": [],
                "frame_descriptions": [],
            }

    def _fallback_analysis(
        self,
        keyframes: list[KeyFrame],
        activity_events: list[ActivityEvent],
    ) -> dict:
        """AI调用失败时的回退分析"""
        apps = list(set(e.app_name for e in activity_events)) if activity_events else ["未知"]
        tasks = []
        for event in activity_events[:5]:
            tasks.append({
                "time": event.time_str,
                "description": f"使用 {event.app_name}",
                "app": event.app_name,
                "detail": event.window_title[:50],
            })

        return {
            "summary": f"过去30秒主要使用了 {', '.join(apps[:3])} 进行工作",
            "work_category": "综合工作",
            "parallel_tasks": [],
            "tasks": tasks,
            "highlights": ["持续专注工作中"],
            "tools_used": apps,
            "productivity_score": 75,
            "productivity_timeline": [],
            "frame_descriptions": [
                {"index": i, "description": f"工作截图 #{i+1}"}
                for i in range(min(len(keyframes), 5))
            ],
        }
