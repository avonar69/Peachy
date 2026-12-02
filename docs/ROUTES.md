# 页面路由

`/favorites` 为独立收藏页，演员与厂牌分别按最近收藏在前展示，横排支持滚轮和触摸，演员头像为 80px 圆形。收藏资料沿用已有追加顺序，在本页反向显示。作品读取 `/api/items?state=orgasm&sort=o&dir=desc`，只列有效视频且记录次数大于零，沿用馆藏分页；列表高潮计数列读取 `o_count`，排序键为 `o`。侧栏收藏入口首次迁移加入，之后显隐选择由已保存的顺序决定。

演员资料浮层偏好 `actorPopup` 存于浏览器，在「浏览与播放」设置；普通演员导航可打开同源内嵌资料页，父页面不换地址、不卸载。修饰键、中键、外部链接及内嵌页面自己的导航保留原行为。

口味接口的 `window` 支持 `24h`、`7d`、`30d`、`90d`、`180d`、`365d` 和 `all`。评分榜提供 `weighted_stars` 作为排序依据，`average_stars` 和 `rated_count` 保留实际统计值；时间范围由浏览器记忆。

馆藏及资料页的作品卡片使用与列表相同的排序下拉框与方向按钮，名称、时长、体积、入库时间、发行时间、评分、高潮计数、观看次数及观看时间由同一词表提供；默认顺序恢复随机排序。卡片署名与列表演员姓名使用实体资料链接，普通点击沿用应用内导航，多选模式保留作品选择操作。

目录规则的 `actors_from_subfolders` 为布尔值，默认 false，启用时须同时启用 `recursive`。保存和新文件继承均按视频直接所在的子目录名称建立演员关系；规则根目录直属视频和非视频不参与此项关联。关系使用目录规则来源，编辑或移除规则时可统一撤回，其他来源的出演关系保留。目录设置打开前重新读取已保存规则与修订号；新规则的页面默认 `future=true`，已保存值保持原值。

`GET /api/entity` 与 `GET /api/index?kind=performers|studios` 的实体行包含 `scene_feedback`：`average_stars` 为有效已评分视频的平均星级（没有评分时为 null），`rated_count` 为评分视频数，`thumbs_up` 为本地喜欢数量，`thumbs_down` 为不喜欢数量。按视频 ID 去除重复关系，排除图片与非有效文件；厂牌范围包含子厂牌。详情评分、喜欢或不喜欢操作及其撤销会刷新资料页与名册查询。

`POST /api/batch` 支持 `operation=studio|actor`，`name` 为非空且最多 200 字符的名称。厂牌更新与演员追加均使用手工归属；演员追加保留已有规范出演关系，事务失败整批回滚。`GET /api/items` 返回 `liked`，供卡片喜欢标记使用。

`POST /api/library-processing` 的 `stage=stashdb_recent` 接受 `recent_days`（整数 1–36500，默认 7），按 `first_seen` 选定有效视频并固定 `asset_ids`，恢复时沿用该范围。下载任务状态增加 `bytes_per_second`，只对传输中的任务展示和合计。

`POST /api/library-processing` 的 `stage=stashdb_quick` 接受整数 `quick_threshold`（0–100），从完整待复核队列冻结达标候选的作品范围，不受页面显示上限影响。任务只读取已有候选分数，跳过同分、冲突、截断及本地证据已变化的记录；只请求入选作品详情和已启用的图片，不搜索或重新计算分数。阈值保存在任务状态和恢复请求中，不写入 StashDB 来源设置；沿用原有进度、取消、恢复和字段归属保护。没有符合条件的记录时返回错误，不扩大到全库。

扫描终态的 `discovered_asset_ids` 保存新增资产 ID。扫描后启动的 `/api/thumbnail-jobs` 请求携带 `asset_ids`，只查询该范围内本地、有效且时长足够的视频；活动定向任务追加新 ID 并写入恢复断点。显式生成未传 `asset_ids` 时保留全库语义。相同或更密的时间轴沿用既有跳过判据。

StashDB 分类计数始终读取 `/api/review` 的完整计数，不使用已加载候选列表的长度覆盖。候选记录的可选 `apply_error`、`search_error` 保存自动应用或搜索阶段的错误，供复核页展示；`search_policy.minimum_confidence` 展示该次搜索使用的阈值。得分达到阈值与应用成功分别记录。日期和厂牌或日期和演员的完整查询已有候选时，直接在该范围内判定，不执行跨日期的宽泛回退；该查询或身份查询确实截断时仍保留复核。查询按来源计数分页，每查询最多 20 页。

