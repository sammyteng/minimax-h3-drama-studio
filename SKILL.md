---
name: minimax-h3-drama-studio
description: Use when creating live-action or cinematic AI short dramas, writing high-detail storyboard scripts, fixing shot-to-shot continuity or audio seams, or batch-rendering 1080P videos with MiniMax H3 on Colab GPUs.
---

# MiniMax H3 电影级 AI 短剧 / 漫剧全链路工业流水线

## 概览

用 **MiniMax H3（1080P 音画同出大模型）+ Google Colab 云卡 + 本地 FFmpeg 精剪** 工业化生产 `1920×1080` 横屏电影质感 AI 短剧的完整作业规范。

> **核心原则**：不要让视频模型自己脑补画风、台词和运镜——先用 35mm 电影剧照锁脸，再用 H3 原厂六段式 `Ref2VA` 精确驱动每一镜 5 秒内的物理动作与 `<d>[Chinese]</d>` 同期对口型，最后用连续底噪 + 影调拉齐解决碎切感。

---

## 一、 怎么写剧本 & 整细节

**禁止写“小说式概括”或纯站桩对话**。每集按 **60 秒（12 镜 × 5 秒）黄金四象限**推进，每一镜写死 **9 大字段**：

1. **60 秒四象限节奏**：
   - `00:00–00:10` 压迫开场（运镜对比 + 前 3 秒抓眼球冲突/悬念诱饵）
   - `00:10–00:25` 规则激活与外部危机破门（微动作 + 规则/压力抛出）
   - `00:25–00:45` 反差立威与物理交锋（工具测量/取证/肢体碰撞，台词 ≤ 16 字）
   - `00:45–01:00` 信息差反转 + 结尾强悬念钩子（反杀 + 下集目标定格）
2. **细节三板斧（让画面像院线网剧的关键）**：
   - **微表情物理化**：不写“很害怕/很生气”，改写“喉结狠狠滚动、湿发贴额角、瞳孔震颤、指节攥纸泛白、强光手电光斑因手抖晃动”。
   - **5 秒三段式动作链**：把每 5 秒拆成 `0–1.5s 起势 → 1.5–3.5s 核心动作 → 3.5–5.0s 反应/落点`（只做 1 个主物理动作，防四肢撕裂）。
   - **冷暖色温编码（Chiaroscuro）**：危机区锁 `6500K` 冷青频闪荧光灯 + `5200K` 幽绿安全出口灯；安全据点锁 `3000K` 暖黄台灯硬光；严禁同一场戏光源色调乱跳。
3. **绝对避坑**：
   - 真人实拍风严禁在任何角落出现二次元、动漫、漫画、厚涂、画质堆砌口号词；
   - 画面内避免密集小字（极易变伪文字乱码），需要特写只保留 `"302"` 等 1–3 位短字符。

> 完整四象限节奏表、9 要素模板、JSON Schema 与词库见：[references/script_9element_template.md](references/script_9element_template.md)

---

## 二、 怎么写 MiniMax H3 官方提示词

严格采用 MiniMax H3 官方原厂提示词格式，按是否引用定妆图分两种写法：

- **有固定角色/固定场景的镜头 → 必须走 `Ref2VA` 六段式（`mode="ref"`）**：
  依次包含：`subject_definitions:`、`summary:`、`retention_analysis:`、`detailed_description:`、`overall_soundscape:`、`non_diegetic_music:`。
- **无露脸人物的纯微距手部/物体特写 → 走 `T2VA` 三段式（`mode="text"`）**：
  依次包含：`integrated_multimodal_description:`、`overall_soundscape:`、`non_diegetic_music:`。

### 源码级铁律（必须遵守）
1. **`@ImageN` 绑定顺序与禁传 `final_prompt`**：向 `H3_Toybox` 发 `/api/generate` 时，Prompt 中必须用 `@Image1`、`@Image2`、`@Image3` 依次引用 `tray` 中的素材，且 **绝不传 `final_prompt` 字段**（否则服务端 `resolve_mentions()` 不执行，图片无法挂载也不会转成 `<Picture N>`）。
2. **官方三维运镜词法**：`运镜类型（Push In / Pull Out / Pan Right / Tilt Down / Tracking Shot / Static Shot / Shake Slightly）` + `幅度（with small/large amplitude）` + `速度（at slow/fast speed）`。
3. **中文原生对口型 & 画外音**：
   - 同期开口：`<Subject 1> (S1) says in a calm, steady young Chinese male baritone: <d>[Chinese] 门锁被动过，刚才有人进来。</d>`
   - 画外独白（必须锁死不张嘴）：`says in an off-screen voiceover: <d>[Chinese] ...</d> while his lips remain completely closed.`
4. **声画分层**：环境音与物理撞击放 `overall_soundscape:`；只给观众听的配乐放 `non_diegetic_music:`（禁写抽象情绪词，只写乐器/速度/动态）。

> 完整官方六段式/三段式范例、运镜词表与 API 字段速查见：[references/h3_official_prompt_spec.md](references/h3_official_prompt_spec.md)

