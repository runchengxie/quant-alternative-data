# R3 事件可用时间核查

[English](event-study.md) · [待办](todo.zh-CN.md)

使用 [Research Desk 的完整导出](https://github.com/runchengxie/research-desk/blob/main/docs/company-events.zh-CN.md)，先确认库内所有版本均获准用于本项研究。输入和结果都留在本地。将 RUN 指向仓库外的新目录，STORE 指向事件库，RESEARCH_DESK_CHECKOUT 指向已安装依赖的可信工作台目录，使用 Node 24.22.2 或更高版本。将日历保存在 RUN，在本仓库执行下列命令。

```sh
script="$RESEARCH_DESK_CHECKOUT/packages/editorial-workbench/scripts/company-events.ts"
(umask 077 && set -C && node "$script" --store "$STORE" --export-history > "$RUN/history.json")
python3 -B -m src.quant_alternative_data event-study "$RUN/history.json" "$RUN/calendar.json" --as-of 2026-02-03T01:30:01Z
```

模拟日历 `{"market":"SSE","expected":["demo-01"],"calendar_start":"2026-02-01T00:00:00Z","opens":["2026-02-03T09:30:00+08:00"]}` 配合工作台示例得到一条样本。需独立确定预期编号。研究时请提供对应市场和区间的完整授权日历，程序无法区分漏填的交易日与假日。

程序先核对整份 `company-events.history.v1` 的范围、版本连续性、行数、每个编号的末版、内容摘要和时间，再选择预期编号。日历中原有的 `history_sha256` 仍可核对历史快照，无法单独固定样本或交易日。

## 固定样本和日历

在查看研究结果前独立核对编号、市场和完整开盘表。用 `--freeze` 将清单保存在另行管理的私有目录 REVIEW。下例拒绝覆盖已有文件。生成失败时请检查输入，切勿把空文件当作有效清单。

```sh
(umask 077 && set -C && python3 -B -m src.quant_alternative_data event-study \
  "$RUN/history.json" "$RUN/calendar.json" --freeze > "$REVIEW/claims.lock.json")
python3 -B -m src.quant_alternative_data event-study "$RUN/history.json" "$RUN/calendar.json" \
  --lock "$REVIEW/claims.lock.json" --as-of 2026-02-03T01:30:01Z
```

`replay-inputs.v1` 记录市场、日历起点、编号和开盘次数，另存预期编号集合、有序开盘表及整份历史的摘要。编号顺序和同一时刻的时区写法可以不同。时间戳须有时区，日历最多保留六位小数，工作台历史仍限毫秒。更换市场、删掉未到的开盘、换入同样大小的另一组编号或替换历史都会导致核对失败。截止时间随每次查询另记，可以用同一清单重放多个时点。

常规报告含 `input_lock` 和 `lock_verified`。只有与独立清单完全一致时后者才为真。没有清单仍能检查覆盖率。需要更正时保留旧文件，另建清单并记录原因。清单只能核对输入是否变化，无法证明何时冻结、最初日历完整或所有更正都已入库。另核来源回执、预测模型和结果。

即使不加筛选条件，`--history` 查询结果也缺少清单。仅在复查旧版、无截止时间的 `company-events.result.v1` 时加 `--legacy-history`。结果使用 `event-study.legacy.v1` 和 `legacy_samples`，没有已核实的摘要，不能评分或用于绑定摘要的样本。正式研究请从获准使用的事件库重新导出。

event-study.v1 按发布、观察和生效时间的最晚值，取严格晚于它的首次开盘。同次开盘前有多次更正时只取最后可用版本。覆盖率按预期编号中至少有一个对齐样本的比例计算。缺失编号、时间缺失、修订次数、日末代理和日历外记录单列。分析前检查 delay_seconds 和 disputed。日末代理不入样，旧导出另存以复查删除。

核查覆盖率后，在带 `--lock` 的命令中加 `--forecasts predictions.json`。评分必须先核对清单。数组每行含 id、version、sha256，带时区的 trained、forecast、outcome 和有限数值 actual、baseline、augmented。预测在训练后，不能早于观察，必须早于开盘，结果晚于开盘。MAE 降幅为正仅说明所给配对的绝对误差变小。合成测试不能证明投资效果、行业覆盖或十年历史。

采集独立维护。[SEC](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) 要求标识和总量限速，已有单客户端一秒间隔不能协调多台机器。[巨潮](https://www.cninfo.com.cn/) 索引工具遇到拒绝访问或 Retry-After 时停止。未确认通用批量采集或再分发许可。仅使用获准保存的数据。

## 双向离线验证

在本仓库执行 `RESEARCH_DESK_CHECKOUT="$RESEARCH_DESK_CHECKOUT" python3 -B -m unittest tests.desk_handoff`。三项测试都使用临时库。一个合成用例预期五个编号中两条入样，其中一条是带反证的第 2 版。另一项把[已核对的公告目录](filings.zh-CN.md)送回工作台，用任一代码均能查到同一份公告。发布时间未知时，按历史截止时间查询应为零。

第三项将 [40 份年报的 48 条摘要](annual-evidence.zh-CN.md)重复导入，核对本地审阅和研究导出的历史摘要，按独立列出的两组名单复查。48 条都缺观察时间，两套模拟日历下均为零样本。

## 发布后的第一次开盘能用几条？

按本地存档，20 次业绩发布在各自发布后的首个开盘都无法使用。[复核清单](../artifacts/us1/announcements.csv)覆盖 10 家美国半导体公司 2026 年 4 至 9 月的业绩发布，每家两次。清单于 12 月整理。这次事后核验只能衡量本地存档，不能说明全行业覆盖、当时可交易性或其他读者何时看到公告。

| 索引和存档的证据 | 发布次数 |
| --- | ---: |
| 发布时间、原件和回执齐全 | 6 |
| 只有发布时间 | 4 |
| 有原件和回执，缺经确认的发布时间 | 4 |
| 两个时间都缺 | 6 |

10 份 HTML 原件的网址、SHA-256 和回执时间相符。6 份时间齐全的新闻稿还逐一比对了页面显示的时间。网页日期、未确认的机器时间戳和另存的 SEC 附件都不能补作新闻稿发布时间。6 份回执都在 12 月 24 日常规开盘后取得。延迟中位数为 4,616.52 小时，错过开盘次数的中位数为 134 次，范围为 98 至 170 次。

截至纽约时间 2026 年 10 月 1 日零点，两项时间齐全的记录为零。截至 2026 年 12 月 27 日 14:46:20 UTC，有 6/20 条资料齐全，符合条件且已开盘的仍为 0/20。下次常规开盘定于 12 月 28 日 14:30 UTC，核查时尚未发生。未检验成交、预测或收益。

另用 [Research Desk](https://github.com/runchengxie/research-desk/commit/8f60558d5dfe14b0747d01c12eb6c263508fdf5a) 导入 10 个已复核的标题。版本生效时间填 12 月 27 日录入时刻，原始回执时间向上取整到毫秒。第二次导入新增零条。导出后有 10 个编号缺失、4 条缺时间、6 条等待开盘、0 次更正。每个标题只留有一个版本，无法据此排除以前的修改。五份 Blackwell 摘要另做回放核对，业绩新闻标题不能证明产品交付。

### 离线复算回执

将 RUN 设为仓库外的空任务目录，将 IR_ARCHIVE 设为有权使用的 HTML 文件目录。example.html 与 example.html.meta 放在同一层，后者含原始 url、first_seen 和 sha256。缺文件仍保留分母。原件变动、回执不一致或符号链接会导致核验失败。只核对既有索引指定的版本。命令不调用外部数据源或模型。

按 2026 年 12 月 27 日核对的 [Nasdaq 美国市场日历](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule)复算。示例只适用 2026 年常规开盘。提前收盘不影响开盘时间。其他区间需另核日历，程序能检查顺序和当地开盘时刻，无法发现漏填的交易日或个股停牌。

```sh
python3 -B - "$RUN/calendar.json" <<'PY'
import csv, json, sys
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

closed = {"01-01", "01-19", "02-16", "04-03", "05-25",
          "06-19", "07-03", "09-07", "11-26", "12-25"}
ny = ZoneInfo("America/New_York")
days = (date(2026, 1, 1) + timedelta(days=i) for i in range(365))
opens = [datetime.combine(d, time(9, 30), ny).isoformat() for d in days
         if d.weekday() < 5 and d.strftime("%m-%d") not in closed]
with open("artifacts/us1/announcements.csv", encoding="utf-8") as f:
    ids = ["ir." + r["ticker"] + "." + r["fiscal_label"].replace(" ", "")
           for r in csv.DictReader(f)]
assert len(opens) == 251 and len(set(ids)) == len(ids) == 20
with open(sys.argv[1], "x", encoding="utf-8") as f:
    json.dump(dict(market="NASDAQ", calendar_start="2026-01-01T00:00:00-05:00",
                   expected=ids, opens=opens), f)
PY
(umask 077 && set -C && python3 -B -m src.quant_alternative_data release-coverage "$RUN/calendar.json" \
  --archive "$IR_ARCHIVE" --as-of 2026-12-27T14:46:20Z --freeze > "$REVIEW/releases.lock.json")
python3 -B -m src.quant_alternative_data release-coverage "$RUN/calendar.json" \
  --archive "$IR_ARCHIVE" --as-of 2026-12-27T14:46:20Z --lock "$REVIEW/releases.lock.json"
python3 -B -m src.quant_alternative_data announcements --delays --as-of 2026-12-27T14:46:20Z
```

业绩发布单独保存清单，绑定完整索引和已核验的原件编号集合，不能与企业主张清单互换。原件缺失会改变核验范围。请保留旧存档以复现当时结果。

2026 年 12 月 28 日 07:03 UTC 截止时，用同一组 20 条记录、251 次开盘和工作台完整导出复算。两个入口在核对清单前后的原有字段逐项一致。10 份原件可核，6 条记录时间齐全，均待开盘。模拟删去 12 月 23 日或 28 日的开盘，两个入口都拒绝沿用原清单。该批业绩资料不能作为产品交付样本。

将截止时间换成 `--as-of 2026-10-01T00:00:00-04:00` 再运行。缺失字段和已核原件数描述全量存档。ready 只计截止前已收到且时间齐全的记录。opened 要求其后的首次开盘也早于截止时间。timely 是其中在发布后首次开盘就已可用的记录数。原有 announcements 命令只查索引字段。

对 E1 运行 `event-study history.json calendar.json --as-of 2026-12-27T14:46:20Z`。观察、开盘和预测结果时间必须严格早于截止时间。省略截止时间时，日历可能包含未来开盘。pending_open、after_cutoff 和 superseded 仅用于排查。当一条仅有日末代理时间的更正在同次开盘前替代旧版，两版都不进入样本。下游研究只使用 samples。完整历史、回执和逐条结果保留在 Git 之外。

## 2026 年 12 月 27 日的来源权限核对

投资者关系网站的采集保持停用。按已有 10 份原件核对 5 个主机，每个主机只请求一次 robots 文件，未请求新闻正文。下表看通用客户端规则。本次只复核项目已有存档。回执通过无法证明有权获取、长期保留或分发文件。后续使用前先确认具体主机和单份公告适用的条款及单独授权。

| 主机与条款 | 核对结果 |
| --- | --- |
| [AMD](https://www.amd.com/en/legal/copyright.html) · [robots](https://ir.amd.com/robots.txt) | 响应标为 HTML，列出 /form-submit。网站限制使用范围和商业、公开复制。 |
| [Intel](https://www.intel.com/content/www/us/en/legal/terms-of-use.html) · [robots](https://www.intc.com/robots.txt) | HTTP 200，内容为空。条款第 4.1.14 节限制未经书面许可的自动搜索，仅列有限例外。还需确认投资者关系主机适用范围。 |
| [Microchip](https://www.microchip.com/en-us/about/legal-information/website-terms-and-conditions) · [robots](https://ir.microchip.com/robots.txt) | 响应标为 HTML，列出 /form-submit。内容许可排除了机器人、数据挖掘及类似提取。 |
| [NVIDIA](https://www.nvidia.com/en-us/about-nvidia/terms-of-service/) · [robots](https://nvidianews.nvidia.com/robots.txt) | 文件限制 /file。条款第 3.2 节另有限制自动访问与提取的规定。 |
| [Micron](https://www.micron.com/legal/terms-of-use) · [robots](https://investors.micron.com/robots.txt) | 文件给出 10 秒间隔。条款限制自动请求量，一般个人浏览许可只允许临时存储。归档需要单独确认。 |

后续如另获授权，访问前重查具体主机和跳转路径。遇拒绝、挑战或权利不清即停。间隔要求不能单独证明访问许可。其他主机不在本次核对范围内。
