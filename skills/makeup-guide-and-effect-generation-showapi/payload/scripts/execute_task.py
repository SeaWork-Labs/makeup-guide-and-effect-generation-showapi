#!/usr/bin/env python3
"""
AI妆造指导 - 执行任务接口（真实调用时使用）
调用方式:
    python scripts/execute_task.py --img "素颜照片URL或本地路径" --makeup-prompt "妆造主题" --async

功能说明:
    提交"素颜照片 + 妆造主题"生成任务，工作流内部依次完成：合规校验、面部特征深度分析、
    化妆步骤规划、9宫格指导图生成、妆造效果图生成与结果融合。
    图片生成耗时较长，强烈建议使用异步模式（--async，默认）：
    提交后仅返回 task_id，再配合 query_task.py 轮询获取结果。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import base64
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse

# 工作流 ID
FLOW_ID = "6a63152d3c51f2e65901273d"
# 任务执行接口地址
EXECUTE_URL = f"https://route.showapi.com/flow/execute/{FLOW_ID}"
# 宽高比可选值
VALID_ASPECT_RATIOS = ("1:1", "3:4", "4:3", "16:9", "9:16")


def resolve_image_input(img_input: str) -> str:
    """
    解析并清洗图片入参，支持三种形式（入参校验与数据清洗）：
    1. 图片 URL（http:// 或 https:// 开头）→ 原样透传；
    2. 本地图片文件路径 → 读取文件内容并转为标准 Base64 编码字符串；
    3. 标准 Base64 编码字符串 → 剥离 dataURI 前缀、去除空白换行后透传。

    Args:
        img_input: 用户传入的图片描述（URL / 本地路径 / Base64 字符串）

    Returns:
        str: 可直接提交给 API 的图片字符串（URL 或纯 Base64）
    """
    img_input = (img_input or "").strip()
    if not img_input:
        raise ValueError("图片入参不能为空，请提供素颜照片的 URL、本地图片路径或 Base64 字符串。")

    # 情形1：URL 直接透传
    if img_input.lower().startswith(("http://", "https://")):
        return img_input

    # 情形2：本地文件 → 读取并 Base64 编码
    if os.path.isfile(img_input):
        with open(img_input, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    # 情形3：Base64 字符串 → 剥离 dataURI 前缀（如 data:image/jpeg;base64,xxxx）
    if img_input.lower().startswith("data:image"):
        parts = img_input.split(",", 1)
        if len(parts) == 2:
            img_input = parts[1]

    # 清理 Base64 中可能混入的换行、空格等空白字符
    return "".join(img_input.split())


def execute_task(
    img: str,
    makeup_prompt: str,
    guide_aspect_ratio: str = "1:1",
    effect_aspect_ratio: str = "3:4",
    mode: str = "async"
) -> dict:
    """
    执行 AI 妆造指导生成任务

    Args:
        img: 素颜人脸照片（必填），支持普通 URL / 本地图片路径 / 标准 Base64 编码字符串
        makeup_prompt: 妆造主题提示词（必填），如 "清冷感亚裔妆"、"新娘妆"
        guide_aspect_ratio: 9宫格指导图宽高比，可选 1:1, 3:4, 4:3, 16:9, 9:16，默认 1:1
        effect_aspect_ratio: 效果图宽高比，可选 1:1, 3:4, 4:3, 16:9, 9:16，默认 3:4
        mode: 调用模式，async（默认，推荐）或 sync（不推荐，图片生成耗时长易超时）

    Returns:
        dict: 包含 showapi_res_body、showapi_res_code 等字段的响应；
              异步模式下 showapi_res_body 含 task_id，用于后续 query_task.py 轮询查询
    """
    # 0. 入参校验与数据清洗
    if guide_aspect_ratio not in VALID_ASPECT_RATIOS:
        raise ValueError(
            f"guide_aspect_ratio 取值不合法: {guide_aspect_ratio}，可选值: {', '.join(VALID_ASPECT_RATIOS)}"
        )
    if effect_aspect_ratio not in VALID_ASPECT_RATIOS:
        raise ValueError(
            f"effect_aspect_ratio 取值不合法: {effect_aspect_ratio}，可选值: {', '.join(VALID_ASPECT_RATIOS)}"
        )
    if not makeup_prompt or not makeup_prompt.strip():
        raise ValueError("makeup_prompt 不能为空，请提供妆造主题提示词，如：清冷感亚裔妆、新娘妆。")

    image_payload = resolve_image_input(img)
    makeup_prompt = makeup_prompt.strip()

    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求体（与工作流入参对齐）
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "img": image_payload,
        "makeup_prompt": makeup_prompt,
        "guide_aspect_ratio": guide_aspect_ratio,
        "effect_aspect_ratio": effect_aspect_ratio
    }

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key.strip(), "mode": mode})
    full_url = f"{EXECUTE_URL}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 5. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="AI妆造指导 - 执行任务（提交素颜照片与妆造主题）")
    parser.add_argument("--img", "-i", required=True,
                        help="素颜人脸照片：普通 URL / 本地图片路径 / 标准 Base64 字符串")
    parser.add_argument("--makeup-prompt", "-m", required=True,
                        help="妆造主题提示词，如：清冷感亚裔妆、新娘妆")
    parser.add_argument("--guide-aspect-ratio", "-g", default="1:1",
                        choices=list(VALID_ASPECT_RATIOS),
                        help="9宫格指导图宽高比，默认 1:1")
    parser.add_argument("--effect-aspect-ratio", "-e", default="3:4",
                        choices=list(VALID_ASPECT_RATIOS),
                        help="效果图宽高比，默认 3:4")
    parser.add_argument("--async", dest="mode", action="store_const", const="async", default="async",
                        help="使用异步模式（默认，推荐）：仅返回 task_id，需配合 query_task.py 轮询结果")
    parser.add_argument("--sync", dest="mode", action="store_const", const="sync",
                        help="使用同步模式（不推荐）：阻塞等待，图片生成耗时长易超时")

    args = parser.parse_args()

    result = execute_task(
        img=args.img,
        makeup_prompt=args.makeup_prompt,
        guide_aspect_ratio=args.guide_aspect_ratio,
        effect_aspect_ratio=args.effect_aspect_ratio,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()