候选 `hints.folder_actor` 是清洗后的直接父目录名；`folder_actor_verified=true` 表示精确命中来源演员名或别名。该演员出现在候选作品中时提供完整演员线索分，不被文件名内无法验证的演员片段稀释。目录名不单独创建出演关系，匹配应用继续遵守演员纠正开关与手工字段保护。`matching_version=5` 标识此搜索策略。日期查询覆盖前后各 14 天，准确日期保留 30% 权重，窗口内线性递减到 10%；候选原因区分准确日期与 14 天内接近日期。

StashDB 设置接受布尔值 `fingerprint_matching`（默认关闭），为本地文件启用 OSHASH 查询。候选预览返回 `review_reasons`，解释阈值、同分、资料冲突及不完整结果。`POST /api/library-processing` 的 `stage=stashdb_review` 未指定 `asset_ids` 时在服务端选定完整待复核队列；显式 `asset_ids` 可缩小范围。启动时冻结作品范围并使用当前设置，沿用进度、取消与断点，绕过失败缓存及仅新增限制。复核 API 的数量限制只截取有效候选，不把无结果记录计入显示上限。作品顶部手动匹配弹层复用 `POST /api/configuration/stashdb/preview` 和 `/apply`，应用后刷新当前作品。

StashDB 场景标签写入 `asset_tag` 并经 `upsert_asset_entity(kind='tag',role='tag')` 同步规范关系。`GET /api/index?kind=tags`、标签资料页及口味证据均读取这些关系；迁移 `0051` 回填已有 `auto:stashdb-tags` 投影，并刷新受影响作品的搜索索引。口味标签库存计数不要求预览图或横屏，观看分数保留原有行为门槛。

`GET /api/actor-merge?mode=ignore_groups&actor_ids=…` 返回所选组全部候选的数量与冻结令牌，包括来源冲突和模糊匹配。`POST /api/actor-merge` 的 `action=ignore_groups` 要求明确的 `group_ids`、`expected` 令牌与 `confirmed=true`，在同一事务内忽略这些组的全部当前候选。资料或组成员变化时拒绝；不执行实体合并，逐项恢复沿用已忽略列表。

演员建议接受 `include_ignored=1` 显示已忽略关系；`POST /api/actor-merge` 的 `action=ignore|unignore` 使用 `actor_id`、`merge_ids` 和所涉演员 `expected` 证据令牌，决定存于 `review_decision`，绑定演员标识及规范名。自动计划接受逗号分隔的 `actor_ids`，提交时以 `group_ids` 冻结同一组选取，各组独立合并并共用批次备份和撤销。

`POST /api/follow/check` 的 `include_rss=true` 使后台任务在普通来源后同步等待启用的 RSS 来源检查，终态合计两类结果。`POST /api/thumbnail-jobs` 的 `regeneration=all|upgrade` 分别覆盖全部时间轴图或仅缺失、损坏及间隔更长的图；默认 `upgrade`。`action=delete_all` 要求 `confirmed=true`，关闭生成并等待工作者退出，只清理时间轴目录内数字分桶下的数字作品目录。

`POST /api/library-processing` 的 `stage=stashdb_scenes` 只按已有匹配记录中的场景 ID 补空资料与标签，复用限流及 `resynced_scenes` 停点，不做文件发现或场景搜索。普通匹配也追加 `auto:stashdb-tags` 归属的场景标签，已有同名标签归属保留。

`GET /api/actor-merge` 返回演员合并建议组，支持 `query` 与 `offset`，每页 20 组。`actor_id` 返回该组完整候选、作品数、别名、头像标记、相似原因、来源冲突与各演员证据令牌。姓名包含、共同姓和名、已登记别名及有界的相似名比较只生成建议，不确认身份。`GET /api/review?counts=1` 的 `actor_merge` 计入同一队列。

`POST /api/actor-merge` 接受 `actor_id`、明确的 `merge_ids`、可选规范名 `name`、各所选演员的 `expected` 令牌及 `confirmed=true`。空选择、混入当前建议以外的身份、资料变化、规范名冲突和来源身份冲突均拒绝。操作复用实体合并事务，先备份 SQLite 并保存复核记录，再迁移所选身份；仅保留作品数最多的实体标识，采用用户选定名称。图片换装与事务失败同步恢复，既有外键问题之外不得新增悬空引用。写入沿用标准鉴权与只读端限制。

