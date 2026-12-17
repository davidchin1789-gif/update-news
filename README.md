# 24H 自動科技財經頭條與追蹤個股看板（GitHub Actions + GitHub Pages）

完全免費、免自架伺服器、手機與電腦打開網址即可即時瀏覽！

## 內建功能
- **8 大媒體同時抓取**：中央社、自由財經、科技新報、鉅亨網、經濟日報、工商時報、ETtoday、Google 新聞（外加 iThome 資安科技）。
- **多媒體自動合併成一列**：利用標題相似度自動辨識同一事件並合併於單一列，保留各家可點擊連結。
- **新進新聞自動標黃**：以 `data/seen.json` 記錄上一輪已看過的新聞，剛出現的報導自動加上真實黃底 (`#fef9c3`)。
- **自選股命中標紅加粗**：預設載入你的 **96 檔台股 + 6 檔美股資安股 (`PANW`, `FTNT`, `OKTA`, `NTSK`, `SAIL`, `PLTR`)**，支援在網頁內新增／移除，命中標題、摘要與標籤自動標紅加粗。
- **手動更新按鈕**：直接抓取 GitHub Pages 最新產出的 `news.json`，不必等重新整頁載入。

## 5 分鐘部署步驟
1. 登入 GitHub，點右上角 **New repository**，建立一個 **Public** 倉庫（例如 `my-news-dashboard`）。
2. 將本壓縮包內的所有檔案（**包含 `.github/workflows/update-news.yml`**）上傳到倉庫根目錄並 Commit。
3. 前往倉庫的 **Settings → Actions → General → Workflow permissions**，勾選 **Read and write permissions** 後按 Save。
4. 前往 **Settings → Pages**，在 **Source** 選擇 **Deploy from a branch** → 分支選 **`main`**、資料夾選 **`/ (root)`** → 按 Save。
5. 前往 **Actions** 分頁，點選左側 **Auto Fetch News & Deploy GitHub Pages** → 右側 **Run workflow** 觸發第一次抓取。
6. 約 1 分鐘後，前往 `https://<你的GitHub帳號>.github.io/my-news-dashboard/` 就能在手機、平板、電腦隨時開啟！之後 GitHub Actions 會每 30 分鐘自動抓取更新一次。
