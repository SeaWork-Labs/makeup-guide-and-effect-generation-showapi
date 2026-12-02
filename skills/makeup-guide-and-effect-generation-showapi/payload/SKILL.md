---
name: makeup-guide-and-effect-generation-showapi
description: 上传素颜照片与妆造主题，自动完成面部特征深度分析，生成最多9步定制化化妆步骤、带步骤标注与中文说明的9宫格指导图，以及保持人物一致性的妆造效果图；适用于个人美妆学习跟练、妆容教程制作、美妆内容创作、妆造方案预览场景
dependency:
  python: []
---

# AI妆造指导

## 任务目标
- 上传一张素颜人脸照片 + 妆造主题，一键生成「面部特征分析 → 化妆步骤 → 9宫格指导图 → 妆造效果图」的完整妆造方案
- 具备合规校验、素颜面部特征深度分析、妆造步骤专业规划、9宫格指导图生成、人物一致性效果图生成、结果融合输出能力
- 触发场景：个人美妆学习跟练、美妆教程/图文内容制作、妆造方案预览与比稿、美妆博主批量内容创作

## 能力组成

### 能力流程描述
该技能以「素颜照片（img，必填）+ 妆造主题提示词（makeup_prompt，必填）」为核心输入，可选指定9宫格指导图宽高比（guide_aspect_ratio，默认 1:1）与效果图宽高比（effect_aspect_ratio，默认 3:4），整体流程分为十个阶段：

1. **合规校验优化（step_0）**：对输入的照片与妆造主题进行内容合规校验与优化，是全流程的前置守门节点，保障生成内容安全合规。
2. **素颜面部特征深度分析（step_1）**：深度分析图中素颜人脸特征，覆盖四个维度——肤质与肤色基调、脸型轮廓、五官比例与特点（眼/眉/鼻/唇/颧骨）、现有皮肤问题（痘/斑/黑眼圈），输出结构化面部特征文本。
3. **妆造步骤专业规划（step_2）**：以「妆造主题 + 面部特征」为依据，规划定制化化妆步骤（最多9步），每步包含步骤序号（step_num）、关键部位（key_area）、操作动作（action）、使用产品（product）与简体中文说明（instruction_cn）。
4. **9宫格指导图提示词构建（step_3）**：基于规划好的化妆步骤，构建9宫格指导图的绘制提示词。
5. **效果图提示词构建（step_4）**：以「妆造主题 + 面部特征」构建效果图绘制提示词，与阶段3/4并行执行。
6. **异步生成9宫格指导图（step_5）**：以素颜照片为参考图，按指定宽高比异步生成包含步骤标注与中文说明的9宫格指导图。
7. **轮询9宫格指导图生成状态（step_6）**：以5秒间隔轮询指导图生成状态，最长等待1200秒，直至任务成功。
8. **异步生成效果图（step_7）**：以素颜照片为参考图保持人物一致性，按指定宽高比异步生成最终妆造效果图。
9. **轮询效果图生成状态（step_8）**：以5秒间隔轮询效果图生成状态，最长等待1200秒，直至任务成功。
10. **妆造结果融合输出（step_9）**：将化妆步骤、9宫格指导图、效果图进行逻辑融合，输出图文语义对齐的步骤指导列表（steps_guide）、图片资源集合（images）与整体妆造总结建议（summary）。

**执行顺序与数据流转方式**：面部特征分析结果（step_1）同时供「妆造步骤规划」（step_2）与「效果图提示词构建」（step_4）消费，形成两条并行支路——「步骤规划 → 指导图提示词 → 指导图生成 → 轮询」支路与「效果图提示词 → 效果图生成 → 轮询」支路；两条支路各自完成后汇聚至融合输出节点，最终一次性交付全部结果。

**人机协作节点**：用户仅需提供素颜照片与妆造主题并提交任务，之后通过 task_id 轮询即可；轮询期间每轮返回的中间数据应实时同步给用户，直至拿到完整结果。

### 技能能力组成流程图
![技能能力组成流程图](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a63152d3c51f2e65901273d/snapshot/flow_chart/fd22e59b30.jpg?t=1784879696)