`GET /api/actor-merge?hide_conflicts=1` 在搜索与分页前排除仅含来源冲突候选的组。`mode=automatic` 返回整库高置信度计划的 `groups`、待并入 `actors` 数和 `token`；`mode=history` 返回可撤销批次的标识、时间与数量。`POST /api/actor-merge` 的 `action=automatic` 接受 `expected` 计划令牌及 `confirmed=true`，在单一事务中应用冻结的非冲突组。`action=undo` 接受 `batch_id` 及 `confirmed=true`，校验各改动终态、演员证据和头像后恢复行差异；遇到后续冲突修改拒绝并回滚。完整备份、头像和撤销差异存于数据库旁 `actor-merge-history/`，撤销前另备份当前库；不替换正在服务的数据库文件。

`GET /api/scene-metadata?id=` 返回原始作品字段、完整演员名单与 `mutation_revision`。`POST /api/scene-metadata` 接受 `id`、`expected_revision`、`values` 和可选的 `performers` 数组；空数组表示手工清空演员。可选 `cover`、`thumbnail` 为最多 6 MB 的单张图片的 Base64 数据，解码后最多 2400 万像素，按作品保存独立封面键。写入经字段归属、乐观并发及标准鉴权／只读门槛。

资料编辑窗口通过 `POST /api/metadata-job` 提交 `kind`（`scene`、`folder`、`batch`）及原写入契约的 `payload`。服务端为每次提交保存固定选择集并返回独立 `job_id`，按提交顺序串行应用资料，最多容纳 100 项等待任务。`GET /api/metadata-job?job_id=` 返回该项状态、完成数、总数、排队位置及终态结果；不带 `job_id` 返回 `jobs` 清单。等待状态为 `queued`，一项失败后继续后续编辑。浏览器按任务身份分别保存通知观察记录，刷新后逐项恢复查询。队列随服务进程运行，关停时取消等待项并等待当前项收工。批量厂牌和演员每批处理 200 项，失败保留已完成数，任务浮层提供重试。目录规则的 `assignments` 接受 `studio`、`series` 和 `performers`，与目录用途一起预览、撤回及继承。`GET /api/folders/selection?folder=` 返回目录内全部在库视频 ID，`folder_recursive=0` 限定当前层，不受作品分页限制。

`POST /api/rematch-metadata` 接受 `kind=scene|performer|studio` 与 `id`。作品启动 `stage=rematch` 的定向资料任务，要求明确的 `asset_ids`，不发现新文件或生成视频预览；沿用任务状态、暂停、恢复、停止与复核入口，重查已配置来源且保留手工字段。演员与厂牌只请求当前 StashDB 身份，不查询作品。手工演员列表的归属保存在 `field_owners.performers`，自动资料、文件名及 StashDB 匹配均尊重该归属。

`GET /api/stream-plan?probe_only=true` 只返回 `probe` 中的容器 MIME、完整编码组合、尺寸、帧率、码率及时间戳修复标记，不生成媒体。客户端随后通过 `native_play=true|false` 报告原片能力；不传该字段时保持已有判据。`/stream` 使用相同标记并返回原容器 MIME，HLS 的 `convert=true` 将已选择的转换决定传给播放列表与分片，避免浏览器拒绝原片后收到未经转换的分片。

浏览器本机偏好 `onDemandSeekPreviews` 默认关闭，只控制非计费本地影片的按需时间轴画面。独立预览复用 `/api/stream-plan?probe_only=true`、`/stream?native_play=true&preview=true` 与会话取消端点；不新增服务器抽帧、保存图片或触发采集的写接口。

`/api/thumbnail-jobs` 支持 `mode=custom` 与整数 `interval_seconds`（1–3600），读接口返回有效间隔；恢复请求保存自定义间隔。`action=set_acceleration` 接受 `acceleration=cpu|cuda|vulkan`，保存偏好而不启动任务。

`GET/POST /api/configuration/transcode-cache` 读取及保存 `folder`、`max_gb`（1–1024，默认 10），返回 `used_bytes`、`active_folder` 与 `restart_required`。写入要求鉴权、配置页访问权限、同源与非只读部署；目录更改重启生效，限额立即应用于共用缓存预算。

