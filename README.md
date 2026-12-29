# MISP 繁體中文實戰手冊

由 [SecTools.tw](https://sectools.tw/?utm_source=misp-tutorial&utm_medium=referral&utm_campaign=misp-handbook&utm_content=readme) 維護的繁體中文原創教學網站。姊妹作：[OpenCTI 繁體中文實戰手冊](https://octi-zh.sectools.tw/)。

**正式網站：[繁體中文](https://misp-zh.sectools.tw/) · [English](https://misp-zh.sectools.tw/en/)**

以完整可閱讀的章節，串起情資分享觀念、Docker 部署、資料模型、事件建模、Feed 與 Modules、分析、REST API／PyMISP、分享權限、維運及驗證。各章以虛構分析師小安的案例串起，英文版保留章節、實驗步驟與查驗重點。首頁按任務提供入口，章節使用高對比閱讀版面與章內目錄。全站搜尋可直接開啟段落，實測終端輸出保留為可搜尋文字。

## 內容與版本

繁中與英文版各有 19 篇教學、官方文件導讀與實測紀錄，包含可下載的 Compose、MISP JSON／STIX 2.1 範例與 Python 驗證程式。手冊版本以根目錄 `VERSION` 為準；每頁顯示手冊版本、MISP 版本及日期，更新紀錄位於[版本與實測頁](https://misp-zh.sectools.tw/chapters/13-verification.html#release-history)。

2026-11-27 本機實測 MISP：`2.5.53`（misp-modules `3.1.6`、PyMISP `3.0.0`）。已驗證：

- 五個 Docker 服務啟動與健康狀態。
- 登入頁、帶 CSRF Token 的管理員密碼登入、Cookie session 與 Auth key。
- Event／Attribute／Object 寫入查回、TLP 與 ATT&CK、自動關聯、冪等重跑、發布與 to_ids 搜尋。
- STIX 2.1 匯出；MISP JSON 與 STIX 2.1 匯入（每次新 UUID）。
- 背景 Workers、misp-modules 離線擴充、Warninglist 啟用與命中。
- PyMISP 查詢、穩定排序分頁與 Sighting。
- 單機上第二個組織對 distribution 0／1／4 的可見範圍與不可修改。
- 移除重建容器後，以只讀方式確認資料持久化。
- MariaDB 傾印、還原到新資料庫並比對筆數。

MISP 登入、事件詳細頁與 OpenCTI 匯入報告的實際截圖存於 `assets/screenshots/`，附版本、日期、去識別說明與 SHA-256。原始紀錄在 `verification/`，執行方式見 [lab/README.md](lab/README.md)。本實驗採 `localhost:18081`；不要把它和教學網站網址混淆。上述 11 月紀錄的範圍為單機 2.5.53。

2026-12-02 另用隔離環境驗證[一鍵部署](https://misp-zh.sectools.tw/chapters/15-quickstart.html)、[MISP → OpenCTI Connector](https://misp-zh.sectools.tw/chapters/16-opencti-bridge.html)，以及[用備份副本從 2.5.53 演練 3.0 資料庫遷移與還原 2.5](https://misp-zh.sectools.tw/chapters/17-misp-3-migration.html)。3.0 演練涵蓋離線 CLI、資料比對及 2.5 登入與 API 還原。 2026-12-03 另在 3.0 副本驗收 PHP-FPM 網頁登入、API 讀寫、六個 Worker 的健康狀態、虛構草稿的背景發布與關聯重建。 2026-12-11 再驗證 3.0 的附件與 GPG 復原、由 2.5.53 單向拉取、分發與去重，以及離線模組。 2026-12-14 補上受保護事件的匯入、未授權簽署更新的拒收、恢復授權後重拉，以及正式切換的驗收條件。

## 雙站 HTTPS 同步與換證演練

2026-12-29 新增[繁中教學](https://misp-zh.sectools.tw/chapters/18-https-sync.html)與[英文版](https://misp-zh.sectools.tw/en/chapters/18-https-sync.html)。瀏覽器內可以切換 CA 信任與主機名稱條件。要重現實測，可用 Python 3.9 以上與支援 `!reset` 的 Docker Compose，在儲存庫根目錄執行下列指令。

```sh
python3 lab/tls-sync/rehearse.py
```

兩台 MISP 2.5.53 使用獨立的虛構資料與帳密，透過內部網路測試四次 Pull。比對受信任的簽發者、主機名稱、憑證序號、事件版本、接收端 ID 和分發層級。結束時撤銷短效金鑰並移除這輪的兩個暫存專案、網路與資料卷。[下載實測紀錄](verification/https-sync.txt)。

## 學習進度與操作練習

章末可標記或撤銷已讀。首頁學習路線顯示已讀章數，並提供下一篇尚未標記的章節。紀錄存於目前瀏覽器的 `localStorage`，使用 `sectools.misp.read.v1.` 開頭的鍵值，各章獨立儲存。無須帳號，清除網站資料會移除紀錄。

首頁的事件範例與分享章的 Distribution 練習使用虛構案例。Distribution 練習對照本機 2.5.53 的單機權限輸出。官方索引另標示 3.0 文件與 2.5.53 實驗的版本差異。

## 編輯與建置

網站是純靜態 HTML/CSS/JavaScript，建置只需 Python 標準庫，無 npm 套件或外部字型依賴。

```sh
python3 scripts/build.py
python3 scripts/check.py
node --check assets/app.js
python3 -m http.server 4173 --bind 127.0.0.1
```

開啟 `http://127.0.0.1:4173/`，修改後重新整理。

- `content/chapters.json`：章節順序、標題、SEO 說明。
- `content/*.html` 與 `content/en/*.html`：繁中與英文來源。`{{evidence:xxx.txt}}` 會在建置時嵌入 `verification/` 的實測輸出。新增或調整章節時，兩個語言的 slug 和段落錨點應一致。不要直接改 `chapters/` 和 `en/` 的生成頁。
- `assets/style.css`：首頁、章節、互動示意與響應式樣式。資產網址由 build.py 自動加上內容雜湊。
- `assets/app.js`：段落搜尋、手機目錄、已讀進度、互動示意與程式碼複製。
- `scripts/build.py`：產生兩種語言的首頁、章節、政策頁、搜尋索引、canonical、hreflang、JSON-LD、sitemap 和 robots。
- `scripts/check.py`：檢查連結、錨點、ID、metadata、版本、頁尾與機密值外洩。
- `verification/`：公開的去識別化測試紀錄，不能放憑證。

每次發布需更新 `VERSION` 與更新紀錄，執行建置、檢查，完成適當的桌面與手機驗證，再提交推送。GitHub Pages 使用 `main / (root)`；保留根目錄 `CNAME`，自訂網域為 `misp-zh.sectools.tw`。

## 導流與 SEO

首頁介紹 SecTools.tw，提供資安文章、資安工具箱和 OpenCTI 姊妹手冊入口。SecTools.tw 的導流入口以 `utm_content` 區分。共用參數為：

```text
utm_source=misp-tutorial
utm_medium=referral
utm_campaign=misp-handbook
```

UTM 只提供歸因標記；本站沒有新增追蹤程式或 Cookie。SEO 包含繁中語系、各頁獨立 title/description、canonical、Open Graph、TechArticle／Breadcrumb JSON-LD、sitemap 與原生可索引文章內容。

## 編寫與維護原則

以自然流暢的臺灣繁體中文回答讀者的具體問題，重要英文術語保留對照。每個實作說明操作、預期結果與排錯，區分教學示意、本機實測和正式環境指引；不要把一個元件通過驗證寫成整套系統完成災難復原。教學資料一律虛構，並使用文件保留位址（RFC 5737、RFC 6761）。

每頁提供維護宣言與官方入口：[MISP 官方網站](https://www.misp-project.org/)、[官方文件](https://www.misp-project.org/documentation/)、[官方 GitHub](https://github.com/MISP/MISP)。

本網站是獨立教學資源，非 MISP Project 或 CIRCL 官方網站。相關商標屬各自權利人。

## 隱私權、網站聲明與授權

手冊頁尾連結到[隱私權政策](https://misp-zh.sectools.tw/privacy.html)與[網站聲明及授權](https://misp-zh.sectools.tw/disclaimer.html)。原創教材採 CC BY-SA 4.0，原創程式及技術範例採 MIT。第三方素材、MISP 與 OpenCTI 介面截圖及品牌標誌不在授權範圍內，詳見 [LICENSE](LICENSE) 與 [MIT 授權全文](LICENSE-MIT)。
