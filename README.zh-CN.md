# FC 27 周更与大版本复盘

[English](README.md) · [技能入口](skills/fc27-release-refresh/SKILL.md) · [输入格式](skills/fc27-release-refresh/references/input.md)

用两份本地商品快照找出哪些商品值得推荐、哪些还需要试推，以及哪些组合虽然提高了客单价，却可能少赚。支持 Players、SBC、Packs 和 Bundle。示例中的人名代号、商品和计价单位均为虚构。

脚本只依赖 Python 标准库，全程离线。它输出建议清单，不连接店铺、不改价、不发消息。

## 一分钟体验

用 Python 3.10 或更高版本，在仓库根目录运行以下命令。

~~~sh
python skills/fc27-release-refresh/scripts/review.py skills/fc27-release-refresh/examples/demo.json --previous skills/fc27-release-refresh/examples/previous.json
~~~

有一份数据也能跑，去掉 `--previous` 和后面的路径即可。程序向终端输出 JSON。

| 从输出中找 | 可以看到什么 |
| --- | --- |
| `ranked` | 按平台与品类分别列出有成交依据的候选，使用转化率的 Wilson 置信区间下界排序 |
| `explore` | 样本少、成本未知或组合收益还需验证的商品 |
| `hold` | 需要核对可交易性、时间、价格或组合成员的商品 |
| `addons` | 跟随普通版的可选项，避免重复占据推荐位 |
| `details` | 每个版本的依据、变化、风险和可用位置 |

示例中的 `spark-reward` 使用率很高，但它是不可交易奖励。同名商品和对应 SBC 各自保留自己的成交证据。`bridge` 组合相比单买最贵成员多花 10.50 个单位，商品价差却少 0.05 个单位。这个差异可以在方案阶段先发现。

## 作为 Agent 技能使用

把 [skills/fc27-release-refresh](skills/fc27-release-refresh) 整个目录复制到客户端的技能目录。也可解压发行包，直接使用其中包含 `SKILL.md` 的文件夹。若已有同名技能，请保留原目录，另用一个配置环境体验公开版。

可以直接这样说。

> 用 $fc27-release-refresh 跑示例周更。列出新增、换期、过期和缺失项，给出本周推荐调整、验证方法和撤回条件。

> 用 $fc27-release-refresh 做一次大版本复盘。按平台检查四类商品，特别说明组合的位置互补、买家节省、客单金额和成本差异。只出方案。

自己的数据按[输入格式](skills/fc27-release-refresh/references/input.md)整理，只保留商品代号和聚合数字。把真实快照、结果和商业资料放在仓库外。格式校验不能代替脱敏。公开反馈问题时请使用虚构样例。

## 日常复盘与社区热度

> 用 $fc27-release-refresh 复盘四类商品。逐类比较当前推荐和最强替补，说明保留、调整或继续试推的理由，列出待核项和下次复查时间。

