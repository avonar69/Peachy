<a id="english"></a>

<p align="center">
  <img src="resources/peach-logo.png" alt="Peach" width="96">
</p>

<h1 align="center">Peachy</h1>

<p align="center"><a href="#english">English</a> · <a href="#简体中文">简体中文</a></p>

Peachy is an independent fork of [Peach](https://github.com/peach-mitao/peach), retaining its AGPL-3.0-or-later license and original attribution. This repository’s `master` publishes the custom features below. New upstream changes are reviewed in a separate compatibility PR before inclusion in a release.

## Peachy compared with upstream Peach

Reviewed on December 1, 2026 against upstream [v0.64.0](https://github.com/peach-mitao/peach/releases/tag/v0.64.0), including the v0.60.0–v0.63.0 release notes and the v0.64.0 source. Upstream labels these releases as pre-releases. Peachy follows its own release sequence; its version number does not imply the same upstream base. This is a feature comparison, not a claim that every upstream change is included.

| Area | Original Peach v0.64.0 | Peachy |
| --- | --- | --- |
| Core library and following | Local/cloud library, player, metadata, creator follows and Taste | Shares this foundation, with the custom additions below |
| Western metadata | StashDB and ThePornDB metadata/cover support, introduced in v0.61.0 | Extended StashDB confidence review, optional OSHASH, folder actor hints, saved-score quick matching and targeted resync |
| Actor identities | Catalog profile editing, aliases and artwork | StashDB URL/site-link sync, shared actor editing, duplicate-identity merge entry and backed-up merge workflows |
| Folder organization | Folder scans, catalog creation and video assignment by search or folder | Persistent studio/series/actor rules, actor names from subfolders, cross-page selection and queued bulk edits |
| RSS and download clients | Creator connectors and cloud downloads; qBittorrent tracking/import added in v0.62.0 | Custom RSS/Atom history, image previews, feed selection/pagination, debrid queues, SABnzbd, NZBGet and SABconnect++ links |
| Taste and statistics | Viewing-history Taste analysis | Dedicated sidebar pages, weighted Rated rankings, gender-aware actor traits, all-library tag statistics and remembered time ranges |
| Favorites and navigation | Library favorites and standard entity browsing | Favorites page with actor portraits and orgasm-count scene ordering; optional actor popup and native tab/context-menu links |
| Seek previews and scans | Playback previews and library scanning | Per-folder scan switches/timers and targeted new-video timeline jobs with configurable interval/speed/hardware decoding |
| Recent upstream features | AI library assistant, file browser, notification center, signed differential updates and customizable toolbar | Not included as a complete v0.64.0 upgrade; upstream integration requires separate compatibility review |
| Desktop packages | Windows x64, Intel macOS and Apple Silicon macOS | Windows x64 and Intel macOS; internal Peach names remain for installation compatibility |

Sources: [upstream releases](https://github.com/peach-mitao/peach/releases), [versioned upstream source](https://github.com/peach-mitao/peach/tree/v0.64.0). A feature omitted from this table is not evidence that either project lacks it.

## Peachy features

Thumbnail view and list view share a sort dropdown and direction control. Actor names in cards and list rows open the actor's profile.

Directory rules can assign each video's containing subfolder name as its actor, excluding videos directly in the selected parent. Reopening settings loads the saved rule. New rules enable inheritance for new files by default; saved choices are retained.

Folder lists support selecting every video across pages. Directory rules can combine a studio, series and multiple actors, apply to subfolders, and carry those assignments to new files. Scene and folder saves close the editor immediately and show progress or errors in the background-task popup. Additional edits wait in submission order and start automatically; each edit has its own status and completion receipt.

- **Languages and LAN access:** English by default, with Simplified/Traditional Chinese, Vietnamese, Japanese, Korean, German, Spanish, French and Portuguese. Settings, tasks, diagnostics and review screens are localized; LAN connections and ordinary HTTP origins are supported.
- **StashDB matching and review:** Combines filename, actor folder, studio, release date, duration and optional OSHASH evidence. Includes ignored text, adjustable confidence, quick application of saved scores, recent-media retries, a shared review queue and separate actor/studio/scene resync with manual edits protected.
- **Actor and studio information:** Actor photos, aliases, biographical details and scene tags; actor merging with backup and undo. Profiles and browsing cards show your average scene rating and thumbs-up/down totals, excluding unrated videos from the average.
- **Incremental scans and timeline previews:** Find-new is the default; folders have individual scan switches and schedules, with zero hours disabling automatic scans. New videos receive targeted timeline generation with configurable intervals, speed, hardware decoding and cancellation.
- **Playback:** Browser-aware direct-play negotiation, half-star ratings, resume positions, remembered volume, independent seek steps and shortcuts, mobile double-tap seeking, fullscreen sizing, and optional on-demand previews and performance features.
- **RSS and downloads:** Illustrated feeds, multiple previews, retained history, deduplication, pagination, feed filters and scheduled/manual refresh. AllDebrid, Real-Debrid, SABnzbd, NZBGet and SABconnect++ support includes download status, speed, completion receipts and optional import after download.
- **Desktop releases:** Windows x64 installers/portable packages and macOS Intel DMGs. Internal package names, data directories, executables and some asset filenames retain `peach`/`Peach` for compatibility with existing installations.

Download from [Peachy Releases](https://github.com/avonar69/Peachy/releases). These custom features are maintained by this fork and are not a claim that upstream Peach has merged them. See the installation and Docker instructions below, or [中文说明](#简体中文).

Custom build: RSS downloads in Manage following show illustrated posts with a main thumbnail, every preview image, and inline AllDebrid/Real-Debrid download icons. Post titles open the original article. Clear finished hides completed, failed or cancelled tasks, including failed link preparation; Close dismisses the popup when no transfer or import is active. Each feed can hide unsupported links. Configure a provider under Download providers; choose a container-visible folder for server downloads or leave it blank for browser downloads. See [test-build instructions](TEST-PACKAGE.en.md).

Following → All includes RSS updates. Each RSS feed has its own automatic-update switch and interval, defaulting to 6 hours; turning it off keeps saved posts and allows manual refresh.

Each RSS feed can keep saved posts forever or for a number of days, months or years, measured from first save. Repeated item IDs or article URLs combine into one post with merged links and previews. Expiry removes post content while retaining minimal duplicate-prevention records; downloaded files stay intact. Images and links remain addresses served by their original hosts.

Debrid downloads use the existing background-task popup across pages, with transfer/import status, cancellation and import retry. Each provider can enable **Scan and import after download** for a folder inside a configured media library; use container paths in Docker. Completed files enter a persistent, file-specific import. Metadata failure keeps the file and queued work survives restart. Browser downloads remain browser-managed; byte progress and automatic import apply to server-folder downloads.

Each provider has a maximum concurrent server-folder downloads setting, defaulting to 3 with a range of 1–10. Waiting files start as slots open. Single-file RSS download requests persist on the server and continue with the page closed; browser downloads remain controlled by the browser.

Saving the download limit verifies the value read back from the server. The popup keeps completed statuses; **Clear finished** hides terminal records while keeping files and download receipts. Imports in progress remain visible. RSS defaults to 20 posts per page, with choices of 10, 20, 50 or 100 and Previous/Next navigation; the browser remembers the choice.

Browsing and Playback includes separate, opt-in beta controls for local video buffering and faster repeat navigation. Controlled players remember volume and mute across videos, and configured seek steps also apply while the timeline has focus. See [performance research and limits](docs/PERFORMANCE.md); beta video buffering may use more network and memory.

<p align="center">A private video library: local drives, cloud drives and the creators you follow, all in one place.</p>

<p align="center">
  <a href="https://github.com/avonar69/Peachy/releases">Download installers</a> ·
  <a href="https://github.com/avonar69/Peachy/issues">Report a problem</a> ·
  <a href="#documentation">Documentation</a> ·
  <a href="README.md">中文</a>
</p>

<p align="center">
  <a href="https://github.com/avonar69/Peachy/releases"><img src="https://img.shields.io/github/v/release/avonar69/Peachy?include_prereleases&amp;filter=v*&amp;sort=semver&amp;display_name=tag" alt="release"></a>
  <a href="https://github.com/avonar69/Peachy/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/avonar69/Peachy/test.yml?branch=master&amp;label=tests&amp;logo=githubactions&amp;logoColor=white" alt="CI status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0--or--later-blue?logo=gnu&amp;logoColor=white" alt="license"></a>
  <a href="docs/TESTING_DESKTOP.md"><img src="https://img.shields.io/badge/Windows-x64-0078D4" alt="Windows x64"></a>
  <a href="docs/OPERATIONS.md#macos-独立测试包"><img src="https://img.shields.io/badge/macOS-DMG-555555?logo=apple&amp;logoColor=white" alt="Build and install the standalone macOS app"></a>
  <img src="https://img.shields.io/badge/18%2B-adult%20content-critical" alt="18+ adult content">
</p>

https://github.com/user-attachments/assets/a5610874-e611-41bb-be22-7d99f0d64b62

> **18+** For adults managing their own adult-content collections. The repository contains no media or site data. Access to outside sites requires the appropriate accounts and permissions.

## Features

- **Local and cloud together**: browse hard drives and mounted cloud drives, including 115, PikPak and OneDrive, in one library.
- **Pick from the video wall**: drag through a full-screen cover wall and play in place, with versions and parts of the same title grouped together.
- **Player subtitles**: load local subtitles, search SubtitleCat for simplified and traditional Chinese subtitles by video code, then adjust fonts, size, colors and backgrounds. No API key is required; results may include machine translations.
- **Bring your existing collection**: read NFO files and posters, then fill missing titles, performers, studios and covers from multiple sources while keeping your edits.
- **Follow across sites**: combine a creator's updates from FANBOX, Patreon, Kemono and other sites, with matching posts grouped into one card.
- **Find your next watch**: subscribe to performers' new releases, discover titles based on your taste and save them to your want list.
- **Cloud download**: search by video code or paste a magnet link, send it to 115 or PikPak and organize the downloaded video into your library automatically.
- **Add JAV from your browser**: detect or select a video code on JavDB, MissAV, Jable and other sites, then send it to Peach for cloud download and library ingestion. The [userscript](https://github.com/peach-mitao/peach-userscript) is maintained independently by upstream; see [installation and pairing](docs/JAV_BROWSER.md).
- **Taste preferences**: combine viewing, feedback, your library, browser history, bookmarks and follows to understand your preferences. Read history and bookmarks from supported local browsers in one action, or import HTML bookmarks and Chromium Bookmarks JSON. Stop reading a source or remove it when needed. See [taste data sources](docs/TASTE_SOURCES.md).

**Statistics** and **Taste** are sidebar pages below Flagged. Taste opens on **Peach Interior**, with most-watched Actors, Studios and Scenes, followed by **Rated** and your top 20 actor traits and scene tags. Taste rankings stay expanded and read down each ten-row column. Actor lists and traits follow the saved Actors gender filter by default; each browser can turn this off. Statistics includes all-library actor traits and scene tags and opens its bottom panel on Recently viewed.

Actor profiles accept a StashDB performer URL in **Edit actor info**. Rematch metadata uses that exact identity when linked. The profile shows the StashDB URL below aliases and a links button beside Sync. **Resync Actors** fills profile links directly from existing StashDB identities without querying scenes.

Actor URL saves validate changed fields. If the same StashDB identity belongs to another local actor, the form names that actor and directs you to merge duplicates in Manual review. Linked-profile lookup failures are distinguished from name-search failures.

Statistics shows top 20 actor traits in a single column on the left and top 30 scene tags in a single column on the right. Counts cover every active library video, including unwatched videos, with each video counted once per trait or tag regardless of capitalization. Country codes display full names, such as RU → Russia. **Most played**, beside Recently viewed, lists scene play rankings; the bottom panel also includes Tag source. Actor-trait menus in Statistics and Taste independently remember selected dimensions in each browser. Taste keeps its viewing and feedback weighting.

On the Actors page, **Select actors** enables checkboxes and **Select all shown**. **Edit selected actors** applies only checked fields to the selection in one transaction. **Merge selected actors** lets you choose the actor name to keep, requires confirmation, saves a backup and blocks conflicting source identities. StashDB URLs are edited individually.

If a StashDB URL is already linked to another actor, **Merge duplicate actors** opens both profiles directly from the save error. Cancel returns to your unsaved form; a confirmed merge opens the resulting actor and keeps the linked URL. Other unsaved profile edits are not applied by merging.

Taste remembers its selected time range per browser, including the last 24 hours and last six months (180 days). Rated ranks actors and studios using `(rated scenes × average + 5 × library average) / (rated scenes + 5)` for the selected window; displayed averages remain unchanged. The Taste summary sentence is omitted.

**Favorites** in the sidebar shows separate actor and studio rows, newest favorites first, with mouse-wheel and touch scrolling. Actor portraits are 80px circles. Videos with recorded orgasms appear below, highest count first; list view shows and sorts the **Orgasm Count** column. Actor, studio and scene links support normal browser tabs and context menus. **Browsing and Playback → Open actor profiles in a large popup** is optional and off by default: an ordinary actor click opens the existing profile layout over the current page, preserving its position. Close returns to that page; middle-click and modified clicks use normal tabs.

Watch history, favorites and settings stay on your computer. Scanning leaves original files untouched; manual organization offers a preview and an undo for the last batch.

Scanning, follow updates and new-release metadata collection save their progress and continue unfinished items after the app restarts. See [task recovery](docs/OPERATIONS.md#长时任务断点续跑) for recovery boundaries.

The combined "Send version statistics and error diagnostics (recommended)" option is checked by default. Clear it during installation, first setup or in settings to disable both. Saved opt-out choices are preserved. While enabled, it sends the listed technical fields to Sentry; full logs, diagnostic ZIPs, media details and watch history are excluded. See [remote diagnostics](docs/DIAGNOSTICS.md#可选远程诊断).

Sharing library and taste details is a separate option in the installer and settings, off by default. Review the complete fields and local preview before explicitly consenting to weekly snapshots of works, tags, ratings, viewing summaries and every preference dimension. Account, device and installation identifiers are excluded. Detailed snapshots can still be linked or re-identified, and the receiving service can see the connection IP. See the [diagnostics reference](docs/DIAGNOSTICS.md#馆藏与口味群体研究).

## Screenshots

Try search, filters and profiles in the [read-only demo](https://demo.peach.video). Click a screenshot for the original image.

<table>
  <tr>
    <td width="50%"><a href="https://peach.video/assets/screenshots/home-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/home-20261014.webp" alt="Library filters and video cards" width="600"></a></td>
    <td width="50%"><a href="https://peach.video/assets/screenshots/profile-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/profile-20261014.webp" alt="Performer portrait, profile and videos" width="600"></a></td>
  </tr>
  <tr>
    <td align="center">Library: browse by performer, source and tag</td>
    <td align="center">Performer profile: details, aliases and all videos</td>
  </tr>
  <tr>
    <td><a href="https://peach.video/assets/screenshots/follow-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/follow-20261014.webp" alt="Creator navigation and image updates" width="600"></a></td>
    <td><a href="https://peach.video/assets/screenshots/stats-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/stats-20261014.webp" alt="Library, storage and content statistics" width="600"></a></td>
  </tr>
  <tr>
    <td align="center">Following: creator updates across sites</td>
    <td align="center">Statistics: storage and watch history</td>
  </tr>
  <tr>
    <td colspan="2"><a href="https://peach.video/assets/screenshots/wall-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/wall-20261014-readme.webp" alt="Full-screen video cover wall" width="1200"></a></td>
  </tr>
  <tr>
    <td colspan="2" align="center">Video wall: drag to browse, play in place</td>
  </tr>
</table>

## Download and use

### Windows

1. Download the full installer, `Peach-<version>-windows-x64-setup.exe`, from [Releases](https://github.com/avonar69/Peachy/releases) and run it. No administrator rights needed. Alternatively, extract the full portable package and run `Peach.exe`.
2. Choose media directories and access permissions on the setup page that opens in your browser.
3. Start scanning, then browse and play in your browser.

The full installer includes media tools for offline installation. The smaller lite installer downloads tools as needed during setup.

Test builds are unsigned. If Windows says “Windows protected your PC”, confirm the file came from this project's Releases, then choose “More info → Run anyway”. See the [Windows guide](docs/TESTING_DESKTOP.md) for installation, updates and troubleshooting.

### Build on macOS

Build a self-contained `.app` and DMG locally on macOS. Running it requires neither Python, a source checkout, nor another computer. See [the macOS build guide](docs/OPERATIONS.md#macos-独立测试包).

The release workflow generates an Intel (`macos-x86_64.dmg`) test package. Check the actual assets on [Releases](https://github.com/avonar69/Peachy/releases) for availability. Open the image and drag Peach into Applications. Test packages are not notarized; media tools must be installed separately.

### Run from source (Windows, macOS)

Requires Git, uv and Python 3.14 or newer. See [running from source](docs/OPERATIONS.md#从源码运行windowsmacos).

### Docker (VPS / NAS)

See [Docker deployment](docs/DOCKER.md) for setup and supported configurations.

## FAQ

- **Will it change my files?** Scanning and filling in details leave originals untouched. Manual organization renames or moves files; emptying the trash deletes files, and resource-sync cleanup removes empty folders. Each requires confirmation.
- **Which cloud drives work?** Drives mounted as local folders through tools such as CloudDrive2; see [cloud drive mounts](docs/CLOUDDRIVE.md). Cloud download supports 115 and PikPak, with sign-in tokens stored locally.
- **How do I watch on my phone?** Allow devices on the same network during setup, connect your phone to that network, open the address shown and set an access password.
- **Where is my data?** In the local `peach-data` folder. The Windows build defaults to `%LOCALAPPDATA%\Peach\peach-data`.

## Reporting problems

Check [user feedback](https://github.com/avonar69/Peachy/issues), or [open an issue](https://github.com/avonar69/Peachy/issues/new/choose) with the version, steps, expected result and actual result. Hide credentials, LAN addresses and full paths in screenshots; do not upload databases or media. Report security issues privately through the [security policy](SECURITY.md).

## Documentation

[Operations](docs/OPERATIONS.md) · [Sourcing](docs/SOURCING.md) · [External players](docs/EXTERNAL_PLAYERS.md) · [Changelog](CHANGELOG.md)

Interface languages, StashDB and playback options: [Feature changelog](docs/CUSTOM-CHANGELOG.en.md) · [Test package guide](TEST-PACKAGE.en.md) · [StashDB setup](docs/STASHDB.md)

Scanning and acquisition includes a Stop scan button that preserves completed work. With StashDB scene pictures disabled, automatic matching only looks up existing actors and studios; the setup guide explains filename recognition and scene-based cast correction.

Data management defaults to **Scan All (Find new)**. It lists folders and registers files, then probes media, generates missing previews, fetches metadata and matches StashDB only for videos added during that scan. With no new videos it finishes immediately after discovery. Choose **Scan All (Fresh)** in the menu and confirm to process all videos while preserving saved metadata, pictures and history; usable previews are reused. Targeted metadata, preview and failed-item actions remain available. Directory discovery still counts all files, without reading every video's contents. Missing local files retain safe disappearance handling; remote sources retain resource-sync reconciliation.

Actor pages include editable profile details on the right, birthdate-based ages and aliases with spaces. Sources & subscriptions → StashDB offers separate Resync Actors and Resync Studios actions that refresh existing identities without searching scenes.

Contributing: [Development guide](AGENTS.md) · [Testing and dependencies](docs/TESTING.md)

## Related projects

Thanks to [amane](https://github.com/sqzw-x/amane), [Gfriends](https://github.com/gfriends/gfriends), [CloudDrive2](https://www.clouddrive2.com/) and others. See the [reuse inventory](docs/REUSE.md) for full credits and details.

## Star History

<a href="https://www.star-history.com/?repos=peach-mitao%2Fpeach&amp;type=date&amp;logscale=&amp;releases=&amp;legend=top-left">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=peach-mitao/peach&amp;type=date&amp;theme=dark&amp;logscale&amp;legend=top-left">
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=peach-mitao/peach&amp;type=date&amp;logscale&amp;legend=top-left">
    <img alt="Peach Star History" src="https://api.star-history.com/svg?repos=peach-mitao/peach&amp;type=date&amp;logscale&amp;legend=top-left">
  </picture>
</a>

## License

[AGPL-3.0-or-later](LICENSE) · Copyright (C) 2026 longmeidao. Third-party components retain their own licenses.

---

# 简体中文

Peachy 是基于 [Peach](https://github.com/peach-mitao/peach) 的独立分支，保留原项目的 AGPL-3.0-or-later 许可证及作者归属。此仓库的 `master` 发布定制功能；最新上游代码通过独立兼容性 PR 评估，未合入的功能不属于当前发行版。

## Peachy 与原版 Peach 对比

核对日期为 2026 年 12 月 1 日，依据上游 [v0.64.0](https://github.com/peach-mitao/peach/releases/tag/v0.64.0)、v0.60.0–v0.63.0 发行说明及 v0.64.0 源码。上游这些版本均标为预发布。Peachy 使用独立版本序列，版本号不代表相同的上游基线；此表描述功能范围，不表示已纳入全部上游更新。

| 范围 | 原版 Peach v0.64.0 | Peachy |
| --- | --- | --- |
| 馆藏与关注基础 | 本地与云盘馆藏、播放器、资料、创作者关注和口味分析 | 保留共同基础，并提供下列定制能力 |
| 欧美资料 | v0.61.0 引入 StashDB、ThePornDB 资料与封面支持 | 扩展 StashDB 置信度复核、可选 OSHASH、目录演员线索、缓存得分快速匹配及定向重同步 |
| 演员身份 | 名册资料、别名和图片编辑 | StashDB 地址与站点链接同步、批量编辑、重复身份合并入口及带备份的合并流程 |
| 目录整理 | 目录扫描、创建名册身份、按搜索或目录分配作品 | 持久化厂牌、系列与演员规则，子目录名作为演员，跨页全选及批量编辑排队 |
| RSS 与下载 | 创作者连接器、云下载；v0.62.0 加入 qBittorrent 跟踪与导入 | 定制 RSS/Atom 历史、图片预览、订阅筛选与分页、debrid 队列、SABnzbd、NZBGet 和 SABconnect++ 链接 |
| 口味与统计 | 基于观看历史的口味分析 | 独立侧栏入口、评分数量加权排行、性别筛选与演员特征、全馆藏标签统计及时间范围记忆 |
| 收藏与浏览 | 馆藏收藏和实体浏览 | 收藏演员头像与高潮次数作品排行；可选演员弹窗及浏览器原生标签页、右键链接操作 |
| 时间轴与扫描 | 播放预览和馆藏扫描 | 每目录扫描开关与定时、新视频定向缩略图任务，可配置间隔、速度及硬件解码 |
| 上游近期能力 | AI 馆藏助手、文件浏览器、通知中心、签名差量更新及工具栏定制 | 当前并非完整 v0.64.0 升级，纳入上游能力需要独立兼容性评估 |
| 桌面发行 | Windows x64、Intel macOS 与 Apple Silicon macOS | Windows x64 与 Intel macOS；保留部分 Peach 内部名称以兼容已有安装 |

依据：[上游发行记录](https://github.com/peach-mitao/peach/releases)、[固定版本源码](https://github.com/peach-mitao/peach/tree/v0.64.0)。表中未列出某项功能，不代表任一项目不支持它。

## Peachy 功能

- **多语言与局域网访问**：默认英文，提供简繁中文、越南语、日语、韩语、德语、西班牙语、法语及葡萄牙语；覆盖设置、任务、诊断与复核界面。支持显式开放局域网连接及普通 HTTP 环境。
- **目录资料与批量编辑**：卡片与列表共用排序下拉框和方向按钮，演员姓名可打开资料页。列表可跨页选择整个目录；目录规则组合厂牌、系列与多个演员，支持子目录及新文件继承。可按视频所在子目录名称关联演员，父目录直属视频不参与此项关联。打开设置读取已保存规则；新规则默认启用新文件继承，已保存选择保持原值。保存资料后关闭编辑窗口，任务浮层显示进度或错误。连续提交按顺序排队，逐项显示状态并自动开始下一项。
- **StashDB 匹配与复核**：综合文件名、演员目录、厂牌、日期、时长及可选 OSHASH；支持忽略文本、可调门槛、已有分数快速匹配、近期视频重试及统一人工复核。演员、厂牌和作品可分别同步，手工修订受到保护。
- **演员与厂牌资料**：同步演员照片、别名、生日、身高等资料及作品标签；提供演员合并、备份与撤销。资料页和名册显示个人平均星级与喜欢／不喜欢数量，未评分影片不计入均值。
- **增量扫描与时间轴**：默认只处理新增视频；媒体目录支持独立扫描开关与周期，零小时关闭自动扫描。新增视频定向生成时间轴，提供间隔、速度、硬件解码及停止控制。
- **播放控制**：协商浏览器可直接播放的编码；提供半星评分、续播进度、音量记忆、四向跳转与快捷键、手机双击跳转、全屏比例及实验按需预览和性能开关。
- **RSS 与下载**：图文订阅、多个预览、保存历史、去重、分页、多订阅筛选、定时和手动刷新；支持 AllDebrid、Real-Debrid、SABnzbd、NZBGet 和 SABconnect++，显示下载状态、速率及完成标记，可在下载后定向导入。
- **桌面发行**：提供 Windows x64 安装包与免安装包，以及 macOS Intel DMG。为保持已有配置及更新兼容性，内部 Python 包、数据目录、可执行文件与部分制品文件名保留 `peach`／`Peach`。

下载与更新以 [Peachy Releases](https://github.com/avonar69/Peachy/releases) 为准；这些功能来自本定制分支，不代表上游 Peach 已合入。安装和 Docker 用法沿用下文，英文说明见 [English](#english)。

直接播放按浏览器对片源实际容器、视频 profile 与音频组合的报告协商，覆盖可用的 HEVC／H.265、H.264、AV1、VP8／VP9 等编码；不支持时保留兼容转换与失败回退。浏览与播放设置提供默认关闭的按需拖动预览，直接在浏览器解码非计费本地影片的悬停帧，仅使用小型内存缓存，不生成时间轴文件。

时间轴预览提供关闭、每 10 秒、每 30 秒与自定义 1–3600 秒间隔；可选 CPU、CUDA 或实验 Vulkan 解码，硬件不可用时回退 CPU。媒体库设置提供转码缓存目录和总容量上限。播放器根据客户端 AV1 能力优先直读兼容 MP4，统计面板展示编码、播放方式与转换依据；卡片悬停不启动整片转码。

缩略图采集可在任务浮层或数据管理页选择低占用、标准、全速，独立于扫描速度和采样密度。默认低占用；任务结束后运行面板自动隐藏。

时间轴缩略图任务显示独立进度与停止按钮，FFmpeg 按所选速度分配线程，任务取消后回收自身子进程。自动扫描只为本次新增且具备时长的视频生成时间轴，不检查已有影片；活动定向任务可追加下一次扫描的新作品，同一轮不重复尝试失败项。已保存的采样间隔和关闭开关继续生效。设置中的显式生成操作用于全库补缺或重新生成。播放器拖动预览按单格裁切图集，支持恢复播放和末张不足十行的预览图。详情见[性能选项与验证范围](docs/PERFORMANCE.md)。

定制版本在关注管理提供 RSS 图文列表，展示主缩略图、全部预览图及带 AllDebrid／Real-Debrid 图标的下载链接，标题可打开原文章。「清除已结束」隐藏已完成、失败或取消的任务，包括链接准备失败；没有传输或导入在运行时可关闭浮层。每个订阅可隐藏不支持的链接。在下载渠道保存密钥及可选目录；容器目录用于服务端下载，留空交给浏览器。设计边界见 [RSS 下载决策](docs/adr/0116-rss-debrid-downloads.md)。

关注页的「全部」包含 RSS 更新。每条 RSS 订阅可独立开启自动更新并设置间隔，默认 6 小时；关闭自动更新仍保留已取得条目，并可手工检查更新。

RSS 来源可单独设置永久保存，或按天、月、年保留已保存条目；期限从首次保存起算，刷新不延长。同一订阅中的稳定条目标识或相同文章地址合并为一条，下载链接与预览合并保留。到期清退条目内容，保留最小去重记忆，已下载文件不动。图片与链接保存地址，原站仍需提供相应资源。

debrid 下载沿用后台任务浮层，跨页展示传输与导入进度，可取消并重试导入。每个下载渠道可启用「完成后扫描导入」；目录须位于已配置媒体库内，Docker 使用容器路径。完成的文件通过单条摄取与持久后继进入定向资料处理；资料失败保留文件，重启继续排队任务。浏览器直接下载由浏览器管理，服务端字节进度及自动导入用于配置目录的下载。

下载渠道可设置最大同时下载数（每个渠道默认 3，范围 1–10），用于服务端目录下载。等待中的文件在有空位时自动开始；RSS 单文件下载请求由服务端保存并接续，不依赖网页保持打开。浏览器下载并发由浏览器管理。

并发设置保存后读取服务端确认结果。下载浮层保留已完成状态，「清除已结束」隐藏结束记录并保留文件和下载凭据；仍在导入的记录继续显示。RSS 每页默认显示 20 条，可选择 10、20、50 或 100 条并翻页，浏览器保存该选择。

「浏览与播放」提供默认关闭的视频缓冲与快速界面实验开关；播放器记住本机音量和静音，四向跳转在时间滑条获得焦点时仍使用已设置步长。研究依据、流量取舍与验证范围见[实验性能选项](docs/PERFORMANCE.md)。

<p align="center">给自己用的私人影片馆藏：本地硬盘、网盘和关注的创作者，放在一个地方看。</p>

<p align="center">
  <a href="https://github.com/avonar69/Peachy/releases">下载安装包</a> ·
  <a href="https://github.com/avonar69/Peachy/issues">问题反馈</a> ·
  <a href="#文档">文档</a> ·
  <a href="README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/avonar69/Peachy/releases"><img src="https://img.shields.io/github/v/release/avonar69/Peachy?include_prereleases&amp;filter=v*&amp;sort=semver&amp;display_name=tag" alt="release"></a>
  <a href="https://github.com/avonar69/Peachy/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/avonar69/Peachy/test.yml?branch=master&amp;label=tests&amp;logo=githubactions&amp;logoColor=white" alt="CI 状态"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0--or--later-blue?logo=gnu&amp;logoColor=white" alt="license"></a>
  <a href="docs/TESTING_DESKTOP.md"><img src="https://img.shields.io/badge/Windows-x64-0078D4" alt="Windows x64"></a>
  <a href="docs/OPERATIONS.md#macos-独立测试包"><img src="https://img.shields.io/badge/macOS-DMG-555555?logo=apple&amp;logoColor=white" alt="macOS 独立应用构建与安装"></a>
  <img src="https://img.shields.io/badge/18%2B-adult%20content-critical" alt="18+ 成人内容">
</p>

https://github.com/user-attachments/assets/a5610874-e611-41bb-be22-7d99f0d64b62

> **18+** 仅供成年人管理自己的成人内容馆藏。仓库不含媒体或站点数据；连接外部站点需有相应账号和访问权。

## 能做什么

- **本地、网盘一起看**：硬盘与已挂载的 115、PikPak、OneDrive 等网盘汇成一个馆藏。
- **播放墙挑片**：拖动全屏封面墙，点开原位播放；同一番号的不同版本与分卷集中切换。
- **播放器字幕**：加载本地字幕，按番号搜索 SubtitleCat 简繁中文字幕并选择加载，调整字体、字号、颜色与背景。在线搜索无需 API Key，来源可能包含机翻。
- **接手已有收藏**：直接读取 NFO 和海报，缺少的标题、女优、厂牌与封面可从多个来源补齐，保留手动修改。
- **跨站关注**：同一创作者在 FANBOX、Patreon、Kemono 等站点的更新汇到一起，同一作品合成一张卡。
- **追新作、找想看的**：按女优订阅新作，按口味发现作品，用「想要」清单留住待找的片子。
- **云下载**：按番号查找资源或粘贴磁力，提交到 115 或 PikPak，落地后自动整理入库。
- **浏览器添加 JAV**：在 JavDB、MissAV、Jable 等站点识别或选中番号，一键交给 Peach 云下载入库。[用户脚本](https://github.com/peach-mitao/peach-userscript)由上游独立维护，见[安装与配对](docs/JAV_BROWSER.md)。
- **口味**：结合观看、反馈、馆藏、浏览历史、书签与关注关系分析偏好。一次读取本机浏览器的历史和书签，也可导入 HTML 书签或 Chromium Bookmarks JSON；来源可停止读取或删除。见[口味数据来源](docs/TASTE_SOURCES.md)。

「统计」与「口味」位于侧栏「已标记」下方。口味默认打开「Peach 内部」，依次展示最多观看的演员、厂牌与场景、评分排行、前二十个演员资料特征与场景标签；口味排行完整展开，每列十项，按列递增。演员榜和特征默认跟随演员页保存的性别筛选，可在每个浏览器单独关闭。统计包含全馆藏演员特征与场景标签，底部面板默认显示最近看过。

演员资料编辑支持 StashDB 演员页地址，重新匹配资料时按已绑定身份直接查询。地址显示在别名下方，同步按钮旁的外链按钮展示来源网站。「重新同步演员」按现有 StashDB 身份补齐外链，不查询场景。

演员地址保存只校验本次修改的字段。相同 StashDB 身份已归属其他本地演员时，表单展示该演员名称，并提示在人工复核中合并重复身份。已绑定资料读取失败与姓名搜索未匹配分别提示。

统计页左侧单列展示前二十项演员特征，右侧单列展示前三十项场景标签。两者按全部有效馆藏视频计数，包括未观看视频，忽略大小写，同一视频的相同特征或标签只计一次。国籍代码展开为完整国家名。底部面板提供最近看过、最多播放与标签来源。统计与口味页的演员特征菜单分别在浏览器记忆选择，口味继续使用观看与反馈权重。

演员页提供多选与全选当前显示项。批量编辑只应用勾选的字段，整批在同一事务内保存；所选演员合并可选择保留的名字，明确确认后备份并合并，来源身份冲突时阻止执行。StashDB 地址逐个编辑。

保存 StashDB 地址遇到重复绑定时，可在错误提示处直接打开两位演员的合并预览。取消后返回未保存的表单；确认合并后打开合并结果并保留来源地址，其他未保存字段不随合并提交。

口味分析范围由浏览器记忆，包含最近二十四小时与最近六个月（一百八十天）。评分榜按当前范围的馆藏平均分加入五个先验评分，公式为「（评分场景数 × 实际均分 ＋ 5 × 馆藏均分）÷（评分场景数 ＋ 5）」；实际均分不变。口味画像省略总结句。

侧栏收藏页按最近收藏在前的顺序，分别横向展示演员与厂牌，支持鼠标滚轮和触摸滚动，演员头像为 80px 圆形。下方视频按高潮记录次数递减排列，列表显示并排序高潮计数列。演员、厂牌与场景链接支持浏览器新标签页和右键菜单。「浏览与播放」可开启演员资料大浮层，默认关闭；普通点击在保留原页面位置的情况下展示既有演员资料布局，关闭即返回。中键和修饰键继续使用浏览器原生链接行为。

观看记录、收藏和设置保存在本机。扫描不动原文件；手动整理先预览，可撤回上一批。

扫描、关注更新和新作资料采集会保存进度，应用重启后继续处理未完成的项目。恢复范围见[断点续跑](docs/OPERATIONS.md#长时任务断点续跑)。

「发送版本统计与错误诊断（推荐）」默认勾选，可在安装、首次设置或设置页取消。两类技术事件由同一开关控制，已保存的关闭选择会保留。启用后向 Sentry 发送页面列出的技术字段，不自动上传完整日志、诊断 ZIP、媒体信息或观看记录。见[远程诊断说明](docs/DIAGNOSTICS.md#可选远程诊断)。

馆藏与口味明细上传在安装器和设置页另设独立选项，默认关闭。设置页先展示完整字段与本机预览，经明确同意后，每周上传作品、标签、评分、观看汇总及全部偏好维度的明细；不含账号、设备或安装标识。明细仍有跨次关联与再识别风险，接收服务可见连接 IP。见[馆藏与口味群体研究](docs/DIAGNOSTICS.md#馆藏与口味群体研究)。

## 截图

[在线演示](https://demo.peach.video) 可直接体验搜索、筛选和资料页，操作不会保存。点击截图查看原图。

<table>
  <tr>
    <td width="50%"><a href="https://peach.video/assets/screenshots/home-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/home-20261014.webp" alt="馆藏：首页筛选与作品卡片" width="600"></a></td>
    <td width="50%"><a href="https://peach.video/assets/screenshots/profile-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/profile-20261014.webp" alt="女优页：人像、资料与全部作品" width="600"></a></td>
  </tr>
  <tr>
    <td align="center">馆藏：按人物、来源和标签找片</td>
    <td align="center">女优页：资料、别名和全部作品</td>
  </tr>
  <tr>
    <td><a href="https://peach.video/assets/screenshots/follow-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/follow-20261014.webp" alt="关注：创作者导航与图片更新" width="600"></a></td>
    <td><a href="https://peach.video/assets/screenshots/stats-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/stats-20261014.webp" alt="统计：馆藏、存储与内容分布" width="600"></a></td>
  </tr>
  <tr>
    <td align="center">关注：创作者的跨站更新</td>
    <td align="center">统计：片子存在哪、看了多少</td>
  </tr>
  <tr>
    <td colspan="2"><a href="https://peach.video/assets/screenshots/wall-20261014.png" target="_blank" rel="noopener"><img src="https://peach.video/assets/screenshots/wall-20261014-readme.webp" alt="播放墙：全屏作品封面与浏览控件" width="1200"></a></td>
  </tr>
  <tr>
    <td colspan="2" align="center">播放墙：拖动挑片，原位播放</td>
  </tr>
</table>

## 下载与使用

### Windows

1. 从 [Releases](https://github.com/avonar69/Peachy/releases) 下载完整安装包 `Peach-<版本>-windows-x64-setup.exe`，双击安装，无需管理员权限；也可下载完整免安装包，解压后运行 `Peach.exe`。
2. 浏览器打开首次设置页后，选择媒体目录和访问范围。
3. 开始扫描，随后在浏览器里浏览和播放。

完整安装包携带媒体工具，可离线安装；轻量安装包体积更小，安装时按需下载工具。

测试版尚未签名。若 Windows 提示「已保护你的电脑」，确认来自本项目的 Release，再点「更多信息 → 仍要运行」。安装、更新和故障排查见 [Windows 使用说明](docs/TESTING_DESKTOP.md)。

### macOS 本机构建

macOS 可在本机构建独立 `.app` 与 DMG，运行不需要 Python、源码或另一台电脑。构建与安装见 [macOS 独立测试包](docs/OPERATIONS.md#macos-独立测试包)。

发版流程生成 Intel（`macos-x86_64.dmg`）测试包，可下载版本以 [Releases](https://github.com/avonar69/Peachy/releases) 的实际资产为准。打开镜像并将 Peach 拖入「应用程序」。测试包未完成 Apple 公证，媒体工具需另行准备。

### 从源码运行（Windows、macOS）

需要 Git、uv 和 Python 3.14 或更高，步骤见[源码运行](docs/OPERATIONS.md#从源码运行windowsmacos)。

### Docker（VPS / NAS）

部署步骤与支持范围见 [Docker 部署](docs/DOCKER.md)。

## 常见问题

- **会改我的文件吗？** 扫描、补资料不碰原文件。手动整理会改名或移动；清空回收站会删除文件，资源同步中的清理会删除空目录，均需确认。
- **支持哪些网盘？** 通过 CloudDrive2 等工具挂载为本地目录的网盘，详见[网盘挂载](docs/CLOUDDRIVE.md)；云下载支持 115 和 PikPak，登录令牌保存在本机。
- **手机上怎么看？** 首次设置时允许同一局域网的设备访问，手机连同一网络，打开设置页给出的地址，并设置访问密码。
- **数据存在哪？** 本机的 `peach-data` 文件夹；Windows 版默认位于 `%LOCALAPPDATA%\Peach\peach-data`。

## 问题反馈

先查看[用户反馈](https://github.com/avonar69/Peachy/issues)，或[提交问题](https://github.com/avonar69/Peachy/issues/new/choose)，附上版本、操作步骤、预期与实际结果。截图请遮掉凭据、局域网地址和完整路径，不要上传数据库或媒体；安全问题按[安全政策](SECURITY.md)私下报告。

## 文档

[运行与配置](docs/OPERATIONS.md) · [来源采集](docs/SOURCING.md) · [外部播放器](docs/EXTERNAL_PLAYERS.md) · [变更日志](CHANGELOG.md)

界面语言、StashDB 与播放选项：[功能变更](docs/CUSTOM-CHANGELOG.en.md) · [测试包使用说明](TEST-PACKAGE.en.md) · [StashDB 配置](docs/STASHDB.md)

扫描与采集提供停止按钮，已完成的工作会保留。关闭 StashDB 作品图片时，自动采集只匹配已有演员与厂牌；文件名识别与作品演员纠正的用途见配置说明。

数据管理的默认入口为「扫描全部（查找新增）」：遍历目录登记文件，仅对本趟新增影片读取资料、探测媒体、生成缺少的预览与执行 StashDB 匹配。没有新增影片时直接结束。下拉菜单的「扫描全部（完整扫描）」经确认后处理所有影片，保留已保存资料、图片与历史；已有可用预览继续复用。仅补全资料、仅生成预览与失败重试仍可单独执行。扫描期间仍会统计整个目录中的文件；这项目录发现不读取每个视频内容。本机根可读时沿用缺失文件标记，远程来源沿用资源同步对账。

演员页支持右侧资料与手工编辑，年龄按出生日期计算，别名保留名字内部空格。「来源与订阅 → StashDB」提供演员与厂牌独立重新同步，直接读取现有实体，不搜索作品。

参与开发：[开发约定](AGENTS.md) · [测试与依赖](docs/TESTING.md)

## 相关项目

感谢 [amane](https://github.com/sqzw-x/amane)、[Gfriends](https://github.com/gfriends/gfriends)、[CloudDrive2](https://www.clouddrive2.com/) 等项目，完整致谢与复用说明见[复用清单](docs/REUSE.md)。

## Star 历史

<a href="https://www.star-history.com/?repos=peach-mitao%2Fpeach&amp;type=date&amp;logscale=&amp;releases=&amp;legend=top-left">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=peach-mitao/peach&amp;type=date&amp;theme=dark&amp;logscale&amp;legend=top-left">
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=peach-mitao/peach&amp;type=date&amp;logscale&amp;legend=top-left">
    <img alt="Peach Star 历史" src="https://api.star-history.com/svg?repos=peach-mitao/peach&amp;type=date&amp;logscale&amp;legend=top-left">
  </picture>
</a>

## 许可证

[AGPL-3.0-or-later](LICENSE) · Copyright (C) 2026 longmeidao。第三方组件保留各自的许可证。

## 演员性别与全屏快进反馈

演员名册的「演员性别」菜单支持多选，并在本浏览器保存；首页等页面的随机演员沿用同一筛选。未取得性别的演员归「未知」，默认显示全部。StashDB 的「重新同步演员」会更新性别，手工资料覆盖仍保留。全屏播放时按快进／快退快捷键或手势，顶部中央短暂显示目标播放位置、总时长和进度条。

## 目录发现与浏览偏好

媒体目录支持父目录和子目录分别配置。每行的「扫描更新」控制数据管理手工扫描和自动扫描的新增文件发现；父目录遍历跳过单独配置的子目录，子目录按自己的开关处理。关闭开关保留已有馆藏、图片和历史。自动重扫间隔默认 0 小时，表示不自动扫描；填写 1–8760 小时后按该间隔执行「查找新增」，手工扫描完成也会重设该目录时钟。

手机播放器在画面右半侧双击执行小步快进，左半侧双击执行小步快退，沿用各自保存的步长。Following 的 RSS 菜单可多选订阅源，分页只统计所选来源，并在本浏览器保留选择；「全部 RSS 订阅源」恢复显示所有来源。

## 作品资料编辑与重新匹配

数据管理 → 人工复核 → 演员合并提供名字与别名相似建议，涵盖姓名后混入作品标题的情况。点击演员可查看全部候选、作品数、头像与相似原因；支持全选、取消全选、逐项选择，并可修改合并后的规范名。提交前逐组确认，只合并选中的身份，来源身份冲突的候选单独复核。

可勾选演员卡片旁的复选框，选择多个建议组分别自动合并，各组保留自己的演员身份。「忽略选中的组」忽略这些组的全部候选，包括来源冲突项；也可忽略单条候选，再从「显示已忽略的演员建议」恢复。忽略项不参加批量自动合并。

手机播放器在折叠、展开及影院视图保留独立全屏按钮，优先使用浏览器原生全屏或 iOS 视频全屏；不可用时填满浏览器窗口。关注页「刷新全部」等待普通来源和 RSS 检查都结束才报告合计结果。

时间轴设置可选择重新生成全部，或只补缺失及间隔更长的缩略图；例如选择 10 秒时保留已有 5 秒图，更新 30 秒图。确认删除只清理时间轴产物并停止生成，保留媒体和作品封面。StashDB「重新同步作品」只请求已有场景绑定，补空字段和缺图，保留已有演员、详情及图片，并添加尚缺的场景标签；常规场景匹配也同步标签。

StashDB 场景标签同时写入作品展示和规范标签关系，可在全局标签页检索，并参与馆藏及观看口味证据。更新时迁移 `0051` 自动补齐已同步标签的规范关系，无需再次查询 StashDB；用户标签和来源归属保留。口味馆藏标签计数包含无预览图和竖屏视频，Peach 观看分数仍依据观看及反馈。

合并保留作品最多的实体标识，采用选定规范名，迁移作品关系、别名、来源引用、收藏及资料，并保留原名搜索。优先采用选定演员的头像，其他头像原件保留。每次操作在账本目录保存 SQLite 备份及合并记录。演员合并建议数量计入数据管理的人工复核总数。

「自动合并全部」覆盖整库高置信度的姓名包含、共同姓和名及已登记别名，跳过模糊拼写和来源身份冲突；候选彼此存在来源冲突时也跳过。执行前确认数量，并在数据库目录的 `actor-merge-history/` 保留完整 SQLite 备份、全部演员头像及本批差异；该目录不参与普通账本备份清退。批次历史中的「撤销演员合并」只恢复本批改动，保留无关播放历史；有关演员资料、关系或图片已被另行修改时拒绝撤销。批次历史随数据卷持久保存，适用于此按钮创建的批次。「隐藏仅含来源身份冲突的建议」按浏览器记忆，只影响列表显示。

作品详情的图标栏提供编辑与重新匹配入口。编辑可保存标题、原始标题、番号、发行日期、厂牌、系列和演员名单，并分别上传封面与缩略图。演员按完整名称逐行填写，也可用逗号或分号分隔；手工名单（包括空名单）受来源归属保护。图片只覆盖本作品的显示，不影响共用番号的其他文件。

作品重新匹配只运行所选作品的资料任务，沿用已配置来源、采集规则、置信度及复核队列。演员与厂牌标题旁的重新匹配按钮使用 StashDB 同步当前实体，保留手工演员资料；演员编辑按钮位于同一图标栏。

## StashDB 指纹与候选复核

个人评分按 0–100 保存，缩略图与详情统一除以 20 显示为星级。详情评分选择器支持半星，例如 3.5 星保存为 70；选择未评分清除评分，整星按钮保留快捷设置与再次点击撤销。

演员与厂牌的名册卡片和资料页显示作品平均星级、已评分视频数、喜欢与不喜欢数量。均值只纳入有评分的有效视频，不计未评分、图片、回收站或已消失文件；重复来源关系只计一次。厂牌包含旗下子厂牌的视频，未评分视频仍可计入喜欢或不喜欢数量；没有评分时均值显示为空。

视频卡片在右上角显示星级评分，左上角显示观看标记，左下角显示喜欢标记，来源位置位于右下角；紧凑列表缩略图只保留观看标记和评分。鼠标悬停时这些标记隐藏。进度条与播放器共用当前浏览器的续播位置，后备使用已保存的离开位置，不使用累计观看时长。

多选作品可批量更改厂牌或追加演员；厂牌可选择已有名称或手工输入，演员追加保留原有出演者并标记为手工归属。StashDB 人工复核可按最近入库天数重新匹配，默认 7 天，按首次入库时间选定作品后固定任务范围，不发现文件。

Following 的 debrid 下载图标使用界面点击音效，下载浮层显示各项及合计传输速度。完成的服务器下载和已交给浏览器的下载显示绿色回执；浏览器回执表示已发起下载，页面无法确认浏览器保存结果。SABnzbd／NZBGet 发送回执跨页面保留，按钮在重新进入页面时可再次发送。

复核分类显示完整待办数量，打开最多 200 条的候选列表不改变分类计数。完整的厂牌与日期查询已有候选时，按该范围判定匹配；复核页显示该次搜索使用的阈值，以及搜索或自动应用失败的具体错误，便于识别旧结果和重试。

演员、厂牌与作品查询按来源计数读取分页，每个查询最多 20 页；达到上限或来源重复返回同页时保留人工复核。完整的日期与演员查询已有候选时，按该范围判定。视频直接父目录精确命中 StashDB 演员名或别名时，作为演员线索参与搜索和评分；普通目录名不创建演员。匹配成功后仍按出演者纠正设置及手工字段保护写入演员。

StashDB 来源可启用本地文件 OSHASH 指纹查询，只读取首尾各 64 KiB，不生成视频感知指纹 PHASH，也不提交媒体或指纹。时长同时比对场景和未被举报的指纹记录。自动匹配使用已保存的分数阈值，最高分达到阈值即可应用；同分、厂牌／日期冲突及不完整结果保留人工复核。分数是线索加权值，不是统计概率：厂牌、完整演员重合各占 30%，标题相似度最多 30%，时长占 5%，总分封顶 100%。日期完全相同占 30%，相差 1 至 14 天按距离线性递减至 10%，不算日期冲突；超过 14 天才作为冲突。查询覆盖前后各 14 天，比较厂牌名、别名和上级厂牌时忽略空格、句点等标点，并识别末尾「: The Series」修饰。精确 OSHASH 匹配为 100%，冲突仍需复核。

人工复核的「重新匹配待复核的 StashDB 项目」重查完整 StashDB 待复核队列，使用已保存设置并绕过已失败／仅新增的跳过条件；启动时冻结作品范围，不受页面显示数量限制。作品顶部「手动匹配 StashDB」打开候选弹层，可预览得分、复核原因及应用选定结果。

人工复核的「快速 StashDB 匹配」使用完整待复核队列的已保存分数，阈值可在 0 至 100 之间单次指定，不修改来源配置中的常规阈值。只为达标且无同分、冲突、截断的最高候选拉取详情并按图片及演员纠正设置应用，不重新搜索、计算指纹或扫描文件；本地记录已变化时保留复核。任务沿用进度、停止及恢复，并保存本次阈值与范围。

## NZB 与 SABnzbd

NZB 成功发送到 SABnzbd 或 NZBGet 后，按钮旁显示绿色对勾和已发送状态；当前浏览器保留最近一万条发送回执，刷新或翻页后仍可辨认。回执表示下载器已接收任务，实际下载进度在下载器中查看。

NZB 条目在下载按钮前显示 RSS 提供的大小与发布组；缺少可读大小时使用附件字节数换算。已保存条目在订阅刷新后补充这些信息。

Following 的 NZB 条目区分详情页与下载链接；DrunkenSlug 条目按发布 ID 显示缩略图，保留订阅中的原始 NZB 下载地址。Peach 配置 → 下载渠道 → SABnzbd 可填写服务器地址、完整 API 密钥与分类，保存后测试连接。Docker 中须填写 Peach 容器可访问的地址；点击条目旁的「发送到 SABnzbd」将 NZB 加入 SABnzbd 队列，文件写入 SABnzbd 自己配置的目录。

SABconnect++ 使用浏览器中独立保存的 SABnzbd 配置；右键点击「下载 NZB」，使用扩展的发送动作。Peach 提供普通下载链接，不会自动安装扩展或向扩展传递 API 密钥。Newznab／DrunkenSlug 负责提供索引和 RSS，SABnzbd 负责下载。

下载渠道也支持 NZBGet：填写服务器地址、用户名、密码和分类，保存并测试连接后，NZB 条目显示「发送到 NZBGet」。空密码保留已存密码，「移除密码」撤销连接；文件写入 NZBGet 自己配置的下载目录。服务器地址可使用容器服务名与端口，也可填写含反向代理前缀的地址，Peach 自动补齐 `/jsonrpc`。

## 刷新关注与按忽略词重新匹配

Following 页的「刷新全部」同时检查关注来源与所有 RSS，旁边的上次更新时间来自已保存的来源检查记录。手机播放器的紧凑控制栏直接显示全屏按钮，触屏点击会显示控制栏，同侧双击仍使用小步跳转。

「媒体库与入库 → 文件名自动匹配」可逐行填写要忽略的字符、词或短语；匹配不区分大小写，不改动真实文件名。「重新匹配受影响的文件名」保存设置后，仅重建文件名含任一忽略词的已有影片的演员／厂牌自动归属，保留手工归属。

StashDB 的忽略词旁提供独立的重新匹配动作：仅对文件名含忽略词的影片重新检索，包括已有匹配与先前失败项，不受「仅新增」与「跳过失败」限制；图片与演员归属选项照常生效。关闭作品图片时仍只匹配演员与厂牌，不搜索作品。两种动作都不发现文件、不生成预览，进度与停止沿用数据管理中的统一任务。
