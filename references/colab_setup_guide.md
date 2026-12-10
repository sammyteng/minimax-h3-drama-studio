# Google Colab GPU 从零启动与省点操作指南

本文档面向首次在 Google Colab 上部署 **MiniMax H3 (`H3_Toybox`)** 后端并配合本地 `h3_drama_pipeline.py` 批量出片的完整步骤。

---

## Step 1：在 Colab 打开 `H3_Toybox.ipynb`

直接通过以下链接在 Google Colab 中打开开源推理笔记本（来自 [`dseditor/minimax-h3-colab`](https://github.com/dseditor/minimax-h3-colab)）：

- **一键直达**：https://colab.research.google.com/github/dseditor/minimax-h3-colab/blob/main/H3_Toybox.ipynb

> 如需保存自己的参数开关，建议在 Colab 菜单栏点击 **File → Save a copy in Drive** 后再运行。

---

## Step 2：选择符合硬门槛的 GPU 运行时

菜单栏点击 **Runtime → Change runtime type → Hardware accelerator: GPU**。

| GPU 型号 | 架构算力 | 是否支持 H3 int8 | 说明与建议 |
| :--- | :--- | :--- | :--- |
| **L4**（首选） | `8.9` | 支持 | 约 **2.73 算力点/小时**，实测 12 镜 × 5 秒 1080P 全集约消耗 **5.5–6.4 点**（单镜含下载约 9 分钟），性价比最高 |
| **A100 / H100** | `8.0` / `9.0` | 支持 | 推理速度更快，适合赶时间或单集多轮重抽 |
| **T4** | `7.5` | **不支持** | H3 int8 硬要求算力 `>= 8.0` 且 NVIDIA 驱动 `>= 580`，T4 会被直接拦截 |

---

## Step 3：配置并依次运行 Cell 1–4

按以下省显存/防阻塞开关依次运行笔记本前 4 个单元格：

1. **Cell 1（环境与显卡检查）**：
   - 直接运行，确认显卡算力 `>= 8.0`、驱动 `>= 580` 无报错。
2. **Cell 2（模型下载与组件开关 — 关键省流）**：
   - 取消勾选 **`INCLUDE_REWRITER = False`**
   - 取消勾选 **`INSTALL_IMAGE = False`**
   - 原因：本流水线使用本地写好的官方标准六段式/三段式 Prompt 与前期定妆照，关闭这两项可立省约 **17 GB** 模型下载时间与显存。
3. **Cell 3（存储开关 — 防授权阻塞）**：
   - 取消勾选 **`SAVE_TO_DRIVE = False`**
   - 原因：避免弹出 Google Drive OAuth 授权阻塞后台自动化，所有成片由本地脚本通过 HTTPS 拉取落盘。
4. **Cell 4（启动服务与公网隧道）**：
   - 启动 `H3_Toybox` 服务（默认监听本地 `127.0.0.1:8190`）与 Cloudflare Quick Tunnel。
   - 成功后在输出日志末尾找到并复制：
     `https://<your-tunnel>.trycloudflare.com`
   - **若默认隧道触发 Cloudflare `429` 限流**，在 Colab 新建一个代码格执行 HTTP/2 模式手动拉起隧道：
     ```bash
     !cloudflared tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:8190
     ```

---

## Step 4：本机联调、首镜质检与防掉线运行

拿到隧道 URL 后，切回**本地终端**完成所有批量任务（无需在 Colab 网页点单张生成）：

```bash
# 1. 验证隧道是否打通（返回 JSON 列表即为正常）
curl -sS "https://<your-tunnel>.trycloudflare.com/api/jobs"

# 2. 离线检查本地素材与 Prompt 绑定（零算力）
python3 ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir ./my_drama_ep01 --dry-run

# 3. 首镜闪电质检（先跑 S02 确认真人质感与原生对口型音频正常）
python3 -u ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir ./my_drama_ep01 \
  --tunnel "https://<your-tunnel>.trycloudflare.com" \
  --only-shot S02

# 4. 断点续传跑完其余镜头并自动合成 1080P 成片
#    macOS 建议前置 caffeinate -i 防止息屏/休眠中断轮询
python3 -u ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir ./my_drama_ep01 \
  --tunnel "https://<your-tunnel>.trycloudflare.com" \
  --title "剧名 · 第一集"
```

### 保活建议
- Google Colab 免费/Pro+ 标签页若连续约 60 分钟无页面交互可能触发闲置断连，**每 20 分钟在 Colab 页面滚动或轻点一次空白处即可保活**。
- 脚本内置 `[SKIP]` 断点续传：任何已完整落盘（`> 1 MB`）的镜头 MP4 都会自动跳过；若中途断卡，重开隧道替换 `--tunnel` 参数重跑即可续上。

---

## Step 5：跑完立刻释放云卡（止损铁律）

成片落盘并通过 `ffprobe` / `volumedetect` 验收后，**第一时间停卡避免空烧算力**：

1. 在 Colab 网页点击 **Runtime → Disconnect and delete runtime**；
2. 打开 **Runtime → Manage sessions**，确认活跃会话列表为空；
3. 若本机装有官方 `colab` CLI，可运行 `colab usage` 核验当前活跃占卡数为 `0`、消耗速率为 `0.00/hr`。

---

## 常见排障速查

| 现象 | 原因 | 解决方法 |
| :--- | :--- | :--- |
| 启动提示不支持当前 GPU | 分配到了 `T4`（算力 `7.5`）或驱动版本过旧 | 切换至 `L4` / `A100` / `H100` |
| `cloudflared` 报 `429 Too Many Requests` | Cloudflare 默认 QUIC 节点限流 | 改用 `--protocol http2` 参数手动起隧道 |
| 本地终端用 `colab exec` 连不上但浏览器正常 | 本地代理掐断 `wss://` WebSocket 长连接 | 浏览器跑 Cell 1–4 拿 HTTPS 隧道 URL，本地全程只走 HTTPS API |
| 跑了一半 Colab 断开重连 | 长时间无操作触发闲置回收或电脑休眠 | 重跑 Cell 4 拿新隧道 URL，本地加 `--tunnel <新URL>` 断点续传 |
