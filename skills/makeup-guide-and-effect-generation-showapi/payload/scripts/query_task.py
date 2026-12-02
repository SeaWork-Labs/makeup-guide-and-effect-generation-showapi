#!/usr/bin/env python3
"""
AI妆造指导 - 异步任务查询接口（真实调用时使用）
调用方式: python scripts/query_task.py --task-id "任务ID"

功能说明:
    根据 execute_task.py 返回的 task_id，轮询查询妆造指导任务的执行状态与结果。
    任务完成前返回中间状态，完成时一次性返回：
    面部特征分析（face_features）、化妆步骤列表（makeup_steps）、
    9宫格指导图（guide_image_url）、效果图（effect_image_url）与融合结果（final_result）。
    图片生成耗时较长（工作流内部单图最长轮询1200秒），建议每5-10秒查询一次，直至返回完整结果。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse

# 任务查询接口地址模板
QUERY_URL_TEMPLATE = "https://route.showapi.com/flow/task/query/{task_id}"


def query_task(task_id: str) -> dict:
    """
    查询异步任务结果

    Args:
        task_id: 异步任务ID（由 execute_task.py 返回）

    Returns:
        dict: 任务查询结果；任务完成时包含 face_features、makeup_steps、
              guide_image_url、effect_image_url、final_result 等完整字段
    """
    # 0. 入参校验与数据清洗
    task_id = (task_id or "").strip()
    if not task_id:
        raise ValueError("task_id 不能为空，请提供 execute_task 返回的任务ID。")

    # 1. 获取凭证：优先环境变量，无则运行时交互式询问
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求（task_id 做 URL 编码，防止特殊字符破坏路径）
    url = QUERY_URL_TEMPLATE.format(task_id=urllib.parse.quote(task_id))
    headers = {
        "Content-Type": "application/json"
    }

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key.strip()})
    full_url = f"{url}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(full_url, headers=headers, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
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
    parser = argparse.ArgumentParser(description="AI妆造指导 - 异步任务查询（轮询任务状态与结果）")
    parser.add_argument("--task-id", "-t", required=True, help="异步任务ID（由 execute_task.py 返回）")

    args = parser.parse_args()

    result = query_task(args.task_id)

    # 输出完整查询结果；若任务仍在生成中，可稍后再次调用本脚本继续轮询
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()