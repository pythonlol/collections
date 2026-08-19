# 抖音收藏画廊

基于 Obsidian Vault 生成的抖音视频收藏 HTML 画廊，部署在 GitHub Pages 上。

## 功能

- 分类浏览（美食探店、旅游攻略、健身减脂等）
- 实时搜索标题/作者
- 卡片式展示，点击跳转抖音 App
- 手机端响应式设计

## 文件结构

```
├── index.html           # 生成的画廊页面（GitHub Pages 入口）
├── images/              # 视频缩略图
├── generate_gallery.py  # 生成脚本
├── sync.bat             # 一键同步脚本
└── .gitignore
```

## 本地预览

双击 `index.html` 即可在浏览器中查看。

## 更新同步

当 Obsidian Vault 中新增了抖音收藏后，双击 `sync.bat` 即可一键同步到 GitHub Pages。
