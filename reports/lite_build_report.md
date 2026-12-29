# Wiki Lite 构建与验证报告（2026-12-29 更新）

## 结论

- 独立 GitHub 项目 `R1haraYu/fantasy-cat-wiki-lite`，基于原站 1.12.1；原 `03_Wiki/site` / `03_Wiki/app` 未改动。
- 交付物：**站点目录 `docs/` 279.87 MB / Release 离线包 262.52 MB**，均 ≤ 300 MB。
- 抽卡功能、全部 GitHub 下载外链、非必要资源已删除；首页 QQ 群二维码已删除，替换为 **12 张随机图**（生日时与生日轮播，无生日时静态随机 1 张）。
- 发布前全量 QA 发现并修复 2 类显示问题（角色详情 901–1399px 重叠、首页随机图 cover 裁切）；修复后重建并复测通过。
- 本次未构建 APK。

## 产物

| 项 | 值 |
|---|---|
| 站点目录 | `docs/` — 2277 文件（含 `.nojekyll`），279,870,812 B（279.87 MB） |
| 分发包 | Release 资产 `wiki-site-1.12.1-lite.zip` — 2277 文件，262,519,423 B（262.52 MB）；仓库 `release/` 仅保留 manifest（zip 被 .gitignore 排除） |
| zip SHA-256 | `0a440b40b8b41f2b23a817b1360077f7b16a64a0ffe9319ad05c47f1ad59b84e` |
| 构建清单 | `release/lite_manifest.json` |
| 版本 | 1.12.1（Lite 派生版，显示仍为 1.12.1） |
| 上限 | 300,000,000 B；dist/zip 均在限内（余量 20.1 MB / 37.5 MB） |

> 仓库包含 `docs/`、源码 `lite_overrides/`、`tools/`、`reports/`（约 343 MB）；Release zip 262.52 MB 单独上传。**Lite 本体** 指 `docs/`（279.87 MB）或 zip（262.52 MB），二者都 <300 MB。

## 页面/功能改动

### 抽卡（全部删除）
- `gacha/` 目录；桌面导航「抽卡」注入；移动底栏「抽卡」；首页「许愿模拟器」横幅；搜索索引抽卡条目；抽卡专属图标；相关死 CSS。
- `许愿结晶` 等仍作为普通道具保留。

### 外链 / 下载（全部删除）
- 14 个根 HTML 的「下载 App」；`site2.js` 的 `APP_DOWNLOAD`、下载/更新注入、移动端下载入口；`.app-download` 死 CSS；`vendor/spine-player.min.js` 内示例/官网 URL 与 `window.open`。
- 结果：静态 `http(s)://` 仅 `http://www.w3.org/2000/svg`（命名空间，非网络）；运行时 0 外部请求。

### 非必要资源
- `img/**/*.png`（988 个，66.2 MB 母图）、`img` JPG；Spine/voice 母本不进入 Lite；2 个未引用 `*_fx`；未引用 `rank-core.js` / `rank-sim.js` / `data/rank_sim.js`；gacha 图标；`.gitignore`/`.nojekyll`。
- 转换后 0 PNG/WAV 残留；`assets/spine` 152 张、`assets/voice` 513 条、`img` 1228 WebP、`media` 23 mp4。

### 首页 hero（QQ 群二维码 → 12 张随机图）
- 删除 `img/brand/qq_group*.webp`、community 文案（BUG反馈/官方QQ群 444215288）与 community slide；`birthday_hero.js` 重写为 Lite 版；相关死 CSS 清理。
- **随机池**：12 张去重后图片（13 个附件，`23.png`/`23.jpg` 同一张只留 `23.png`）；映射见 `lite_overrides/hero_gallery.json`。
- **无生日**：每次打开/刷新首页随机抽 1 张，静态展示；无圆点、无 caption、无自动切换、不可点击；连续打开可重复。
- **有生日**：保留原生日功能 —— 生日立绘/文案/点击进角色/多人生日轮播与圆点/悬停暂停/`?date=` 调试；并把**本次加载抽中的那 1 张随机图**加入轮播（生日 → 随机图 → 生日…），整次访问随机图固定不变。
- 图片为无损 WebP（26,558,046 B；保留附件原始分辨率与 RGBA）；显示用 contain + 同图模糊铺底，完整展示画面/logo，避免旧 cover 裁切。
- 相关文件：`lite_overrides/birthday_hero.js`、`hero.css`、`hero/`、`hero_src/`、`hero_gallery.json`。

