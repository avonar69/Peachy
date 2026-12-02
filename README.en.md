<p align="center">
  <img src="resources/peach-logo.png" alt="Peach" width="96">
</p>

<h1 align="center">Peachy</h1>

<p align="center"><a href="README.md#english">English</a> · <a href="README.md#简体中文">简体中文</a></p>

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

Download from [Peachy Releases](https://github.com/avonar69/Peachy/releases). These custom features are maintained by this fork and are not a claim that upstream Peach has merged them. See the installation and Docker instructions below, or [中文说明](README.md#简体中文).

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