```mermaid
flowchart TD
    A["输入: 素颜照片 img"] --> B["合规校验优化"]
    P["输入: 妆造主题 makeup_prompt"] --> B
    B --> C["素颜面部特征深度分析"]
    P --> E["妆造步骤专业规划"]
    C --> E
    C --> F["效果图提示词构建"]
    P --> F
    E --> G["9宫格指导图提示词构建"]
    G --> H["异步生成9宫格指导图"]
    R1["输入: guide_aspect_ratio"] --> H
    A -. 参考图 .-> H
    H --> I["轮询指导图生成状态"]
    I --> J{"指导图生成成功?"}
    J -- 未完成 --> I
    J -- 成功 --> N["妆造结果融合输出"]
    F --> K["异步生成效果图"]
    R2["输入: effect_aspect_ratio"] --> K
    A -. 参考图 .-> K
    K --> L["轮询效果图生成状态"]
    L --> M{"效果图生成成功?"}
    M -- 未完成 --> L
    M -- 成功 --> N
    N --> O["输出: face_features / makeup_steps / guide_image_url / effect_image_url / final_result"]
```

## 前置准备
- 凭证：配置 ShowAPI AppKey，凭证名称：showapi_appkey
- **鉴权配置**：
  本 Skill 调用需要 AppKey 鉴权。所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`。

  ### 如何获取 AppKey
  如果你还没有 AppKey，请按以下步骤通过手机验证获取：
  1. 请用户提供手机号（中国大陆手机号）
  2. 调用发送验证码接口：
     ```
     POST https://www.showapi.com/auth/agent_sendCode
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}
     ```
     成功响应：`{"flag":true,"remark":"发送成功"}`
  3. 请用户查看手机收到的6位验证码并告诉你
  4. 调用验证接口获取 AppKey：
     ```
     POST https://www.showapi.com/auth/agent_verify
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}&code={验证码}
     ```
     成功响应：`{"flag":true,"app_key":"你的AppKey"}`
  5. 将获取到的 app_key 保存，后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数

  ### 注意事项
  - 验证码5分钟有效，每分钟只能发送1次
  - 如果手机号已注册过易源数据平台账户，会直接返回该账户的 AppKey，不会重复注册
  - AppKey 获取后请妥善保存，避免重复验证
- **接口信息**：
  - 任务执行接口：`POST https://route.showapi.com/flow/execute/6a63152d3c51f2e65901273d`，URL 查询参数携带 `appKey` 与 `mode`（async/sync），请求体（JSON）字段如下：
    | 字段 | 类型 | 必填 | 默认值 | 说明 |
    | --- | --- | --- | --- | --- |
    | img | string | 是 | - | 素颜人脸照片，支持标准 Base64 编码字符串或普通 URL |
    | makeup_prompt | string | 是 | - | 妆造主题提示词，如"清冷感亚裔妆"、"新娘妆" |
    | guide_aspect_ratio | string | 否 | 1:1 | 9宫格指导图宽高比（可选值：1:1, 3:4, 4:3, 16:9, 9:16） |
    | effect_aspect_ratio | string | 否 | 3:4 | 效果图宽高比（可选值：1:1, 3:4, 4:3, 16:9, 9:16） |
  - 任务查询接口：`GET https://route.showapi.com/flow/task/query/{task_id}`，URL 查询参数携带 `appKey`
- 模拟体验：无 appKey 时，系统自动触发模拟调用，直接返回完整结果，快速预览生成效果
- 依赖：仅使用 Python 标准库，无需安装第三方包

## 操作步骤
### 模拟体验流程（无 appKey）
1. **自动触发模拟调用**
   系统检测到未配置 appKey 时，自动向 `https://www.showapi.com/_nuxt3/api/2405-105` 发送 POST 请求（body: `{"flow_id":"6a63152d3c51f2e65901273d"}`），直接获取完整模拟生成结果。**此过程为一次性返回，不执行 execute_task.py 和 query_task.py。**

2. **可视化预览**
   将返回的 JSON 结果以 HTML 形式可视化展示，重点呈现9宫格指导图与妆造效果图。

3. **引导真实调用**
   提示用户当前为无 appKey 的模拟运行结果。如需真实调用，请通过手机验证获取 AppKey（步骤见「前置准备-鉴权配置」），并在后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数。

### 标准流程（有 appKey，强制异步执行）
1. **收集用户需求**
   收集素颜人脸照片（普通 URL、本地图片路径或标准 Base64 字符串，必填）、妆造主题提示词（如"清冷感亚裔妆"、"新娘妆"，必填），确认9宫格指导图与效果图的宽高比（选填，默认分别为 1:1 与 3:4）。

2. **异步提交生成任务**
   调用脚本异步执行妆造指导生成任务，**仅返回唯一 task_id**，不阻塞等待。
   调用示例（图片 URL）：
   ```bash
   python scripts/execute_task.py --img "https://showapi-pub-hangzhou.oss-cn-hangzhou.aliyuncs.com/huangye/img_497f596a-e226-45c6-994a-0544f59a3914.jpg" --makeup-prompt "清冷感亚裔妆" --guide-aspect-ratio 1:1 --effect-aspect-ratio 3:4 --async
   ```
   本地图片可直接传路径，脚本会自动转为 Base64：
   ```bash
   python scripts/execute_task.py --img "/path/to/face.jpg" --makeup-prompt "新娘妆"
   ```

