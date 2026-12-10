# MiniMax H3 官方提示词规范与 `H3_Toybox` 接口速查

> 对齐 MiniMax H3 官方 `VIDEO_PROMPT_WRITING_GUIDE_ref_en.md`、`VIDEO_PROMPT_WRITING_GUIDE_base_en.md` 与 `dseditor/minimax-h3-colab` `server.py` 接口设计。

---

## 一、 `Ref2VA` 六段式标准结构（人物锁脸 / 场景 / 声线参考必用）

> **顺序死律**：`H3_Toybox` 的 `resolve_mentions()` 按文本中首次出现顺序绑定 `@Image1`、`@Image2`、`@Image3` 与 `@Audio1`。必须在 `subject_definitions:` 第一行先写 `@Image1`，第二行写 `@Image2`，依次递增，**且提交时绝不传 `final_prompt` 字段**。

```text
subject_definitions:
<Subject 1> is the 28-year-old male investigator from @Image1, with damp short black hair, wearing a dark-navy trench coat and a brushed silver collar pin.
<Subject 2> is the damp 1990s apartment corridor from @Image2, with wet terrazzo floor, flickering cold cyan tube light, and a warm-lit security glass booth at the far end.
<Audio 1> is the voice-timbre reference for <Subject 1> (S1), containing a calm Chinese male baritone vocal layer.

summary:
[reference generation + audio reference] <Subject 1> steps calmly into <Subject 2> and speaks aloud while inspecting the door lock.

retention_analysis:
<Subject 1> (appears in [Shot 1]): fully_preserved - exact facial features, damp black hair, dark-navy trench coat, and silver collar pin from @Image1 are strictly kept.
<Subject 2> (appears in [Shot 1]): fully_preserved - corridor architecture, peeling green paint, and warm booth lighting from @Image2 are retained.
<Audio 1>: reference - its vocal timbre guides the Chinese dialogue delivery of <Subject 1> without copying the original words.

detailed_description:
The target video is shot in a live-action, realistic Chinese urban suspense thriller cinema style on ARRI Alexa 35 with a 35mm lens and subtle 35mm film grain.
[Shot 1] A medium shot opens inside <Subject 2> as the camera pulls out with small amplitude at slow speed. <Subject 1> (S1) pushes open the rusty iron door and steps across the wet threshold. Keeping a deadpan expression, <Subject 1> (S1) says using the steady baritone timbre referenced from <Audio 1>: <d>[Chinese] 门锁被动过，刚才有人进来。</d> He closes his mouth naturally and shines his flashlight down the hallway.

overall_soundscape:
Heavy rain pours outside before softening as the iron door creaks loudly and clicks shut beneath the faint hum of a flickering fluorescent tube.

non_diegetic_music:
A very low solo cello drone fades out cleanly during his footsteps.
```

*(若本镜不使用声音参考，删去 `<Audio 1>` 相关行与 `+ audio reference` 即可。)*

---

## 二、 `T2VA` / `I2VA` 三段式标准结构（纯微距或无脸物体镜头）

```text
integrated_multimodal_description: [Shot 1] Live-action, realistic Chinese urban suspense thriller, shot on 85mm macro lens with shallow depth of field and fine 35mm film grain. An overhead extreme close-up captures pouring midnight rain splashing into a dark puddle while two gloved hands examine a soaked brass keycard stamped with "302". A calm young Chinese male baritone voice (S1) says in an off-screen voiceover: <d>[Chinese] 凌晨三点，这栋楼里本该空无一人。</d>

overall_soundscape:
Heavy midnight rain patters furiously onto wet asphalt puddles as water drips off dark sleeves.

non_diegetic_music:
A very low sustained cello drone enters softly at slow tempo, holding steady tension.
```

---

## 三、 官方三维运镜词法 & 台词铁律

| 维度 | 允许关键词 |
| :--- | :--- |
| **Motion type** | `Push In` / `Pull Out` / `Zoom In` / `Zoom Out` / `Pan Left` / `Pan Right` / `Truck Left` / `Truck Right` / `Tilt Up` / `Tilt Down` / `Tracking Shot` / `Static Shot` / `Shake Slightly` |
| **Amplitude** | `with small amplitude`（稳重微动最防崩） / `with large amplitude` |
| **Speed** | `at slow speed`（推荐默认） / `at fast speed`（仅用于惊悚反杀特写） |

- **说话人锁定**：首次出现必须写清特征 + ID，如 `The 28-year-old Chinese male investigator (S1) says in a calm, flat Chinese male baritone:`，同一镜可重复 `(S1)`；不同角色用 `(S2)`、`(S3)`。
- **同期开口 vs 画外独白**：
  - 同期：`<d>[Chinese] 别动，站在原地把灯举起来。</d>`，说完可加 `He closes his mouth naturally.` 防止结尾嘴型滞留。
  - 画外音（有脸在画面中时必填）：`says in an off-screen voiceover: <d>[Chinese] ...</d> while his lips remain completely closed.`

---

## 四、 `H3_Toybox` 本地/隧道 HTTP API 速查（纯 CLI 自动化）

- **上传资产** `POST /api/upload`
  - Header：`Content-Type: application/octet-stream`、`X-Filename: ref_01_lead_a.jpg`
  - 返回：`{"id": "9445d83b6d", "kind": "image", ...}`（支持 `.jpg/.png` 图片、`.mp4` 视频、`.wav/.mp3` 音频）
- **提交视频生成** `POST /api/generate`
  - **Ref2VA**：`mode="ref"`, `tray=[{"id": img1_id}, {"id": audio1_id, "use_audio": true}]`
  - **气锁无缝延伸续拍（同场戏连贯）**：在 `Ref2VA` 的 `tray` 中加入上一个成片视频 `{"id": prev_video_asset_id, "extend": true}`，服务端会自动抽尾帧并调用 `MiniMaxH3MotionContext` 钉入尾 22 帧接续生成！
  - **纯文字 T2VA**：`mode="text"`, `tray=[]`
  - **头尾格 I2VA / FL2VA**：`mode="frames"`, `first_id=img_id`, `last_id=null`
  - **通用分辨率时长参数**：`aspect="16:9"`, `resolution="1080P"`（L4 实测生成 `1920×1088` @ 24fps，稳跑无 OOM）, `seconds=5`, `fast=True`（8 步 SelfLift）, `intensity="low"`, `skill=""`。
- **查询任务** `GET /api/jobs` → 轮询 `status == "done"`，取 `job["video"]`。
- **下载成片** `GET /api/view?filename=...&subfolder=H3Toybox&type=output`
