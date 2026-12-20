# blender-rig-test

用 Blender 臉部 rig 當「動作參考片」，搭配一張角色圖，讓影片生成模型做出寫實角色跟著假人表演的影片。

做法參考 [0xGoldTooth 的 blender-rig 說明頁](https://0xgoldtooth.github.io/blender-rig/)，這裡改成全程在本機跑。

![逐步拉控制點的動態對照](docs/demo_steps.gif)

![逐步拉控制點的對照](docs/steps_sheet.jpg)

## 成果

影片在 `out/`，左邊（或上面）是 Blender 假人，右邊（或下面）是生成結果。

| 檔案 | 內容 |
| --- | --- |
| `demo_steps_stacked.mp4`、`demo_steps_side_by_side.mp4` | 一次只拉一個控制點，表情逐步疊加（10 秒） |
| `demo_extreme_stacked.mp4`、`demo_extreme_side_by_side.mp4` | 極端表情：冷笑、皺鼻齜牙、尖叫、吐舌（10 秒） |
| `demo_big_stacked.mp4`、`demo_big_side_by_side.mp4` | 誇張表情：驚訝、露齒笑、單眼眨眼、吐舌、嘟嘴（5 秒） |
| `demo_perf_side_by_side.mp4` | 細微表情：眨眼、微笑、瞥視（5 秒） |

![極端表情的動態對照](docs/demo_extreme.gif)

![極端表情的對照](docs/extreme_sheet.jpg)

## 流程

這是兩段式，不是即時：先錄假人動作，再離線生成角色影片，最後並排。

1. **角色圖**：用 Codex CLI 的生圖功能產生（`prompt_char.txt`、`prompt_char_b.txt`），裁成 9:16。
2. **動作參考片**：在 Blender 用 DA Rig 的臉部控制骨打關鍵影格，用 Workbench 算出 124 影格、24 fps 的乾淨灰模影片。
3. **生成**：ComfyUI 的 MiniMax H3 reference-to-video（節點 `MiniMaxH3ReferenceToVideo`），角色圖當 `<Picture 1>`，參考片當 `<Video 1>`，搭配 4 步加速 LoRA，480 × 864。
4. **對照片**：`scripts/side_by_side.py` 把參考片和生成結果左右或上下拼起來。

## 檔案

- `scripts/perf_extreme.py`：極端表情的表演定義，在開著的 Blender 裡 `SEG = "A"; exec(open(path).read())` 套用。
- `scripts/perf_steps.py`：逐步拉控制點的表演定義，用法同上。
- `scripts/render_steps.py`：同一段動作算兩種畫面：乾淨灰模（給模型）和帶線框與控制柄的視窗擷取（給對照片）。
- `scripts/r2v_gen.py`：把角色圖、參考片和提示詞送進本機 ComfyUI 的 API。
- `scripts/side_by_side.py`、`concat.py`、`png2mp4.py`、`sheet.py`：合成、串接、影格轉影片、抽格縮圖。
- `scripts/blink_test.py`、`inspect_asset.py`：無頭模式的眨眼測試與 rig 檢查。
- `scripts/to_gif.py`：影片轉循環 GIF（上面兩張就是用它做的）。
- `scripts/export_arkit.py`、`humanoit_perf.py`：把同一段表演搬到另一個假人，見下一節。
- `prompt_*_h3.txt`：各段表演的提示詞。

## 換一個假人：Humanoit

同一段表演也能套到 [Humanoit](https://github.com/azakhary/humanoit) 匯出的角色上。兩邊都用 ARKit 表情名稱，所以不必重做動作。

1. 在 Humanoit 選有 51 expressions 的類型建立 rig，匯出 animation rig（GLB）。
2. 從 DA Rig 場景逐格匯出表情權重和頭部旋轉：

   ```
   blender -b perf_steps.blend --enable-autoexec --python scripts/export_arkit.py -- A out/humanoit/sA_arkit.json
   ```

3. 套到 GLB 並算出灰模參考片（先用 `still` 看靜態圖，再用 `anim` 算影片）：

   ```
   blender -b --factory-startup --python scripts/humanoit_perf.py -- rig.glb out/humanoit/sA_arkit.json out/humanoit/hA anim
   ```

目前只測過 A 段、一個 seed，抽格比較的結果：

- 51 個表情名稱全部對得上，只缺 `mouthClose`（A 段沒用到）。
- 露齒更貼近參考片，皺鼻時眉毛也比較不會提早皺起來。
- 灰模張嘴的幅度比 DA Rig 小。
- 吐舌還沒測。

Humanoit 的角色和 rig 受 Epic 的 MetaHuman 條款規範，所以 GLB 和含角色的 `.blend` 沒有放進這個儲存庫。

## 需要自備

- **Blender 5.3** 和 **DA Rig**（作者 Deniz Akkabak，<https://www.denizakkabak.com>，GPL-3.0-or-later）。rig 本身和內嵌 rig 的 `.blend` 場景檔沒有放進這個儲存庫，請向原作者取得。
- **ComfyUI** 和 MiniMax H3 reference-to-video 的模型檔。`r2v_gen.py` 開頭的 `ROOT` 與模型檔名要改成自己的。
- **PyAV** 和 **Pillow**（合成對照片用）。

## 踩過的坑

- DA Rig 的 `Body.show_in_front` 預設開啟，算圖時眼球和牙齒會被身體蓋住，要關掉。
- 吐舌的控制骨有位置上限，舌頭只伸到嘴唇邊；要把 `tongueOut` 的 driver 上限放大才伸得出來。
- 給模型的參考片要用乾淨灰模，不要帶控制柄。
- 模型對表情跟得很準，但大幅轉頭會被縮小，只動眼球的瞥視會變成連頭一起轉。
- 生成期間不要同時用 Blender 算圖，會搶顯示卡。

## 素材來源

- 假人畫面是 DA Rig 的算圖。
- 角色是 AI 生成的虛構人物，不是真人。
