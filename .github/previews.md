# Discord 網址預覽

公開首頁的 #list 中，每個作品使用既有的 a.gift 結構。收禮者編號來自 pieces/<編號>/ 路徑，頭像取自 images/players/<編號>.png。作品子頁共用作品卡，其他頁面使用活動卡。新增作品時請沿用首頁的連結格式。不要將作者、配對或私密索引放入網站。

- GitHub Pages 若使用 GitHub Actions 作為來源，推送 main 後會自動產生並發布。切換來源後，在 Actions 手動執行 Gallery previews 一次。分支發布模式下，Actions 只執行建置檢查。
- 分支發布模式下使用 Python 3.11、Pillow 和微軟正黑體或 Noto Sans CJK。從倉庫根目錄執行 python .github/social.py，將網頁及 social/ 一起提交即可。
- 本機自動化可在確認沒有既有 hook 後將 .github/pre-commit 複製為 .git/hooks/pre-commit，Unix 需加執行權限。請先 git add 所有要發布的頁面和頭像，再用不帶路徑的 git commit 提交。若有未暫存的網頁、頭像或卡片變更，會停止提交。
- 若另建活動，請調整 social.py 的 BASE、SITE、HOME 和卡片文字。