运行上面的示例，查看 north 平台 `cedar-flex` 的 `same_window_ranks`。这张虚构卡在同一统计窗口内的 FUTBIN Popular 排第 5、EasySBC Trending 排第 3。FUT.GG 排名、分段用卡名次、Meta 评分、SBC 投票和阵型人气各自保留。外部证据只辅助选款，成交排序保持独立。参见[四类日常流程](skills/fc27-release-refresh/references/playbook.md#daily-review)和[可选输入](skills/fc27-release-refresh/references/input.md#community-evidence)。原有快照可继续使用，全程离线。

## SEO 和 Ads 团队怎么用

把下列任意一句交给已安装技能的 Agent。只要一个团队的结果时，它会单独输出。

> 用 $fc27-release-refresh 给 SEO 选题。这是本周商品表和脱敏后的搜索词组数据。按平台、品类选出值得更新的旧页、值得新建的页面、需要合并的重复主题和临期内容。每项写明版本、用户搜什么、改哪一段、何时复查和看哪个指标。

> 用 $fc27-release-refresh 给 Ads 选品。请把已有盈利投放、需要排查的消耗、小范围测试和应排除的版本分开。按同一归因窗口核对实付、成本和花费。给出每个测试的卖点、落地页要求和停止条件，不操作账户。

> 用 $fc27-release-refresh 筛这份公开榜单。没有订单和投放数据。先比较同位置、相近价位的可交易版本，把免费奖励和对应 SBC 分开，按团队给出最值得核实的候选和缺失证据。

> 用 $fc27-release-refresh 出两份今日短名单，每个平台、每个行动组、每个品类最多 3 款，提醒全留。大版本再从完整清单单列新上架、换期和有成员同购但还没卖出整包的组合。

| 团队 | 先看什么 | 样例中的判断 |
| --- | --- | --- |
| SEO | 搜索意图、已有页面、查询曝光、精确版本和剩余有效期 | `cedar-flex` 值得刷新旧页。不可交易的 `spark-reward` 可做获取攻略。 |
| Ads | 落地页、归因成熟度、实付订单和扣除广告费后的贡献 | `cedar-flex` 在 north 值得维护。奖励卡的同名可交易版 `spark-trade` 有消耗却没成交，先查流量。 |
| 组合 | 同单增量、成员可用性、位置互补、单买替代和最早到期时间 | `trio` 值得小测，`bridge` 先核增量收益。SBC 可选加购版跟随普通版。 |

在仓库根目录分别运行即可得到两份 CSV。直接运行会输出到终端，真实结果请保存到仓库外的私人目录。

~~~sh
python -B skills/fc27-release-refresh/scripts/channels.py skills/fc27-release-refresh/examples/demo.json --signals skills/fc27-release-refresh/examples/signals.json --previous skills/fc27-release-refresh/examples/previous.json --team seo --format csv
python -B skills/fc27-release-refresh/scripts/channels.py skills/fc27-release-refresh/examples/demo.json --signals skills/fc27-release-refresh/examples/signals.json --previous skills/fc27-release-refresh/examples/previous.json --team ads --format csv
~~~

在任一命令末尾加 `--top 3` 可取得日常短名单。每个团队按平台、行动组和品类分别取最多 3 条常规项。所有提醒额外保留，顺位沿用全量表。没有线索的旧商品不会用来凑调研名额。大版本检查请去掉上限，结合前次快照单看新品和换期款。

先看 `alerts`，即使暂不推广也可能要处理错链或亏损。再按 `platform`、`group` 和 `kind` 筛选，`rank_in_kind` 是组内顺位。`focus` 是重点，`maintain` 是维护或纠错，`test` 是小测，`research` 是补证，`hold` 暂不推广。即便只看前几名，也请检查全部到期和错链。销售证据、广告归因和搜索表现分开看。

- 组合可选填 `member_orders`。同一平台、同一时段内，一笔实付订单单独购买至少两名不同成员的对应版本，且未买这个整包，给该组合计 1 次。多个候选可能共用同一笔订单，不能累加。示例 `trio` 有 5 位整包买家，另有 4 笔成员同购。后者仅用于同等条件下安排调研，不能算到整包销量、广告订单或利润里。
- `usage_roles` 标记同一平台和位置上，标价高于中位数、使用率为正且不低于中位数的可交易版本。至少需要三个可比版本。仅在其他证据相当时优先调研，不当作购买或广告盈利证据。
- 有商品表就能开始。没有渠道数据时省略 `--signals` 及其路径，没有历史表时省略 `--previous` 及其路径。只有公开热度时先形成调查清单。不能把示例渠道数据套到真实商品上。
- [渠道数据样例](skills/fc27-release-refresh/examples/signals.json)只用代号与聚合数。SEO 录入主题、意图、页面状态、展示和点击。Ads 录入落地页状态、点击、订单、花费、扣广告费前的总贡献和归因是否成熟。缺项留空时请省略该字段，未知成本不能填零。
- `review_by` 取商品、主款及成员的最早截止时间。可用 `--seo-hours` 和 `--ads-hours` 设置建页和试投所需时间，示例默认 72 和 24 小时。时间不足的商品优先更新现有专题，核对广告结束时间。
- [团队指南](skills/fc27-release-refresh/references/channels.md)说明了字段、排序、复查办法和试投边界。程序不会登录站点、调整广告预算或替你发布页面。

## 运行测试

~~~sh
python -B -m unittest discover -s tests -v
~~~

[决策指南](skills/fc27-release-refresh/references/playbook.md)介绍了周更、大版本全量检查、组合判断和效果复查。项目不附带游戏素材或球员数据库，与 Electronic Arts 无隶属关系。代码与文档采用 [MIT 许可证](LICENSE)。
