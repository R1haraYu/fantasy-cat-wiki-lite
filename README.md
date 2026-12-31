# 幻想之都的黑猫 Wiki Lite

无外链资源、无抽卡、**300MB 以内**的《幻想之都的黑猫》轻量资料站。基于 1.12.2 数据，独立于完整版 Wiki 构建。

- **在线访问（GitHub Pages）**：https://r1harayu.github.io/fantasy-cat-wiki-lite/
- **离线包下载（GitHub Release）**：[wiki-site-1.12.2-lite.zip](https://github.com/R1haraYu/fantasy-cat-wiki-lite/releases/tag/v1.12.2-lite)（266.79 MB）
- 原完整版项目：[R1haraYu/fantasy-cat-wiki](https://github.com/R1haraYu/fantasy-cat-wiki)

![首页随机图](reports/screens/index_random_1440.png)

## 体积

| 项 | 大小 | 说明 |
|---|---|---|
| 站点目录 `docs/` | **284.00 MB**（283,995,846 B，2293 文件） | 直接可打开/部署；GitHub Pages 发布目录 |
| 离线包 zip | **266.79 MB**（266,794,958 B，2292 文件） | Release 资产；解压即站点根目录 |
| zip SHA-256 | `ea86b533a7b3dfc928cb248b80dffe708e2f60e0daabf69a7b219f14d6ba55e4` | 见 `release/lite_manifest.json` |
| 上限 | 300,000,000 B | docs / zip 均 < 300MB |

> 262MB zip 超过 GitHub 普通文件 100MB 限制，故作为 **Release 资产** 上传，不提交到 git；仓库本身约为 343MB（站点 + 源码/QA）。

## 特性

- **不做外链**：站点内 `http(s)://` 仅剩 `http://www.w3.org/2000/svg`（SVG 命名空间，非网络请求）；所有视频、语音、图片、Spine、脚本全部本地；运行时 0 外部请求；没有「下载 App」外链。
- **删除抽卡**：`gacha/`、导航/底栏入口、首页「许愿模拟器」横幅、搜索抽卡条目、抽卡专属图标全部移除。
- **首页 hero**：删除 QQ 群二维码/群号及 community 文案；改为 **12 张去重图片随机封面**。
  - 无生日：每次打开/刷新随机抽 1 张，静态展示（不滚动、无圆点、无 caption、不可点击；允许连续重复）。
  - 有角色生日：保留原生日功能（生日立绘、文案、点击进角色、多人生日轮播/圆点/悬停暂停、`?date=` 调试），并把本次抽中的那 1 张随机图加入轮播（生日 → 随机图 → 生日…）；随机图整次访问固定。
  - 随机池：13 个附件去重为 12 张（`23.png`/`23.jpg` 同一张，仅保留 `23.png`），无损 WebP，映射见 `lite_overrides/hero_gallery.json`。
  - 显示：完整画面（contain）+ 同图模糊铺底，不裁切人物/logo。
- **角色详情舞台**：按游戏原生 `P_UI_Avatar_*` 舞台坐标固定显示，30 个角色由逐角色固定表控制；立绘与背景/特效/书框伴生层同步；已移除运行时自动拟合。生日轮播放大 1.3 倍并裁成半身。
- **内容更新**：攻略列表与独立文章页、系统/图鉴/活动清理已同步。
- **画质/音质**：Spine 152 张贴图用**无损 WebP**（像素无损）；语音 513 条用 AAC-LC 24kHz 单声道（192k 请求，约 97kbps 有效上限）；首页 12 张图无损 WebP；视频/其余图片保持原样。
- **角色详情平板修复**：修复 901–1399px 名字/facts/标签/定位行重叠、901–1100px 属性数值重叠、≤1200px 侧栏按钮裁切；≥1400px 与 ≤900px 原布局不变。
- **生日功能保留**；角色详情生日字段不变。
- **非必要资源裁剪**：`img` PNG 母图 988 张（66.2MB）、Spine/语音母本、2 个未引用 fx、未引用的 `rank-core.js`/`rank-sim.js`/`data/rank_sim.js`、gacha 图标等。

> 说明：站点版本号为 **1.12.2**（与主站/App 同版）；以 `Wiki Lite` 名称区分。未在 Lite 仓库内构建 APK。

## 仓库结构

```text
.
├─ docs/                    Lite 站点（GitHub Pages 发布目录，含 .nojekyll）
├─ lite_overrides/          Lite 专属源码
│  ├─ birthday_hero.js      首页随机图/生日轮播逻辑
│  ├─ hero.css / hero/      hero 样式与 12 张无损 WebP
│  ├─ hero_src/             源附件（去重前）
│  ├─ hero_gallery.json     12 张图与源文件名/尺寸映射
│  └─ detail_tablet.css     角色详情 901–1399px 修复规则
├─ tools/
│  ├─ build_lite.py         构建脚本（从原完整站生成 docs/ 与 release zip）
│  └─ verify_lite.py        静态/体积/外链/计数验收
├─ reports/
│  ├─ lite_build_report.md  构建与 QA 总结
│  ├─ lite_manifest.json    体积/哈希/构建配置
│  ├─ qa_20261229/          发布前 QA 日志、修复前后截图、QA 说明
│  ├─ screens/              展示截图（首页、生日、角色详情、皮肤 3）
│  ├─ build_log_github.txt  本次构建日志
│  └─ verify_log.txt        验收输出
└─ release/
   ├─ lite_manifest.json    与 zip 对应的清单
   └─ wiki-site-1.12.2-lite.zip   （Release 资产；.gitignore 排除，不提交）
```

## 本地使用

```powershell
# 直接打开
docs/index.html

# 或起本地静态服务
python -m http.server 8793 --directory docs
# http://127.0.0.1:8793/
```

解压 Release 的 zip 后同样得到完整站点根目录。

## 重新构建 / 验收

完整重建需要原完整版 Wiki 的站点源码（`03_Wiki/site`，未包含在本仓库）：

```powershell
$env:WIKI_SITE_SRC = "C:\path\to\03_Wiki\site"
python tools/build_lite.py --reuse-media   # 复用 docs 中已转码的 Spine/语音，较快（约 2 分钟）
# 或去掉 --reuse-media 全量转码（约 11 分钟）

python tools/verify_lite.py                # docs + manifest；若 release zip 存在也校验 zip
```

`--reuse-media` 说明：首次仍需全量转码；之后可复用 `docs/assets/{spine,voice}`，更快。若仅需阅读/部署，直接用 `docs/` 或 Release zip 即可。GitHub Pages 从 `main` 分支 `/docs` 发布（`docs/.nojekyll`），无需 Actions 构建。

## QA 摘要（2026-12-29）

- 静态：1381 张图片 0 损坏；144 atlas / 152 页引用 0 缺失；368 处本地链接 0 缺失；外链/QQ/抽卡/下载 0；搜索 995（无抽卡）；513 条 m4a + 23 段 mp4 全量解码 0 错误。
- 页面：14 主页面 + 角色详情 × 1920/1440/1024/768/390/360/320/844×390/2560，共 160+ 次加载：无横向溢出、无断图、无 JS 异常、无外链。
- 角色：30/30 可见角色默认 Spine 正常；10019/10023 皮肤 3 立绘+背景+Q版正常。
- 首页：随机图 10 次打开均来自 12 张且静态；生日轮播（dots=2、5.2s 切换、回切、点击进角色）；悬停暂停/恢复；模拟双生日（dots=3、生日→生日→随机）；移动端/2560 宽通过。
- 网络：0 外链、0 HTTP 失败、0 JS 异常（使用高 backlog 测试服务；默认 `http.server` 在快速并发下会误报连接拒绝）。
- 详细记录：[`reports/qa_20261229/README.md`](reports/qa_20261229/README.md)；构建/修复摘要：[`reports/lite_build_report.md`](reports/lite_build_report.md)。

### 发布前修复的 2 个显示问题

1. **角色详情 901–1399px 重叠**：名字与 facts、标签与定位行、属性数值、侧栏按钮裁切 → `lite_overrides/detail_tablet.css`；修复前后截图见 `reports/qa_20261229/before_fix/`、`after_fix/`。
2. **首页随机图首版 cover 裁切**：竖图头部与横图 logo 被裁 → contain + 模糊铺底。

## 已知取舍 / 未改动

- 768–900px 角色详情沿用原手机版布局（立绘区竖长屏，内容下滚）；无重叠/溢出。
- 844×390 横屏首页沿用原上下堆叠布局（可滚动）；无溢出。
- 隐藏角色 6 名无可见入口，未做页面回归；数据/资源完整性由静态检查覆盖。
- 可见角色无同日多生日；多生日轮播通过浏览器注入模拟验证，未改文件。
- 不含抽卡/QQ 群入口；攻略正文保留 TapTap 原帖地址与官方 QQ 群号文本（不新增外部资源请求）。
- 游戏素材版权归 Pujia8 Studio 所有；本仓库为非官方资料整理，仅供学习交流，请以游戏内实际内容为准。

## 版本

- Wiki Lite 1.12.2（数据版本 1.12.2）
- 站点目录：284.00 MB；离线包：266.79 MB
- 构建时间：2026-12-31（Asia/Shanghai）