3. **轮询查询任务结果（必选）**
   使用 task_id 循环查询任务状态，**每一轮轮询后，即时将当前返回的核心资料同步反馈给用户**，直至获取完整结果。图片生成耗时较长（工作流内部单图最长轮询1200秒、间隔5秒），脚本侧建议每5-10秒查询一次。
   调用示例：
   ```bash
   python scripts/query_task.py --task-id "返回的task_id值"
   ```
4. 等待结果完成
  必须轮询直到完成。

5. **结果解析与落地应用**
   提取面部特征分析（face_features）、化妆步骤列表（makeup_steps）、9宫格指导图（guide_image_url）与效果图（effect_image_url），结合 final_result 中的图文对齐步骤指导（steps_guide）与妆造总结建议（summary）进行跟练或内容制作。

6. 生成html页面
   生成一个简单的html页面来融合返回的主要信息，特别是图片。

## 使用示例
### 示例1：清冷感亚裔妆全流程指导
- 输入：一张素颜正脸照 + 妆造主题"清冷感亚裔妆"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：面部特征深度分析 + 最多9步定制化化妆步骤 + 9宫格指导图 + 人物一致性效果图 + 融合妆造建议
- 配置要点：guide_aspect_ratio=1:1，effect_aspect_ratio=3:4

### 示例2：新娘妆教程内容制作
- 输入：素颜照 + 妆造主题"新娘妆"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：可直接用于图文教程的9宫格步骤指导图与成妆效果图
- 配置要点：指导图比例可选 3:4 竖版，更适合小红书/公众号排版

### 示例3：美妆博主多风格批量创作
- 输入：同一素颜照分别搭配"纯欲妆"、"通勤淡妆"、"烟熏妆"等主题批量提交
- 流程：多次异步提交 → 分别轮询查询（每轮反馈进度/数据）
- 产出：多套妆造方案，横向对比不同风格的化妆步骤与上脸效果
- 配置要点：效果图比例可选 9:16 适配短视频封面/竖屏展示

## 生成效果示例
### 描述
任务完成后返回五类核心数据，结构与含义如下：
- **face_features（string）**：素颜面部特征深度分析文本，涵盖肤质与肤色基调、脸型轮廓、五官比例与特点、现有皮肤问题四个维度；
- **makeup_steps（array，最多9步）**：定制化化妆步骤列表，每步包含 step_num（步骤序号）、key_area（关键部位）、action（操作动作）、product（使用产品）、instruction_cn（简体中文说明）；
- **guide_image_url（url）**：9宫格指导图链接，图内包含各步骤标注与中文说明，可与 makeup_steps 逐条对应跟练；
- **effect_image_url（url）**：妆造效果图链接，基于参考照片保持人物一致性的最终成妆效果；
- **final_result（object）**：融合交付结果，包含图片资源集合（images）、图文语义对齐的步骤指导列表（steps_guide）与整体妆造总结建议（summary）。

可视化呈现建议：指导图与效果图以图片形式直接展示；化妆步骤以有序列表或表格呈现，并与9宫格各宫格逐一对应。

### 输出案例
> 说明：若输出结果包含图片，**优先插入对应图片资源**，之后再输出 JSON / Markdown 格式的文本内容。

![生成效果示例1](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a63152d3c51f2e65901273d/snapshot/caseImgs/eb8b6f7b5c.png?t=1784879615)

![生成效果示例2](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a63152d3c51f2e65901273d/snapshot/caseImgs/03d7814721.png?t=1784879616)

![生成效果示例3](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a63152d3c51f2e65901273d/snapshot/caseImgs/d40d332cfa.png?t=1784879617)