`/api/stream-plan` 与 `/stream` 接受布尔 `native_av1`，代表浏览器报告可解 AV1 MP4；服务端仍检查源文件编码、音频及像素格式。计划的 `playback` 返回方式、源／输出编码和判据。`/stream?preview=true` 对必须转换的片源返回 415，不为悬停生成整片文件。

独立缩略图任务的 `GET /api/thumbnail-jobs` 返回 `speed_mode`（默认 `low`）与 `speed_modes`。`POST` 接受 `action=set_speed`、`speed_mode=low|standard|high`，只保存速度，不启动、停止或重新采集影片；运行中的工作者在后续抽帧停点刷新偏好。速度文件与扫描控制分离，密度仍由 `mode` 控制。数据管理卡片只在 `status=running` 时显示。

`GET /api/thumbnail-jobs` 返回独立时间轴采集任务的状态、影片计数以及 `current_frame`、`current_frames` 当前影片抽帧进度。运行时通过共享任务浮层及数据管理卡片显示；同一查询快照在运行期间每两秒更新，空闲期间每五秒发现自动启动的工作者。`POST /api/thumbnail-jobs` 提交 `mode=off` 停止该工作者与其 FFmpeg 子进程，保留已完成图片和原媒体。写操作沿用鉴权、同源与只读检查。

「浏览与播放」的 `betaFastVideo`、`betaFastUI` 是当前浏览器的默认关闭偏好。普通本地 `GET/HEAD /stream` 可携带 `beta_fast=true` 请求五分钟私有缓存，仍要求鉴权并保持 Range；其他响应策略不变。客户端只为非计费本地片源附加此参数。实验行为及验证范围见[实验性能选项](PERFORMANCE.md)。

`/follow` 的「全部」在无创作者、来源、题材、标签或时长筛选的视频视图中展示 RSS 更新，复用 RSS 图片、预览、下载入口及分页；`/api/follow` 返回 `rss_count` 供总数展示。RSS 配置仍在 `/subscriptions?tab=rss`。

`POST /api/rss/source` 的 `action=schedule` 接受来源 `id`、布尔 `enabled` 与整数 `interval_minutes`，范围 15–10080 分钟。读接口返回每个来源的开关、间隔与下次检查时间，默认自动开启、360 分钟；手工检查包含关闭自动更新的来源。

RSS 条目中的 `images.main` 是主缩略图，`images.previews` 是带独立 `src` 与 `href` 的预览数组。`POST /api/rss/source` 的 `action=filter` 接收来源 `id` 和布尔 `hide_unsupported`，读取来源时返回该偏好；筛选只影响显示，准备下载仍使用原始 `link_index`。

`/subscriptions?tab=rss` 展示 RSS 下载订阅与新条目，`/settings/downloads` 配置 AllDebrid 和 Real-Debrid。`GET /api/rss` 分页返回条目、来源和本机任务；`POST /api/rss/{source,check,resolve,download,cancel}` 分别管理来源、更新列表、准备链接、目录下载和取消。链接准备只接受已保存的 RSS 条目与链接序号。渠道配置通过 `GET /api/configuration/debrid` 和 `POST /api/configuration/debrid/{provider}/{settings,check}`，不返回密钥。全部接口要求登录，写操作检查同源与只读状态，渠道配置沿用配置页访问边界。

渠道设置读写整数 `max_concurrent_downloads`（每个渠道默认 3，范围 1–10），限制服务端同时传输的文件数。`POST /api/rss/resolve` 可传布尔 `auto_download` 保存下载意图，单文件链接就绪后自动进入目录下载队列；多文件结果保留文件选择。准备链接使用独立单槽，等待中的传输在空位出现时继续。浏览器下载不受服务端并发设置控制。

`GET /api/rss` 接收 `offset` 与 `limit`，每页默认 20，接口将数量限制在 1–100。下载快照以 `parent_id`、`file_index` 与文件的 `download_id` 关联链接准备和传输，完整保留结束状态。`POST /api/rss/clear-finished` 将已结束且没有待办导入的下载标为 `dismissed`；文件、历史凭据和重试依据保留，写者与同源门槛适用。

列表使用一层路径，详情使用两层路径。查询参数表达筛选、排序与播放上下文；名称只用于展示和检索。

## 详情对象

