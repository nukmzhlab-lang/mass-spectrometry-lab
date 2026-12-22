# 質譜技術創新與應用實驗室網站

Mass Spectrometry Technology Innovation and Applications Laboratory｜國立高雄大學應用化學系

- 網址：https://nukmzhlab-lang.github.io/mass-spectrometry-lab/ （英文版在 `/en/`）
- 技術：[Hugo](https://gohugo.io/) 靜態網站，GitHub Actions 自動建置與發布
- 後台：[Pages CMS](https://app.pagescms.org)，用 GitHub 帳號登入，填表單即可更新成員、照片、消息、儀器與教學資源
- 論文：每週一自動從 ORCID 抓取並更新

**維護者請看 [docs/MAINTAINER.md](docs/MAINTAINER.md)。**

## 資料夾結構

```
hugo.toml                  網站設定（網址、Email、ORCID 等只寫在這裡）
content/zh/ content/en/    中英文頁面文字，兩邊同檔名的頁面互相對應
data/                      中英共用的結構化資料
  members.yaml             成員
  gallery.yaml             團體照、活動照
  instruments.yaml         儀器與技術
  resources.yaml           教學與科普
  publications.json        期刊論文（自動產生，請勿手改）
  publications_manual.json ORCID 上沒有的論文從這裡補上（系網清單）
  publications_extra.yaml  代表論文、專書、專利、獲獎
static/images/             所有圖片
layouts/                   版面模板（一般維護不需要動）
i18n/                      選單、按鈕等介面文字
scripts/fetch_publications.py  ORCID 論文更新程式
.pages.yml                 Pages CMS 後台設定
```
