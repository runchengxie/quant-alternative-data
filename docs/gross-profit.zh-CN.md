# 预测明年毛利，要去掉其他业务吗？

[English](gross-profit.md) · [切换算法和样本](gross-profit.html#zh) · [用三份原件试算](business-mix.html#zh)

要猜每百元资产明年能赚多少毛利，保留其他业务略准。在 212 家 A 股公司里，只算主营平均差 2.0370 元，保留全部业务平均差 1.9474 元，少错约 9 分钱。但把公司放回同行里排队，大部分公司的预测名次没变。这次只看了从 2024 到 2025 财年的一次变化。

## 逐家比较，哪种预测赢得多？

下表只看检验组。最后两行改变了预测目标。误差按百分点计算，差值为正表示只看主营更准。先用原数相减，再四舍五入。最后两列是各自预测更准的公司数。

| 比较条件 | 公司数 | 全部毛利误差 | 主营毛利误差 | 差值 | 全部更准 | 主营更准 |
|---|---:|---:|---:|---:|---:|---:|
| 预测次年全部毛利占资产的比例 | 212 | 1.9474 | 2.0370 | −0.0896 | 111 | 101 |
| 凭据更全 | 125 | 2.0266 | 2.1232 | −0.0967 | 66 | 59 |
| 上年对比金额未变 | 204 | 1.9560 | 2.0455 | −0.0895 | 106 | 98 |
| 固定用 2024 年末资产 | 212 | 2.4087 | 2.5569 | −0.1482 | 123 | 89 |
| 改为预测主营毛利占资产的比例 | 212 | 2.0826 | 1.9346 | +0.1479 | 94 | 118 |

其他业务有毛利的 199 家，误差差值为 −0.0911 个百分点。亏钱的 13 家，差值为 −0.0664 个百分点。后者样本太少，不能据此判断亏损业务通常会怎样。每次去掉一个行业，共试了 127 次，差值从 −0.1038 到 −0.0648 个百分点。

**平均差距为什么比中位数大？** 逐家计算误差差值，中位数只有 −0.0073 个百分点。看到结果后，我们补做了[贡献分析](../src/quant_alternative_data/evaluation/gross_impact.py)。按两种绝对误差相差多少排序，取差距最大的一成，人数向上取整，边界并列的全部保留。先不管谁赢，这 22 家占全部差距的 50.2%。恢复正负号后，它们对整体均值的贡献是 −0.0706 个百分点，剩下 190 家贡献了 −0.0189 个百分点。两组都除以 212。算上输赢相抵，这 22 家贡献了约 79% 的净优势。没有剔除任何公司。

**能排出同行里的赢家吗？** 只有 17 个行业的 70 家公司有足够的同行。换一种算法，62 家的预测名次没变，保留其他业务在 4 家更准，只看主营也在 4 家更准。把名次换算成 0 到 100 分，两种算法平均差 11.0884 分和 10.8503 分。前者减后者为 +0.2381 分，每个行业权重相同则为 +0.3922 分。预测毛利金额略准，对挑选同行里的公司帮助有限。

## 哪些公司没进来？

我们先排除有多个版本的一个代码，再给其余公司分组。检验组 714 家中，242 家无法同时核对两年附注和利润表，另有 57 家取不齐资产数据，1 家复读结果不一致。接着，171 家缺少明确的币种依据，18 家没通过身份核验，13 家没通过上市记录核验。余下的公司都赶在截止日以前披露了报表。最终只留下 212 家，约占三成。未能读全的公司可能有系统性差别。入选公司里，212 家能按公告日和外部报表互证，196 家有两份文件的获取凭据，134 家有一致且通过校验的登记号码。三项都有的只剩 125 家。

开发组最初有 235 家，最后能比的有 72 家。误差差值平均为 −0.0199 个百分点，中位数为 −0.0193。去掉一个行业，领先的一方就有可能变化。两组始终分开计算。可以[切换到开发组](gross-profit.html?sample=development#zh)查看。

## 同一家公司的两种预测

假设公司每一百元资产赚到的毛利，明年跟今年一样多。把其他业务赚的钱去掉，会不会猜得更准？这里的其他业务沿用财报附注的分类。[证监会对非经常性损益的说明](https://www.csrc.gov.cn/csrc/c101954/c7451398/content.shtml)要求看交易性质和公司的业务模式。单凭一个科目名称，无法判断这笔收入来年还有没有。

[Sparkline 在 2025 年 7 月发表的文章](https://www.sparklinecapital.com/post/buffetts-intangible-moats)启发我们追问盈利能持续多久。[Novy-Marx 在 2010 年的论文](https://www.nber.org/papers/w15940)研究了毛利与资产之比和股票收益的关系。我们沿用这个分母，自己设计了两种财报预测。这里只从一个财年看到下一个财年，没用股价。

主营业务毛利记作 M，其他业务毛利记作 O。每项毛利都用该项营业收入减去营业成本。报表另有一行营业总成本，里面还包括其他费用。A 代表合并资产负债表里的年末总资产。毛利允许为负，两种预测都使用全公司的资产。

| 计算项目 | 每百元资产对应的毛利 |
|---|---|
| 用今年的全部毛利预测 | 100 ×（M₂₄ ＋ O₂₄）/ A₂₄ |
| 只用今年的主营毛利预测 | 100 × M₂₄ / A₂₄ |
| 主要检验看次年全部毛利 | 100 ×（M₂₅ ＋ O₂₅）/ A₂₅ |
| 换个目标，看次年主营毛利 | 100 × M₂₅ / A₂₅ |
| 把分母固定在上年 | 100 ×（M₂₅ ＋ O₂₅）/ A₂₄ |

每家公司各算一次。先看两个预测值离实际值各有多远，再用全部毛利的绝对误差减去只用主营的绝对误差。差值为正，表示只用主营更准。每家公司权重相同。我们还看差值的中位数和逐家比较的胜负。金额用整数分保存，比值用分数计算。展示时各项分别四舍五入，尾数可能有差别。没有拟合系数、剔除极端值、填补空白或检验统计显著性。

目标变了，问题也会变。假如其他业务每年都能赚钱，用主营去猜次年主营，本身就有口径一致的优势。固定分母，可以看资产变化对结果的影响。2025 年报中列出的 2024 年对比数，只用来筛出四项金额都没变的公司。两种预测永远使用 2024 年原报。

## 哪些公司进入了比较

我们从[同一批 950 个 A 股代码](revenue-pairs.zh-CN.md)开始。[新动力](business-mix.zh-CN.md)的 2024 年报有两版，它的三份年报全都排除。原始档案先要求有两份年报，后来交不出报告的公司可能一开始就不在里面。余下 949 家也不能代表全部 A 股。

2026 年 12 月 29 日 19 时 18 分（UTC），我们先记下规则和[文件指纹](../artifacts/studies/gross-profit.json)，再读这批年报的业务附注。将 `qad-profit-v1|` 和六位股票代码拼在一起，按 UTF-8 编码计算 SHA-256。首位十六进制数字为 0 到 3 的公司分到开发组，其余公司进入检验组。同一家公司两年始终在同一组。我们之前已经看过这批档案的营业收入和新动力案例。20 时 03 分（UTC）固定[读表与计算程序](https://github.com/runchengxie/quant-fundamental-research/commit/3d892b830702b4e24940feba5ed68196bc51885e)后，才读取检验组的业务附注。这里按公司隔开了调试和检验，仍然使用同一段历史。CN1 盲审样本全程排除。

[Java 程序](../src/java/src/main/java/filings/cn/BusinessNote.java)在合并报表附注里查找唯一的营业收入和营业成本表。主营业务、其他业务和合计三行，都要直接印出本期与上期的收入和成本。四列分别相加，必须与合计行及合并利润表一致。跨页时，还要认出页脚和下一页的同年年报标题。留白金额和只有母公司口径的记录不能用。

[第二次读表](../src/quant_alternative_data/evaluation/business_rows.py)用 Apache PDFBox，从同一份原件重新提取文字，单独识别金额和小数位数。年末合并资产必须大于零。年末数右边有时写上年年末，有时写当年年初，程序只用左栏。两套程序选取的页码相同，选错页可能一起出错。另用 [SQL](../tests/check_gross_profit.py) 从保存的金额复算误差和排名。附注里的分类仍需独立读者核实。

各表须明确使用人民币，也可以由年报释义唯一确认。两份年报的代码和公司法定全称要能核对，全称须与公司资料一致。登记号码冲突的公司排除。公司须在 2024 年底前上市，两次披露之间没有更名记录，在第二次披露前没有退市。巨潮记录的两次披露日期分别要在财年结束次年的 1 月 1 日至 5 月 31 日之间，含首尾两天。披露日期无法证明文件几点可用，也无法证明投资者何时收到。

严格组还要求两年都有相同且通过校验的登记号码，有文件获取凭据，营收、成本和资产也都能与外部记录互证。我们使用 2026 年 11 月 21 日保存的一般企业合并报表，逐份按带交易所后缀的代码、报告期和实际公告日核对。外部金额须与原页显示精度一致，多条记录还须精确到分都相同。先从报表读数，再做外部核对。这批事后保存的数据只能检查一致性。

同行比较使用 2025 年 5 月 31 日生效且唯一的三级行业记录，结束日当天起不再算入。行业历史取自 2026 年 7 月 8 日保存的版本，无法证明当时的投资者看到了相同分类。至少三家公司才在行业内排名，两种预测和实际值各排一次，并列取平均名次，再换算到 0 至 100。排名分值和毛利占资产的百分点分开看。至少有十个行业、五十家公司才展示排名误差。除每家公司等权外，还给每个行业相同权重。另一次检查每轮去掉一个已知行业，重算原始比值的误差差值，行业未知的公司仍保留。

## 离线复算

先完成[营收对照和原件复读](revenue-continuations.zh-CN.md)，沿用其中的 `JOB`、`SAVED`、`PREVIOUS`、`BOX`、`ARCHIVE`、`JAR`、`RUNTIME` 和 `PDFBOX`。用 Java 21 构建当前核对工具。给 `LISTS` 指定 Git 之外尚不存在的私有目录，使用不含软链接的绝对路径。`REFERENCE` 指向获准使用的外部数据目录。`SNAPSHOTS` 指向当时保存的私有 JSON 清单，按 `income`、`balancesheet` 和 `sector` 记录各 Parquet 文件的相对路径、指纹和行数。原研究使用 DuckDB 1.4.3。仓库提供[指纹](../artifacts/studies/gross-profit.json)、[程序](../src/quant_alternative_data/evaluation/gross_profit.py)和[汇总](gross-results.mjs)。完整复算还需要原始档案和外部数据权限。

```sh
set -eC
umask 077
python -B -m src.quant_alternative_data business-manifests "$JOB" "$LISTS"
for part in development evaluation; do
  scan="$LISTS/$part"
  mkdir "$scan" "$scan/pages"
  java -Xmx620m -jar "$JAR" cn-statements "$LISTS/$part-saved.csv" "$SAVED" \
    --business-note > "$scan/note-saved.csv"
  if [ -f "$LISTS/$part-fresh.csv" ]; then
    java -Xmx620m -jar "$JAR" cn-statements "$LISTS/$part-fresh.csv" "$JOB/fresh/layout" \
      --business-note > "$scan/note-fresh.csv"
  fi
  for kind in notes costs assets; do
    python -B -m src.quant_alternative_data business-pages "$ARCHIVE" "$JOB" "$scan" \
      "$scan/pages/$kind" "$RUNTIME" "$PDFBOX" --part "$part" --kind "$kind"
  done
  python -B -m src.quant_alternative_data gross-profit "$JOB" "$PREVIOUS" "$scan" \
    "$scan/pages" "$BOX" "$REFERENCE" "$SNAPSHOTS" "$scan/check" --part "$part" > "$scan/counts.mjs"
  python -B -m tests.check_gross_profit "$scan/check"
  python -B -m src.quant_alternative_data gross-impact "$scan/check/pairs.json" --part "$part" > "$scan/impact.mjs"
  python -B -m tests.check_gross_impact "$scan/check" "$part"
done
cat "$LISTS/development/counts.mjs" "$LISTS/evaluation/counts.mjs" | cmp - docs/gross-results.mjs
cat "$LISTS/development/impact.mjs" "$LISTS/evaluation/impact.mjs" | cmp - docs/gross-impact.mjs
```

每个 PDFBox 目录都能单独用 `STOP` 暂停，再按原参数加 `--resume` 续跑。只续跑未完成的那条命令，保留已有文件。上次的[营收复读清单](../artifacts/studies/revenue-continuations.json)已补上 `complete.json` 的校验值。用 1,764 份复读记录重算后，生成的[营收汇总](revenue-continuations.mjs)与原来逐字节一致。

没有私有档案也可以运行 [Java 练习](java-audit.zh-CN.md)、`python -B -m unittest tests.test_business_manifest tests.test_business_pages tests.test_business_rows tests.test_business_reference tests.test_gross_signal tests.test_gross_profit tests.test_gross_impact` 和 `node tests/gross-profit.test.mjs`。测试使用模拟金额。