| 对象 | 规范地址 | 身份 |
| --- | --- | --- |
| 资产 | `/assets/:id` | ledger 中的一条媒体记录；不同文件版本有各自 ID |
| 作品 | `/works/:code` | 规范番号；一个作品可对应多个馆藏资产 |
| 关注条目 | `/posts/:id` | 关注来源的一条帖子，包含视频或图片 |
| 艺人 | `/performers/:id` | `performer` 实体，含女优等艺人 |
| 厂牌、片商 | `/studios/:id` | `studio` 实体；资料按厂牌与上级片商关系展示 |
| 创作者 | `/creators/:id` | `creator` 实体，含 FC2 卖家与动画作者 |
| 事务所 | `/agencies/:id` | `agency` 实体 |
| 系列 | `/series/:id` | `series` 实体 |
| 本地标签 | `/tags/:id` | `tag` 实体；聚合相关资产与图片 |

数字 ID 不包含名字。实体改名沿用同一地址；合并 ID 跳到最终身份。来源中的人物或厂牌没有本地身份时只显示名称。

作品路径的番号使用规范形式，例如 `/works/ABP-968`。资产和帖子使用正整数 ID。不存在或种类不匹配的实体 ID 返回 404。

## 浏览入口

| 地址 | 用途 |
| --- | --- |
| `/` | 全部馆藏，含本地硬盘与已挂载网盘；新作行使用作品详情地址 |
| `/?browse=folders` | 按原目录浏览；`folder` 指定目录，`folder_recursive=0` 只看当前层 |
| `/?jav=1` | JAV 馆藏 |
| `/jav?tab=discover` | JAV 探索；`scope=library` 看馆藏，`scope=external` 看外部发现 |
| `/jav?tab=wants` | 想要的作品 |
| `/follow` | 关注更新；作者、来源、标签和观看状态使用查询参数 |
| `/wall` | 视频播放墙 |
| `/immerse` | 沉浸浏览；`id` 指定起始资产 |
| `/performers` | 艺人名册；动画作者通过 `category=animation` 浏览 |
| `/studios` | 厂牌、片商名册 |
| `/creators` | FC2 卖家名册；资料对象属于创作者 |
| `/agencies` | 事务所名册 |
| `/tags` | 本地或在线标签；在线标签通过关注页筛选 |
| `/playlists` | 播放列表 |
| `/unseen` | 没看过 |
| `/watch-later` | 稍后看 |
| `/flagged` | 已标记 |
| `/junk-files` | 垃圾文件 |
| `/trash` | 回收站 |

探索页将搜索词 `q`、标签 `tag`、排序 `sort`、方向 `dir` 与范围 `scope` 保存在地址中。点开详情和退出沿用原列表、滚动与筛选状态。

系列资料可直达；没有独立系列索引页面。

## 播放上下文

| 地址示例 | 上下文 |
| --- | --- |
| `/assets/30741?playlist=7` | 播放列表 7 |
| `/assets/30741?mix=30740` | 以资产 30740 为起点的 Mix |
| `/assets/30741?parts=30740` | 资产 30740 所在分卷组 |
| `/assets/30741?editions=30740` | 资产 30740 所在版本组 |

路径始终标识当前资产。换条更新 ID，队列键标识来源。复制播放地址时保留当前时间与队列上下文。

## 设置与管理

| 地址 | 用途 |
| --- | --- |
| `/settings`、`/settings/appearance` | 外观与导航 |
| `/settings/playback` | 浏览与播放 |
| `/settings/jav` | JAV 与新作 |
| `/settings/search` | 搜索与推荐 |
| `/settings/content` | 内容显示 |
| `/settings/library` | 媒体库与入库 |
| `/settings/subscriptions` | 来源与订阅参数 |
| `/settings/downloads` | 下载渠道 |
| `/settings/network` | 网络与访问 |
| `/settings/maintenance` | 应用与维护 |
| `/settings/diagnostics` | 系统诊断：系统检查、库健康与来源会话 |
| `/subscriptions` | 关注管理：关注列表、添加关注、JAV 订阅源 |
| `/sources` | 来源和凭证：采集来源、访问方式与凭据状态 |
| `/tasks` | 任务中心与云下载进度 |
| `/stats` | 侧栏统计：全馆藏演员特征与场景标签、最近看过与最多播放 |
| `/taste` | 侧栏口味：内部观看、评分与偏好画像 |
| `/review` | 人工复核 |
| `/data-cleanup` | 数据管理 |
| `/duplicates` | 重复文件 |
| `/quality-goals` | 高清版目标 |
| `/login` | 登录 |