接口返回数据的实际形态示例（节选）：
```json
{
  "showapi_res_body": {
    "face_features": "肤质中性偏干，肤色为自然冷调白皙；脸型呈椭圆形，轮廓柔和；五官比例协调——细长丹凤眼、平直眉、鼻梁挺直、唇形适中、颧骨略高；眼下有轻度黑眼圈，面部无明显痘痘与色斑。",
    "makeup_steps": [
      {
        "step_num": 1,
        "key_area": "底妆",
        "action": "均匀涂抹粉底",
        "product": "保湿型粉底液",
        "instruction_cn": "取适量粉底液点涂于面部，用湿润美妆蛋由面中部向外拍开，眼下轻拍遮盖黑眼圈。"
      },
      {
        "step_num": 2,
        "key_area": "眉部",
        "action": "描画平直眉形",
        "product": "灰棕色眉粉",
        "instruction_cn": "沿原生眉形平缓描画，眉尾自然收细，压低眉峰以强化清冷感。"
      }
    ],
    "guide_image_url": "https://oss.showapi.com/.../guide_grid.jpg",
    "effect_image_url": "https://oss.showapi.com/.../effect.jpg",
    "final_result": {
      "images": {
        "guide_image_url": "https://oss.showapi.com/.../guide_grid.jpg",
        "effect_image_url": "https://oss.showapi.com/.../effect.jpg"
      },
      "steps_guide": [
        {
          "step_num": 1,
          "key_area": "底妆",
          "instruction_cn": "均匀涂抹粉底",
          "image_url": "https://oss.showapi.com/.../guide_grid.jpg#step-1"
        }
      ],
      "summary": "整体妆造以清冷感为核心：底妆轻薄透亮、眉形平直压低眉峰、眼影以低饱和大地色晕染、唇色选冷调豆沙。建议按9宫格指导图逐步跟练，重点关注眼下遮瑕与颧骨修容的自然过渡。"
    }
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 资源索引
- [scripts/execute_task.py](scripts/execute_task.py)：异步提交妆造指导生成任务（真实调用时使用）
- [scripts/query_task.py](scripts/query_task.py)：轮询查询异步任务结果（真实调用时使用）

## 响应数据结构
### 1. 异步任务提交响应
```json
{
  "showapi_res_body": {
    "task_id": "唯一任务ID",
    "status": "pending",
    "msg": "任务已提交，正在异步处理中"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

### 2. 任务查询响应（单轮轮询返回数据，需实时同步给用户）
```json
{
  "showapi_res_body": {
    "face_features": "面部特征深度分析结果文本",
    "makeup_steps": [
      {
        "step_num": 1,
        "key_area": "关键部位",
        "action": "操作动作",
        "product": "使用产品",
        "instruction_cn": "简体中文说明"
      }
    ],
    "guide_image_url": "9宫格指导图URL",
    "effect_image_url": "妆造效果图URL",
    "final_result": {
      "images": {
        "guide_image_url": "9宫格指导图URL",
        "effect_image_url": "妆造效果图URL"
      },
      "steps_guide": ["图文对齐的步骤指导列表"],
      "summary": "妆造总结建议"
    }
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```
任务生成期间轮询可能返回中间状态（如 status 为 pending/processing/running），需持续轮询直至返回上述完整结果。

## 异常说明
- **凭证异常**：AppKey 缺失、为空或无效时，脚本抛出 ValueError / 鉴权错误，请按「前置准备」重新获取并配置 AppKey。
- **入参异常**：img 为空、makeup_prompt 为空、宽高比取值不在可选范围（1:1, 3:4, 4:3, 16:9, 9:16）时，脚本直接抛出 ValueError，不发请求。
- **合规拦截**：照片或妆造主题未通过合规校验时，接口返回业务错误（showapi_res_code != 0），请更换素材或调整妆造主题。
- **生成超时**：工作流内部单图轮询超时为1200秒，超时后任务失败，请稍后重试。
- **网络异常**：HTTPError / URLError 等统一封装为异常抛出（含状态码与原因），请检查网络连通性后重试。

## 注意事项
1. img 为必填项，支持普通 URL 或标准 Base64 编码字符串；请提供清晰、正脸、光线均匀的素颜照片，照片质量直接影响面部特征分析与生成效果。
2. makeup_prompt 为必填项，建议使用明确的妆造主题，如"清冷感亚裔妆"、"新娘妆"、"通勤淡妆"。
3. 所有任务**强制异步执行**，不支持同步模式（图片生成耗时较长，同步易超时）。
4. 轮询查询过程中，**每次获取接口返回数据后，立即将主要内容反馈给用户**。
5. 图片生成耗时较长，脚本侧轮询建议每5-10秒一次，耐心等待至任务完成，请勿中途放弃。
6. 涉及人脸图像，请确保已获得照片本人的授权同意，并遵守平台内容合规要求；工作流内置合规校验环节，不合规输入将被拦截。
7. 该技能预估单次调用约 0.46（含模型推理价格），实际费用以平台结算为准。
8. **模拟运行说明**：无 appKey 时系统自动触发模拟调用，一次性返回完整 JSON 结果，不经过 execute_task.py 和 query_task.py，结果仅作效果预览，非真实生成内容。如需真实调用，请通过手机验证获取 AppKey 并配置。