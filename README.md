# 照護展覽誌

國內外輔具、長照、遠距醫療與智慧醫療展覽公告網站。前端以靜態 HTML 呈現，提供領域、地區與關鍵字篩選；GitHub Actions 每日兩次從 Google News RSS 彙整近期公開消息並更新 `expos.json`。

## 自動更新

- 排程：每天 UTC 00:00 與 12:00（台灣時間 08:00 與 20:00）。
- 手動執行：到 GitHub 專案的 **Actions → Auto Update Expo Announcements → Run workflow**。
- 工作流程會提交新產生的 `expos.json`。GitHub Pages 可直接以根目錄的 `index.html` 發佈網站。

RSS 新聞標題不一定包含展會日期或完整地點，因此本站顯示的是公告刊登日期，分類結果請以主辦單位公告為準。資料收錄最近 180 天，避免持續累積過期新聞。