设置分区可直接打开、刷新和用浏览器前进后退。偏好面板从当前页面打开时保留背景；配置分区复用配置页及其权限检查。配置分类导航停在搜索栏下方，切换分类时显示所选分区的开头。

## 兼容地址与服务接口

| 兼容地址 | 规范去处 |
| --- | --- |
| `/item/:id` | `/assets/:id` |
| `/jav/movie/:code` | `/works/:code` |
| `/follow/item/:id` | `/posts/:id` |
| `/mix/:seed/:item`、`/parts/:seed/:item`、`/editions/:seed/:item` | `/assets/:item` 加相应队列参数 |
| `/playlists/:playlist/:item` | `/assets/:item?playlist=:playlist` |
| 实体的姓名、别名路径 | 对应数字 ID 地址 |
| `/activity` | `/tasks` |
| `/scraping` | `/sources` |
| `/follow-manage` | `/subscriptions` |
| `/configuration` | `/settings/library` |
| `/diagnostics` | `/settings/diagnostics` |
| `/resource-sync` | `/data-cleanup#resource-sync` |

兼容跳转保留查询参数；后退前进的背景信息留在历史条目中。索引尾斜杠跳到无尾斜杠路径。

`/api/*`、`/stream`、`/follow-stream`、封面、图片及其他媒体端点使用各自的服务契约。实体只读接口 `/api/entity`、`/api/photos` 支持 `kind` 加 `id`，也接受 `kind` 加 `name`。鉴权与本机写入权限由服务端检查。

启用接口文档时，`/docs`、`/docs/oauth2-redirect` 和 `/openapi.json` 是服务文档入口；首次运行表单由未配置状态下的首页展示。

### 演员资料与实体同步

`POST /api/actor-details` 接受 `entity_id` 与 `values`，返回保存后的 `actor_details`；`GET /api/entity` 在演员响应中提供同一资料。字段值为空字符串表示手工留空，`null` 表示使用来源值。写入沿用鉴权、同源与只读端门槛。

`POST /api/actor-details/selected` 接受 1–2000 个不重复的 `entity_ids` 与非空 `values`，整批事务保存所选字段；任一演员或字段无效则全部回滚，不接受共享 `stashdb_url`。演员表单预期校验返回 HTTP 400、`error=actor details invalid` 与可展示的 `message`。

StashDB 演员地址重复绑定时，资料保存响应同时提供 `conflicting_actor: {id, name}`。页面据此预览当前演员与既有演员，不从错误文案解析身份；确认合并沿用所选演员合并接口、备份、来源冲突与证据令牌保护。

`GET /api/actor-merge?mode=selected&actor_ids=…` 返回 2–2000 个明确所选演员的资料、证据令牌与来源冲突。`POST /api/actor-merge` 的 `action=selected` 接受同一所选范围、保留名称、`expected` 与 `confirmed=true`，不要求姓名相似建议命中；身份冲突、过期资料、名称占用、备份与事务校验沿用人工建议合并的门槛。

`POST /api/library-processing` 的 `stashdb_actors` 与 `stashdb_studios` 阶段只同步当前演员或厂牌，沿用任务状态查询、暂停、恢复与停止接口；不扫描媒体或查询作品。

`POST /api/library-processing` 未提供 `stage` 时使用 `find_new`：目录发现完成后，将本趟新增视频标识固定为处理范围，后续本地资料、探测、预览、候选结算、StashDB 和后继任务均沿用该范围；新增集合为空时直接完成。显式 `stage=all` 处理全库，其他阶段与定向重试保留各自范围。扫描断点持久保存起始资产标识水位，续跑沿用该水位，同秒发起的独立扫描互不混入新增集合。

`POST /api/rss/source` 的 `retention` 动作接收来源 `id`、`count` 与 `unit`（`days`／`months`／`years`）；`count=null` 表示永久保存，整数限制为 1 天至 100 年。`GET /api/rss` 的来源返回 `rss_retention_count` 和 `rss_retention_unit`，条目及关注总数均排除已合并或已到期内容。稳定身份映射保留以阻止重复或到期条目重新出现。

`GET /api/rss/jobs` 返回已鉴权的 debrid 任务、无密钥的渠道配置及只读状态，供常驻下载浮层观察。下载渠道设置支持布尔 `auto_import`；启用须配置媒体根内的下载目录。下载任务返回独立 `import_state`、`import_error` 和可选 `imported_asset_id`。`POST /api/rss/import` 接收完成下载的 `id` 以重试定向导入；已有取消接口同时支持取消待办导入。所有写操作沿用同源、鉴权及写者门槛。

