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

## 运行测试

~~~sh
python -B -m unittest discover -s tests -v
~~~

[决策指南](skills/fc27-release-refresh/references/playbook.md)介绍了周更、大版本全量检查、组合判断和效果复查。项目不附带游戏素材或球员数据库，与 Electronic Arts 无隶属关系。代码与文档采用 [MIT 许可证](LICENSE)。
