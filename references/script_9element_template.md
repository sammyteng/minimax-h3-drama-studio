# 工业级 AI 短剧 9 要素精细分镜剧本规范与模板

## 一、 60 秒冲突驱动四象限结构（12 镜 × 5 秒）

| 象限 | 时间段 | 镜号参考 | 叙事任务 | 视听抓手 |
| :--- | :--- | :--- | :--- | :--- |
| **象限一：压迫开场** | `00:00–00:10` | `S01–S02` | 3 秒抓钩子 + 建立主角利益动机与极端环境 | 微距特写反差 + 缓慢后拉展露阴森空间纵深 |
| **象限二：规则激活/危机破门** | `00:10–00:25` | `S03–S05` | 激活核心道具/规则 + 外部冲突或异常涌入 | 暖灯稳压反光 + 广角手持微震破门 + 强光手电扫线索 |
| **象限三：反差立威与交锋** | `00:25–00:45` | `S06–S09` | 对手失控/恐慌 vs 主角冷静观察、硬刚或取证 | 绝对固定机位冷幽默 + 俯拍压迫感 + 低角仰拍迎难而上 |
| **象限四：信息差反转 + 钩子** | `00:45–01:00` | `S10–S12` | 意想不到的道具/证据反杀 + 抛出下一集强悬念 | 快推特写道具定胜负 + 甩摇定格众人反应 + 隔玻璃冷眼收尾 |

---

## 二、 单镜 9 要素标准 Markdown 模板

```markdown
### S0X | `00:XX–00:XX` | Ref2VA 锁脸实拍 / T2VA 物理实体特写
- **① 镜号 / 时间码 / 象限**：S0X · `00:XX–00:XX` · 象限 X：名称
- **② 景别 · 焦段 · 机位**：如 `50mm 中近景 (MCU)，楼梯缓台斜侧俯角`
- **③ 运镜三维参数**：`Push In with small amplitude at slow speed`
- **④ 场景空间与冷暖色温**：如 `3000K 暖黄钨丝台灯硬光 vs 6500K 冷青频闪走廊`
- **⑤ 角色服化道与参考资产绑定**：`@Image1` = `Asset_LeadA` (主角A · S1)；`@Image2` = `Asset_NightCorridor`
- **⑥ 5 秒三段式物理动作链**：
  - 0–1.5s：（起势与环境状态）
  - 1.5–3.5s：（单一清晰主物理动作，忌多动作堆叠）
  - 3.5–5.0s：（动作落点、对手反馈或镜头收尾）
- **⑦ 面部微表情与视线调度**：必须用生理/物理特征（下颌绷紧、喉结滚动、瞳孔微缩、指节泛白）
- **⑧ 台词设计（同期声 Dialog / 画外独白 OS）**：**主角A**：`16字以内口语化金句`（声线与语速描述）
- **⑨ 分层声音设计与 H3 官方英文 Prompt**：环境物理声 + 背景配乐（无则写 N/A）
```

---

## 三、 `shots.json` 标准数据格式

通用流水线脚本 `scripts/h3_drama_pipeline.py` 默认读取项目目录下的 `shots.json`（若不存在，则在只有一个 `*_shots*.json` 时自动识别）：

```json
[
  {
    "shot_id": "S01",
    "episode": 1,
    "index": 1,
    "timecode": "00:00–00:05",
    "mode": "text",
    "refs": [],
    "scene_break_after": false,
    "subtitle_speaker": "主角A",
    "subtitle_zh": "凌晨三点，这栋楼里本该空无一人。",
    "h3_prompt": "integrated_multimodal_description: [Shot 1] Live-action, realistic ...\n\noverall_soundscape: ...\n\nnon_diegetic_music: ..."
  },
  {
    "shot_id": "S02",
    "episode": 1,
    "index": 2,
    "timecode": "00:05–00:10",
    "mode": "ref",
    "refs": ["lead_a", "night_corridor"],
    "scene_break_after": false,
    "subtitle_speaker": "主角A",
    "subtitle_zh": "门锁被动过，刚才有人进来。",
    "h3_prompt": "subject_definitions:\n<Subject 1> ... from @Image1 ...\n<Subject 2> ... from @Image2 ...\n\nsummary:\n...\n\nretention_analysis:\n...\n\ndetailed_description:\n...\n\noverall_soundscape:\n...\n\nnon_diegetic_music:\n..."
  }
]
```

- `refs` 中的键名必须在项目 `ref_assets/` 存在对应图片（优先匹配 `ref_assets.json`，否则按文件名自动匹配 `ref_*_<key>.*` 或 `<key>.*`）。
- `scene_break_after: true` 表示该镜末尾为大空间/大时间跳转点，合片时会自动在该镜尾及下一镜首加 `0.15s` 柔和淡黑过渡。

---

## 四、 真实摄影机参数与微表情物理化词库

| 维度 | 推荐实战描述（直接可用） | 严禁写法（极易出塑料感/崩坏） |
| :--- | :--- | :--- |
| **摄影机质感** | `Live-action, realistic Chinese urban suspense thriller cinema style, ARRI Alexa 35, natural skin pores, subtle 35mm film grain` | 堆砌空洞画质口号词、二次元/手绘插画描述词 |
| **冷暖光源** | `flickering 6500K cold cyan fluorescent tube`, `steady 3000K warm yellow tungsten desk lamp`, `sickly 5200K green emergency exit glow` | 只写“阴森的光”、“恐怖的气氛” |
| **紧张恐惧** | `swallows hard, pupils trembling, sweat-dampened temples, white-knuckled grip making the flashlight beam shake` | “吓得魂飞魄散”、“脸色铁青” |
| **冷静反差** | `deadpan unblinking gaze, slightly furrowed brow with quiet focus, shoulders relaxed` | “眼中闪过一丝冷笑”、“霸气侧漏” |
| **可见文字** | 仅限 `"302"`、`"404"` 等 1–3 位英文双引号短串 | 报纸全文、长条清单文字（100% 变乱码伪字） |