### 画质 / 音质
| 项 | 方案 | 结果 |
|---|---|---|
| Spine 贴图 | 无损 WebP（152 张 / 144 模型） | 147.5 MB（原 PNG 242.9 MB），像素无损 |
| 语音 | AAC-LC 24 kHz 单声道，192k 请求（有效约 97 kbps 上限） | 52.4 MB（原 WAV 199.3 MB）；513 条全可解码/播放 |
| 首页随机图 | 无损 WebP，12 张 | 26.56 MB |
| 视频/图片/数据 | 保持原样 | 24.4 MB / 约 25.9 MB / 2.7 MB |

未用 FLAC：约 +50 MB 会把 dist 推过 300 MB，且兼容性不如 AAC。

### 角色详情平板修复（2026-12-29 新增）
- 修复 901–1399px 头部内容重叠、901–1100px 属性数值重叠、≤1200px 侧栏按钮裁切；
- 规则在 `lite_overrides/detail_tablet.css`，构建时追加到 `responsive.css`；≥1400px 桌面与 ≤900px 移动端不受影响；
- 详见 `reports/qa_20261229/README.md`（含 before/after 截图）。

## QA 结果摘要

完整记录：`reports/qa_20261229/README.md` + 日志/截图。

- 静态：1381 张图片 0 损坏；144 atlas / 152 页引用 0 缺失；368 处本地链接 0 缺失；外链/QQ/抽卡/下载 0；搜索 995；513 m4a、23 mp4 全量解码 0 错误。
- 页面：14 主页面 + 角色详情，在 1920/1440/1024/768/390/360/320/844×390/2560 下无横向溢出/断图/JS 异常/外链；共 160+ 次页面加载。
- 角色：30/30 默认 Spine 正常；10019/10023 皮肤 3 立绘+背景+Q版正常；无 `mobile-summary`。
- 首页：无生日随机（10 次均来自 12 张、静态）、生日轮播（dots=2、5.2s 切换、回切、点击）、悬停暂停/恢复、模拟双生日（dots=3、生日→生日→随机）、移动端、2560 宽均通过。
- 语音/视频：m4a 播放、23 张终结技卡片、首段视频播放正常。
- 网络：使用高 backlog 测试服务后，所有回归 0 外链、0 HTTP 失败、0 JS 异常。

## 已知取舍（未改动）

- 768–900px 沿用原手机版角色详情布局（立绘竖长屏比例，内容下滚）；无重叠/溢出。
- 844×390 横屏首页沿用原上下堆叠布局（可滚动）；无溢出。
- 隐藏角色 6 名无可见入口，未做页面回归；数据/资源完整性静态覆盖。
- 可见数据无同日多生日；多生日路径通过浏览器注入模拟验证，未改文件。
- 未构建 APK；原站完整版 1.12.1 保持原样；本项目单独发布。

## 构建

```powershell
python tools/build_lite.py                # 全量：复制/裁剪/转码/覆盖/打包（约 11 分钟）
python tools/build_lite.py --reuse-media  # 复用已转码 media 的快速重建（约 2–5 分钟）
python tools/verify_lite.py               # 静态/体积/外链/计数验收
```

产物哈希与清单以 `release/lite_manifest.json` 为准；本轮最终构建日志见 `reports/build_log_github.txt`；QA 见 `reports/qa_20261229/README.md`。
