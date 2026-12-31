# 在 Research Desk 核对年报证据

[English](annual-evidence.md) · [存货](inventory.zh-CN.md) · [订单披露](inventory-mix.zh-CN.md) · [可用时间核对](event-study.zh-CN.md)

`annual-evidence` 供复核 2018 至 2025 财年末的 40 份报告。命令生成 48 条内部摘要，注明公司存档链接和从 1 开始的 PDF 页码。所有记录都缺少可核实的观察时间，均不进入历史样本。

| 项目 | 条数 | 原件支持的内容 |
| --- | ---: | --- |
| 期末存货 | 40 | 任天堂、东京电子、爱德万测试、联想和小米各 8 个期末余额 |
| 订单与在手订单 | 5 | 爱德万测试截至 2022 年 3 月的各年订单和期末在手订单金额 |
| 未披露金额 | 3 | 爱德万测试在 2023 至 2025 年 3 月的年报中停列这两项金额。不可填零。 |

## 单独建库审阅

使用 Python 3.11 或更高版本。将 `RESEARCH_DESK_CHECKOUT` 设为已安装依赖的可信 [Research Desk 工作目录](https://github.com/runchengxie/research-desk/blob/main/docs/company-events.zh-CN.md)，使用 Node 24.22.2 或更高版本。在 quant-fundamental-research 仓库根目录运行以下命令。运行前请按[本地归档说明](local-archive.zh-CN.md)配置归档。命令通过 `archive path` 取得归档目录；若查询失败，命令会停止，不会写入空路径。最后一行显示新建的私有目录，请放在两个仓库之外。整个过程无需下载报告或连接外部服务。

```sh
(
set -eu
umask 077
ARCHIVE=$(python3 -B -m src.quant_alternative_data archive path) || exit 1
mkdir -p "$ARCHIVE/tasks"
RUN=$(mktemp -d "$ARCHIVE/tasks/annual-review.XXXXXXXX")
script="$RESEARCH_DESK_CHECKOUT/packages/editorial-workbench/scripts/company-events.ts"
python3 -B -m src.quant_alternative_data annual-evidence > "$RUN/batch.json"
node "$script" --store "$RUN/annual.sqlite" --import "$RUN/batch.json"
node "$script" --store "$RUN/annual.sqlite" --import "$RUN/batch.json"
node "$script" --store "$RUN/annual.sqlite" --as-of 2030-01-01T00:00:00Z
node "$script" --store "$RUN/annual.sqlite" --export-review > "$RUN/review.json"
node "$script" --store "$RUN/annual.sqlite" --export-history > "$RUN/history.json"
printf '%s\n' "$RUN"
)
```

第一次应新增 48 条，第二次应为 48 条重复。即使将截止时间设为 2030 年，仍应返回零条。用管理员身份在 `/admin/company-evidence` 打开 `review.json`。选择 `JP.6857`，对照 5 次披露和 3 次停列。选择 `HK.00992` 可查看联想的 8 个期末余额。可按编号查某一财年，例如 `annual.JP.6857.2022-03-31.orders`。

只有存货把期末日记为事件日期。全年订单跨越一个期间，摘要列明期末日，事件日期留空。本地披露日期和会计政策变化见备注。港股公告编号对应交易所披露文件，页码对应链接中的公司存档版本，两者语言可能不同。东京电子的余额由三项相加，摘录保留三项整数。单位分别为百万日元（`JPY_m`）、千美元（`USD_k`）和千元人民币（`CNY_k`）。

## 使用数字前

摘录根据人工核对过的字段生成，高亮内容取自摘要。核对原文时请按来源许可另行查看指定版本。导出不含 PDF 原文、原件哈希、推测的出货量、后续销售数字或结果标签。期末库存和订单都不能证明产品已交付。

只知道披露日期，无法判断这份副本在何时可用。发布时间、首次观察时间和版本生效时间均留空。审阅文件含内部文字。交给[研究核验](event-study.zh-CN.md)的只有不含正文的 `history.json`。其中的 `manifest.sha256` 应与审阅文件的 `history_sha256` 一致。离线测试用两套模拟日历分别检查 32 条日本记录和 16 条香港记录，未验证真实交易时段。

请保留首次导入记录。证据有变时，用同一编号在 Research Desk 追加经复核的版本和真实时间依据，再重新导出两个文件。直接修改第 1 版会触发冲突。Quantamental Research 维护核过的事实和研究输入，Research Desk 管理编辑更正和反证。