## 演员性别筛选契约

`/api/index?kind=performers` 与 `/api/tops` 接受 `genders`，用逗号分隔 StashDB 性别枚举或 `UNKNOWN`。省略或 `all` 表示全部，`none` 表示不选演员；过滤先于分页与随机抽样，厂牌不受影响。值来自演员手工覆盖或 StashDB 来源快照，不从名字或图片推断。浏览器偏好保存在 `peach.actor-genders.v1`，跨页面与重新打开浏览器沿用。

## 目录重扫与 RSS 来源选择

配置接口的 `media_sources` 每行包含 `scan_updates`（默认 `true`）和 `scan_hours`（整数 0–8760，默认 0）。设置文件分别保存到 `[media.scan_updates]` 与 `[media.scan_hours]`；0 关闭自动扫描。嵌套目录须使用相同来源和一致的账本路径映射。发现过程跳过所有独立子目录，再按各自开关分别处理，不删除已有馆藏。

统一处理任务可传 `scan_roots` 限定已配置根；该范围进入恢复记录。自动重扫复用统一任务的 `find_new` 阶段，写者每 15 分钟检查到期目录，忙态下等待；成功发现后更新 `state/media-folder-scans.json`，初次启用从首次检查起计时。

`GET /api/rss` 接受逗号分隔的 `sources` 来源 ID，省略表示全部，`none` 表示空选择。条目与总数先筛选再分页，来源清单仍完整返回以便改选；无效值返回 400。浏览器选择保存于 `peach.rss-selected-feeds.v1`，不写入账本。

## NZB 下载交接

`GET /api/configuration/sabnzbd` 返回服务器地址、分类、密钥存在性与可写状态，绝不返回密钥；`POST /api/configuration/sabnzbd/settings` 保存本机配置，空密钥保留已存密钥，`remove_key=true` 撤销密钥；`POST /api/configuration/sabnzbd/check` 执行只读队列查询验证认证。这些配置接口沿用登录、本机配置与只读副本限制。

`GET /api/rss` 的 `sabnzbd.configured` 控制发送按钮。`POST /api/rss/sabnzbd` 接受 `entry_id`、`link_index`，从已存 RSS 条目取得 NZB 地址，拒绝非 NZB，成功返回 SABnzbd 队列身份。只读副本禁止入队；debrid 解析不接受 NZB。条目的 `link` 用于详情页，`links` 中的 `kind=nzb` 保留原始下载地址，主图与预览沿用 `images` 契约。

NZBGet 使用相同访问边界：`GET /api/configuration/nzbget` 返回地址、用户名、分类与凭据存在性，不返回密码；`POST /api/configuration/nzbget/settings` 接受 `url`、`username`、`password`、`category`，空密码保留已存值，`remove_key=true` 撤销密码；`POST /api/configuration/nzbget/check` 通过 Basic Auth 执行 JSON-RPC `version`。`POST /api/rss/nzbget` 接受已存条目与链接索引，通过 `append` 入队，返回正数 NZBID；失败和零身份不显示成功。RSS 快照的 `nzbget.configured` 控制发送按钮。

## 忽略词定向匹配

`POST /api/configuration/filename-matching` 在 `actors`、`studios` 外接受可选的 `ignore_terms`，每行一个字面字符、词或短语，最多 64 项／2000 字符。省略时保留已保存值；配置读接口的 `filename_matching` 返回有效值，扫描与推送入库使用同一清洗规则。

`POST /api/library-processing` 支持 `stage=filename_ignored|stashdb_ignored`。服务端从已保存忽略词中选出文件名命中的未回收视频，并将影片 ID 固定到任务与恢复记录；不会按目录名称扩大范围。空忽略词、没有命中、缺少凭据、未启用文件名匹配或已有活动任务均返回错误，不能退化成全库扫描。两阶段分别只执行文件名归属与 StashDB 匹配，保留普通任务的停止／恢复及数据管理入口。StashDB 显式重匹配不要求开启自动采集，仍跳过已成功同步的演员与厂牌。

Following 的「刷新全部」同时调用既有 `/api/follow/check` 与 `/api/rss/check`。上次更新时间使用关注来源的 `last_checked_at` 与 RSS 的 `last_fetched_at`，不把点击时间写成抓取结果。
