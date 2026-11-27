# MISP 繁體中文實戰手冊

由 [SecTools.tw](https://sectools.tw/?utm_source=misp-tutorial&utm_medium=referral&utm_campaign=misp-handbook&utm_content=readme) 維護的繁體中文原創教學網站。姊妹作：[OpenCTI 繁體中文實戰手冊](https://octi-zh.sectools.tw/)。

**正式網站：[misp-zh.sectools.tw](https://misp-zh.sectools.tw/)**

以完整可閱讀的章節，串起情資分享觀念、Docker 部署、資料模型、事件建模、Feed 與 Modules、分析、REST API／PyMISP、分享權限、維運及驗證。各章以虛構分析師小安的故事串起，讀起來像一段完整的學習旅程。網站採冰川青玻璃視覺（參考 Apple Liquid Glass 原則，淺色版面，支援增強對比與減少透明度），閱讀區使用較厚的霧面玻璃以保持清楚對比，實驗紀錄使用可搜尋的 terminal 文字。

## 內容與版本

目前 14 篇教學與實測紀錄，包含可下載的 Compose、MISP JSON／STIX 2.1 範例與 Python 驗證程式。手冊版本以根目錄 `VERSION` 為準；每頁顯示手冊版本、MISP 版本及日期，更新紀錄位於[版本與實測頁](https://misp-zh.sectools.tw/chapters/13-verification.html#release-history)。

本機實測 MISP：`2.5.53`（misp-modules `3.1.6`、PyMISP `3.0.0`）。已驗證：

- 五個 Docker 服務啟動與健康狀態。
- 登入頁、帶 CSRF Token 的管理員密碼登入、Cookie session 與 Auth key。
- Event／Attribute／Object 寫入查回、TLP 與 ATT&CK、自動關聯、冪等重跑、發布與 to_ids 搜尋。
- STIX 2.1 匯出；MISP JSON 與 STIX 2.1 匯入（每次新 UUID）。
- 背景 Workers、misp-modules 離線擴充、Warninglist 啟用與命中。
- PyMISP 查詢、穩定排序分頁與 Sighting。
- 單機上第二個組織對 distribution 0／1／4 的可見範圍與不可修改。
- 移除重建容器後，以只讀方式確認資料持久化。
- MariaDB 傾印、還原到新資料庫並比對筆數。

原始紀錄在 `verification/`，執行方式見 [lab/README.md](lab/README.md)。本實驗採 `localhost:18081`；不要把它和教學網站網址混淆。跨伺服器同步、外部 Feed 抓取、HTTPS／SSO、跨版本升級與整套災難復原並未宣稱實測。

## 編輯與建置

網站是純靜態 HTML/CSS/JavaScript，建置只需 Python 標準庫，無 npm 套件或外部字型依賴。

```sh
python3 scripts/build.py
python3 scripts/check.py
python3 -m http.server 4173 --bind 127.0.0.1
```

開啟 `http://127.0.0.1:4173/`，修改後重新整理。

- `content/chapters.json`：章節順序、標題、SEO 說明。
- `content/*.html`：文章來源，`{{evidence:xxx.txt}}` 會在建置時嵌入 `verification/` 的實測輸出。不要直接改 `chapters/` 的生成頁。
- `assets/glass.css`：冰川青玻璃主題（淺色＋增強對比），疊加於基礎樣式；資產網址由 build.py 自動加上內容雜湊，避免快取舊樣式。
- `assets/app.js`：全站搜尋、手機目錄、進度、互動示意圖與複製。
- `scripts/build.py`：產生首頁、章節、搜尋索引、canonical、JSON-LD、sitemap 與 robots。
- `scripts/check.py`：檢查連結、錨點、ID、metadata、版本、頁尾與機密值外洩。
- `verification/`：公開的去識別化測試紀錄，不能放憑證。

每次發布需更新 `VERSION` 與更新紀錄，執行建置、檢查，完成適當的桌面與手機驗證，再提交推送。GitHub Pages 使用 `main / (root)`；保留根目錄 `CNAME`，自訂網域為 `misp-zh.sectools.tw`。

## 導流與 SEO

頂部導覽、側欄、文章延伸閱讀、結尾主按鈕與維護宣言均導向 SecTools.tw，各入口以 `utm_content` 區分。共用參數為：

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
