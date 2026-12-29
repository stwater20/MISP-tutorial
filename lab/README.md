# SecTools MISP 教學實驗

固定 MISP `2.5.53`（core／nginx）與 misp-modules `3.1.6`，搭配五個 Docker Compose 服務。這是單機虛構資料實驗，不是正式環境部署模板。主機入口 `http://localhost:18081`；容器之間使用 `http://misp-nginx:8080`。

## 啟動

若 Docker Engine 已啟動，可在儲存庫根目錄跑 `python3 lab/start.py`。程式建立或沿用憑證，等待服務健康後檢查登入頁。以下是手動操作。

在儲存庫根目錄：

```sh
python3 lab/init-env.py
cd lab
docker compose config --quiet
docker compose pull
docker compose up -d --wait --wait-timeout 900
```

若 `.env` 已存在，初始化程式會保留原檔並停止；不要為了重跑測試更換既有的 `ENCRYPTION_KEY`。只在本機編輯器查看管理員帳號密碼，不公開 `.env`。本配置設定 `DISABLE_PRINTING_PLAINTEXT_CREDENTIALS=true`，容器日誌不會印出憑證。

## 獨立的雙站 HTTPS 實驗

在儲存庫根目錄執行 `python3 lab/tls-sync/rehearse.py`。需要 Python 3.9 以上及支援 [`!reset`](https://docs.docker.com/reference/compose-file/merge/) 的 Docker Compose。兩套 2.5.53 共十個服務，會用到獨立的帳密及資料卷。無須啟動單機 Lab。所有服務均在內部網路，不發布主機連接埠。

程式依序測試未信任 CA、加入 CA、主機名稱不符與換發正確憑證。每次 Pull 後比對接收端事件，最後撤銷實驗金鑰並清除暫存專案。若中途 Docker 中斷，依啟動輸出的隨機名稱核對殘留資源。詳見[雙站同步教學](https://misp-zh.sectools.tw/chapters/18-https-sync.html)與[實測紀錄](../verification/https-sync.txt)。

## 功能驗證

以下都在 `lab` 目錄執行。主機腳本只用 Python 標準函式庫；PyMISP 檢查使用 misp-core 映像內建的 PyMISP，不需要在主機安裝套件。

```sh
python3 http-check.py
python3 verify.py
python3 import-check.py
python3 modules-check.py
docker compose exec -T misp-core python3 < pymisp-check.py
python3 sharing-check.py
```

- `http-check.py`：登入頁、帶 CSRF Token 的密碼登入、Cookie session 與 Auth key；不輸出憑證。
- `verify.py`：載入分類法／Galaxy／Object Template，建立虛構釣魚案例（4 個 Attribute、domain-ip Object、tlp:clear、ATT&CK T1566），檢查關聯、冪等重跑、發布、to_ids 搜尋與 STIX 2.1 匯出。固定 UUID，可安全重跑。
- `import-check.py`：每次以新 UUID 匯入 MISP JSON 與 STIX 2.1 範例並查回。會新增少量教學資料，不自動刪除。
- `modules-check.py`：Workers 存活、misp-modules 串接、離線 YARA 語法模組，以及 Warninglist 啟用與命中。會啟用兩項模組設定與兩份 Warninglist。
- `pymisp-check.py`：PyMISP 查詢、穩定排序分頁與一筆 Sighting（重跑會累加）。
- `sharing-check.py`：建立虛構夥伴組織、User 角色帳號與 Sharing Group，以臨時 Auth key 驗證 distribution 0／1／4 的可見範圍與不可修改；結束時刪除該臨時金鑰。

## 容器重建後的持久化

會短暫中斷本實驗，但保留具名 Volume：

```sh
docker compose down
docker compose up -d --wait --wait-timeout 900
python3 persistence-check.py
```

持久化檢查是只讀，缺資料就失敗，不會重建資料來讓測試通過。不要加入刪除 Volume 的選項。

## MariaDB 傾印與還原演練

```sh
python3 backup-drill.py
```

在 db 容器內傾印 `misp` 資料庫到 `backups` Volume，還原到全新的 `misp_restore_drill`，比對資料表筆數與教學事件。密碼留在容器環境變數中，不出現在指令或輸出。不碰正在使用的 `misp` 資料庫，保留傾印檔與還原的資料庫。

這只驗證資料庫元件。正式備份還須涵蓋 `misp_config`、`misp_files`、`misp_gnupg` 與 `.env`，並完成整套服務的還原演練；本測試沒有聲稱驗證這些範圍。

## 收尾

```sh
docker compose stop
# 若使用本手冊的 Colima 專用環境：
colima stop --profile misp-tutorial
```

資料、映像與設定保留。下次先啟動 Colima，再 `docker compose up -d --wait --wait-timeout 900`。

完整文章：[MISP 繁體中文實戰手冊](https://misp-zh.sectools.tw/)。由 [SecTools.tw](https://sectools.tw/) 維護。
