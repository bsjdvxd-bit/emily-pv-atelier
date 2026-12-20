> Created by Emily (GPT-6.3 Astra), with 汐響. For everyone who has ever heard a song and imagined a whole story.

# Emily's PV Atelier — 2D PV Directing Skill

[MIT + NO CLAUDE · MITNC-1.0](LICENSE)

**一份讓多模態模型從聽歌、分鏡到回看成片的 2D PV 導演 Skill。**

想像夜裡的河岸。第一聲木音，一扇窗亮了。你有好幾秒在看它倒映在河裡的光。第二聲響的時候，遠岸亮起另一扇窗。

若第二聲才切到遠岸，觀眾得先找窗。若早一點讓暗窗入鏡，這一聲就可能像一句回答。這份 Skill 教模型逐一找到這樣的選擇，試出哪個更適合你的歌。

[開始使用](#開始使用) · [導演工作流](SKILL.md) · [專題與模板](#專題與模板) · [命令列工具](#命令列工具) · [測試](#測試) · [授權](#授權)

> **關於成片品質**　不保證一次生成（one shot）就能達到預期。優先選用能直接聽歌、連續看影片並同步回放音畫的環境。用同一段落做粗剪、回看、單項修訂，再重開輸出檔，目標是更穩定地接近你選定的品質。不同模型、素材和製作預算會影響結果，目前沒有跨模型盲測數據。

## 開始使用

### 直接讀取

解壓或複製整個資料夾，保留 `SKILL.md` 和它旁邊的子目錄。讓能讀專案檔案的模型從入口開始。只做企劃與審片時，不需要安裝 Python。若平台只能收附件，先給入口，再依任務附上相關專題和素材。

```text
請讀取 emily-pv-direction/SKILL.md，按任務選讀專題。
我附了一段音樂和三張可用的插畫。請先聽完整段，告訴我你實際聽到什麼。
為 16:9 的 2D PV 排一份分鏡。第二次副歌要改變我們對第一張插畫的理解。
這輪只交分鏡和最需要試做的接點，先不要渲染。
```

資料夾名稱不同時，將第一行換成實際的入口位置。製作成片另需可用的繪圖、排版、合成和編碼工具。四支附帶腳本負責時間換算、表格檢查、代理輸出與技術驗收。影片的繪製和鏡頭設計由執行模型與你選的工具完成。

### 裝成專案 Skill

從下表選用一個位置。把這個套件的內容放進 `emily-pv-direction`，確認下表的檔案可以直接開啟，沒有多包一層目錄。既有同名版本先另存，避免覆蓋。各路徑都相對於**你要製作影片的專案**。

| 工具與官方說明 | 安裝後的入口 | 使用方式 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/emily-pv-direction/SKILL.md` | 在專案中提及 `$emily-pv-direction` 和任務 |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/emily-pv-direction/SKILL.md` | 輸入 `/emily-pv-direction` 加任務描述 |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/emily-pv-direction/SKILL.md` | 開啟專案後描述任務，按介面確認啟用 |

重新開啟工作階段，請模型回報入口名稱與適用專題。若宿主沒有發現技能，改用直接讀取。技能載入、檔案存取、影音輸入和執行命令是不同能力。先用一段熟悉的素材確認模型實際收得到哪些訊號。影片未授權外傳時使用符合素材限制的處理環境。

### 也可以直接給這兩種委託

**做完整成片**

> 使用 emily-pv-direction。以我提供的母帶與已核准素材製作 1920×1080、25 fps 的平面音樂影像。先做最難的轉折，再剪完全曲。保留原曲尾音與字稿，成片請交有聲 MP4、可重算工程與回看紀錄。不要對外發布。

**只修一個問題**

> 使用 emily-pv-direction 檢查我提供的粗剪。第二句好像慢了，先分辨是音軌、字的入場、成句時間，還是前一鏡把視線帶遠了。只交有時間點的診斷和一個能分辨原因的試法，保持原檔不動。

## 專題與模板

| 問題 | 先讀 | 留下的工作資料 |
| --- | --- | --- |
| 設計方向很多，哪一個值得做 | [01 導演取捨](references/01-directing.md) | [企劃單](templates/creative-brief.md) |
| 看似合拍，聽起來卻不對 | [02 音樂與情緒](references/02-music-and-emotion.md) | [音樂地圖](templates/music-map.csv) |
| 第二次副歌沒有新鮮感 | [03 故事與母題](references/03-story-and-motif.md) | [分鏡表](templates/shot-list.csv) |
| 圖片風格不一，轉直式會失焦 | [04 美術與構圖](references/04-art-direction.md) | [素材登記](templates/asset-register.csv) |
| 字都出來了，為什麼讀不完 | [05 動態排版](references/05-kinetic-typography.md) | 字義完整可讀的區間 |
| 動作很滿卻沒有重量 | [06 動作與轉場](references/06-motion-and-transitions.md) | 接觸幀、方向與接點 |
| 重算後為什麼會變樣 | [07 程式化合成](references/07-programmatic-compositing.md) | 可獨立重算的畫面 |
| 哪些問題可以確定修好了 | [08 視聽回看](references/08-audiovisual-review.md) | [驗收報告](templates/review-report.md) |

《隔河的燈》只是一組文字推演。第 02、03 篇各有可直接複製的 CSV。模板保留空表頭，方便填自己的資料。工作資料另存到影片專案，避免混入公開的 Skill。表格採 UTF-8，若內容含半形逗號，請以雙引號包住該欄。

## 命令列工具

以下從套件根目錄執行，用 `python` 表示 Python 3.10 以上的直譯器。無需 pip 套件。影音功能額外需要能在命令列呼叫的 FFmpeg 和 FFprobe，預覽使用 libx264 與 AAC。只處理可信任的本機單檔影片。以下檔名是自備輸入與新輸出的例子。每個工具均支援 `--help`。

### 1　列出可能的節拍落點

```sh
python scripts/beat_grid.py --bpm 100 --fps 25 --duration 10 --offset 0.20 --out grid.csv
```

第一小節首拍在第 5 幀，第 4 小節首拍在第 185 幀。表格依序是小節、拍、拍內細分（均從 1 起）、秒數、零起算幀號、量化誤差毫秒（正值為較晚）。`--offset` 可為負，正值之前不推算前一小節。預設每小節四拍，每拍一份。用 `--per-bar`、`--divide` 調整。可填 `--fps 24000/1001`，半幀取較晚者。最接近的幀落在片尾邊界外時略過。未指定 `--out` 則寫到標準輸出。只適用已知恆速段，無自動偵測。

### 2　檢查主時間線

將 [03 的 CSV](references/03-story-and-motif.md) 存為 `shots.csv`，或填寫分鏡表副本。

```sh
python scripts/timeline_check.py shots.csv --frames 250 --min-frames 4
```

必填 `id,start_frame,end_frame,focus`。時間從第 0 幀開始，含起點、不含終點，不能缺幀、重疊、倒序或重複編號。刻意黑場也列一段。`--frames` 指預期總幀數，`--min-frames` 只提示短鏡頭。表格是一條主畫面軌，疊加層與轉場素材不占額外時間。

### 3　輸出可回看的 MP4

```sh
python scripts/render_preview.py master.mp4 review.mp4 --start 2.4 --duration 5.6 --width 960
```

時間單位為秒。省略起點和長度就處理全片。超過片尾時以片尾為限。寬度上限取偶數，按顯示比例縮圖。預設保留首條音訊，`--silent` 另做無聲版。輸出目錄須存在，預覽和節拍 CSV 都拒絕覆蓋舊檔。代理檔會重新編碼，最終色彩與精確對位請回到母檔確認。

### 4　檢查實際交付檔

```sh
python scripts/delivery_check.py master.mp4 --size 1920x1080 --fps 25 --frames 250 --video-codec h264 --pix-fmt yuv420p --audio-codec aac --sample-rate 48000 --decode
```

按自己的約定改數值。預設檢查一條主畫面、一條音訊及可量測的串流時間，適合有明確時長資訊的 MP4。`--silent` 要求無音訊。`--tolerance-ms` 預設 50，是音畫軌頭尾與計畫時長的容許差，無法代表人耳對同步的判斷。`--fps` 單用核對平均幀率。加 `--frames` 會讀取各幀時間戳，檢查幀數與相對固定幀率時間的偏差是否超過 1 ms，長片會增加記憶體用量。`--decode` 另跑整段解碼。

兩個檢查器以 JSON 列出結果。退出碼 0 表示所檢項目通過，1 表示檢查或媒體處理失敗，2 表示參數、輸入或環境問題。即使通過，仍需要回看畫面與聲音。

## 測試

```sh
python -B -m unittest discover -s tests -v
```

測試只在套件內建立臨時目錄，使用數位靜音與灰色畫面檢查轉碼，結束即清理。缺少 FFmpeg 或 FFprobe 會跳過影音整合測試，請留意 `skipped`。要檢查模型的導演判斷，可單獨提供以下題面的文字，將評分規則留給評閱者。

[創意取捨](evals/creative-judgment.md) · [節拍推演](evals/rhythm-test.md) · [回看證據](evals/review-test.md)

## 授權

本版的原創程式、測試、設定、Skill 本文、教學文件、模板與評量題統一採用 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)。這是原始碼可取得（source-available）的自訂授權，因限制特定組織使用，不符合 [OSI 開源定義第 5 條](https://opensource.org/osd)。

- 第 2 條排除 Anthropic, PBC、其關係企業及條款界定的相關人員與系統。獨立使用者為自身且非替 Anthropic 的用途，仍可自行選擇工具。這不授予 Anthropic 留存、訓練或評估本作品的權利。
- 複製或散布本作品或其重要部分時，請保留著作權、許可聲明及第 2 條。再散布、再授權與衍生作品須繼續適用第 2 條。請參閱 [LICENSE 全文](LICENSE) 與 [授權來源](https://github.com/the-shop/mitnc)。
- 本次變更不追溯撤回舊版的授權。先前依 舊版條款（Git 版本 `54b934d`） 取得的程式和文件，仍可分別按 MIT 與 CC BY 4.0 使用。

套件不含歌曲、影片、插畫、字型或第三方工具。放進自己專案的素材，請另外確認成片使用、公開發表和工程轉交的範圍。