---

## 三、 怎么更连贯（四层连贯工程）

单靠“每 5 秒独立抽卡”必然觉得碎、音轨割裂。必须叠加以下四层：

| 层级 | 解决什么问题 | 落地做法 |
| :--- | :--- | :--- |
| **L1 视觉锁脸** | 切镜换脸、换衣服、换场景 | 先出 16:9 35mm 真人定妆照与空镜底图并逐张核对，再全部经 `Ref2VA` `@ImageN` 锚定 |
| **L2 物理与空间衔接** | 站位跳跃、光线方向跳变、动作断裂 | ① **精简场次**：全集收束在 2–3 个核心场景；② **同场气锁续拍**：在 `H3_Toybox` `tray` 勾选上一镜 `{id, extend: true}` 触发 `MiniMaxH3MotionContext` 钉入尾 22 帧无缝续拍，或把上一镜尾帧当下一镜首帧 |
| **L3 声线锁死** | 主角每一镜声音音色飘移 | 挑选主角表现最好的一镜（如 `S02`），截取 3–5 秒干净人声上传为 `@Audio1`（`use_audio: true`），后续全集用 `<Audio 1>` 锁定声线 |
| **L4 后期声画粘合** | 镜间音爆、响度不一、曝光闪烁 | ① 用 `scripts/h3_drama_pipeline.py --compose-only` 给每镜保留满 **5.00s** 并做 `-16 LUFS` 响度拉齐 + 首尾 `0.15s` 音频淡入淡出（**严禁直接对视频做会缩短音频长度的裸 `acrossfade` 导致音画漂移**）；② 铺一条贯穿 60s 的连续雨声/低频氛围音；③ 统一 `eq` 对比/饱和度与暗角 + 大换场 `0.15s` 淡黑过渡 |

---

## 四、 怎么用卡 & 省点防坑 SOP（Google Colab）

1. **卡型硬门槛**：H3 int8 模型硬要求算力 `>= 8.0` 且驱动 `>= 580`，**T4（7.5）跑不动，连上会直接拦截**；优先选 **L4**（约 2.73 算力点/小时，12 镜 1080P 全集约消耗 5.5–6.4 点，单镜约 9 分钟含下载），赶时间切 **A100 / H100**。
2. **装机省时省显存配置**：
   - Cell 2 取消勾选 `INCLUDE_REWRITER`（`False`）与 `INSTALL_IMAGE`（`False`）——直接手写官方标准 Prompt，可省下约 17 GB 下载与显存；
   - Cell 3 取消勾选 `SAVE_TO_DRIVE`（`False`），避免 OAuth 授权弹窗阻塞；
   - Cell 4 默认起隧道若撞 Cloudflare `429`，立即换命令重试：`cloudflared tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:8190`。
3. **代理长连接与防休眠分工**：
   - 若本机或代理环境会掐断 `colab exec` 的 `wss://` 长连接，用浏览器打开 `H3_Toybox.ipynb` 跑 Cell 1–4 拉起隧道并**每 20 分钟滚动/轻点空白处保活一次**（防 Colab 60 分钟闲置回收）；隧道一通立刻切回本机纯 CLI 跑批处理；
   - **本机防休眠**：启动长跑脚本时（macOS 可前置 `caffeinate -i`），防止合盖或息屏打断轮询。
4. **首镜闪电质检 & 收工止损**：
   - 先用 `--only-shot S02` 跑 1 镜人物出场镜头：用 `ffprobe`、`volumedetect` 与抽帧检查真人质感 + 原生声音有效后，再跑其余镜头（脚本自动 `[SKIP]` 已下完的镜号）；
   - **跑完立刻释放云卡**：浏览器端执行 `Disconnect and delete runtime` 并检查 `Manage sessions` 为空，终端用 `colab usage` 核验无活跃占卡。

> 完整从零打开 `H3_Toybox.ipynb`、选卡、隧道排障与停卡图文步骤见：[references/colab_setup_guide.md](references/colab_setup_guide.md)

---

## 五、 通用生产脚本调用

已沉淀为跨平台开箱即用脚本：[scripts/h3_drama_pipeline.py](scripts/h3_drama_pipeline.py)

```bash
# 1. 离线全量自检（查定妆照、JSON 中 @ImageN 顺序、无 final_prompt、字幕叠层）
python3 ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir "<项目目录>" --dry-run

# 2. 首镜闪电质检（仅跑指定镜号）
python3 -u ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir "<项目目录>" --tunnel "https://<your-tunnel>.trycloudflare.com" --only-shot S02

# 3. 断点续传跑完其余镜头 + 自动合成连贯 1080P 成片（macOS 可加 caffeinate -i）
python3 -u ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir "<项目目录>" --tunnel "https://<your-tunnel>.trycloudflare.com" \
  --title "剧名 · 第一集"

# 4. 零算力重新合片（仅用本地 clips/ 调整字幕、底噪、影调或过渡，可指定 --font）
python3 -u ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir "<项目目录>" --compose-only --title "剧名 · 第一集"
```
