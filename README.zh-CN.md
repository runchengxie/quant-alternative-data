# 从公司公告里，能看出哪些经营变化？

[English](README.md) · [打开互动图表](https://runchengxie.com/quant-alternative-data/#zh) · [半导体产业图谱](https://runchengxie.com/quant-alternative-data/industry.html#zh)

预测更准，选得更好吗？[把经营现金流加进预测](https://runchengxie.com/quant-alternative-data/profit-ranks.html#zh)，沪深 A 股、美股和韩国的 18 次年度检验，平均误差都缩小了。可在 2024 财年的沪深 A 股样本里，新名单次年的盈利排名反而略低。[看每个行业怎么挑前两成](docs/profit-ranks.zh-CN.md)

预测毛利，要不要去掉其他业务？在[212 家 A 股公司](https://runchengxie.com/quant-alternative-data/gross-profit.html#zh)里，保留它们，每百元资产平均少错约 9 分钱。能和同行比排名的 70 家里，有 62 家换了算法也没换名次。[看样本和算法](docs/gross-profit.zh-CN.md)

库存多了，销售跟得上吗？[日股和港股五家公司](https://runchengxie.com/quant-alternative-data/inventory.html#zh)有 15 次库存金额和天数一起升。次年收入增长了 11 次，其中 8 次毛利率也没降。[看原表和算法](docs/inventory.zh-CN.md)

过去研发花得多，次年收入涨得更快吗？在[沪深 A 股和美股样本](https://runchengxie.com/quant-alternative-data/growth.html#zh)中，选哪一年的收入做分母，会改变结论。可以用[日股和港股八家公司的年报](https://runchengxie.com/quant-alternative-data/spending.html#zh)试算。[查看算法和局限](docs/rd-markets.zh-CN.md)

汇川技术在 2024 年年报里把直线执行器列为开发中。下一份年报写的是验证阶段。客户下单了吗？我们[逐页对照了两份年报](docs/pilot.zh-CN.md)，还没找到能确认订单或客户验收的记录。用这类研发进展预测经营表现或股票收益，效果还有待检验。

[十年基本面研究](https://runchengxie.com/quant-alternative-data/decade.html#zh)单独检验了现金流指标。我们用经营现金流减去净利润，再除以期末总资产。加入这个指标后，模型预测次年盈利排名的平均绝对误差在六个年度里降低了 0.105 个百分点。[韩国专题](https://runchengxie.com/quant-alternative-data/kr-cash.html#zh)从更简单的盈利模型出发，也试了直接加入现金流。

我们看过初步结果后才加做这项预测检验。股价比较还受退出价格缺失的影响。按不利情景处理缺失值后，高低两组扣费后的十二个月平均价差从正转负。[查看样本和假设](docs/decade.zh-CN.md)

[港美股对照与限制](docs/international.zh-CN.md) · [美股逐年对照](https://runchengxie.com/quant-alternative-data/vintages.html#zh)

## 从哪里看起

- [为什么会漏掉研发项目？](docs/exceptions.zh-CN.md) 用固定表头搜索 100 份年报，只在 73 份里找到了候选表格。把换行和近义词也考虑进去后，又找到了 22 份。
- [美股公司连续两季说了什么？](docs/us1.zh-CN.md) 对照英特尔和 AMD 的业绩公告，看看哪些订单信息有出处。
- [海外芯片厂扩产，国内供应商就能拿到订单吗？](docs/x1.zh-CN.md) 从台积电和海力士的案例看，怎样核对供应关系。

[自己运行示例](docs/getting-started.zh-CN.md) · [研究计划](docs/todo.zh-CN.md)
