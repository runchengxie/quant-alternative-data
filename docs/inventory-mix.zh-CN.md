# 仓库里多的是零件，还是成品？

[English](inventory-mix.md) · [逐年查看](inventory-mix.html?company=advantest&year=2024#zh) · [样本和会计变更](inventory.zh-CN.md)

爱德万测试连续两年加库存，原材料和耗材都占增量的八成以上。头一次之后，收入下降了 13.15%。第二次之后，收入反而增长了 60.27%。知道公司在囤哪一类货，仍然猜不出客户会在什么时候下单。

## 四个看起来很准的例子

从五家公司 2018 至 2025 财年的 40 份年报中，能算 33 次存货变化，其中 27 次还能对照下一年的收入和毛利率。19 次存货总额上升。我们把成品的增加额与原材料和在产品合计的增加额相比，按两者中较大的一项分组，没有平手。其他分项仍计入总额。

每格的分母是符合条件的次数，分子是次年收入增长且毛利率没有下降的次数。期末天数等于期末存货除以当年销售成本再乘 365。平均天数用期初和期末的均值替代期末存货。中间两行从同样的 21 次对照中选。

|存货总额上升时再加的条件|成品增加更多|原材料和在产品增加更多|
|---|---:|---:|
|期末天数上升|4/4|4/11|
|期末天数上升，固定样本|4/4|4/9|
|平均天数上升，固定样本|3/3|4/8|
|不限天数|4/6|6/13|

第一行的四次是东京电子 2020 年、联想 2021 年、任天堂 2023 年和小米 2024 年。最后一行多了[东京电子 2019 年](inventory-mix.html?company=electron&year=2019&screen=amount#zh)和[小米 2021 年](inventory-mix.html?company=xiaomi&year=2021&screen=amount#zh)。两家的销售成本都比存货增长得快，次年收入和毛利率双双下降。

我们看过业绩后才发现这个分组。相邻年份共用年报，年报公布时下一财年已经开始。金额会受产品组合和成本影响，不能直接换算成台数。这些对照没有检验股票回报。

## 哪项业务解释了收入变化？

截至 2024 年 3 月，爱德万测试的成品减少 30.81 亿日元，原材料和耗材增加 303.99 亿，在产品增加 79.89 亿。集团收入减少 736.84 亿，其中测试系统业务减少 727.10 亿，占降幅的 98.7%。次年，测试系统贡献了集团新增收入的 90.9%。[分部表](../artifacts/studies/advantest-orders.csv)保留内部交易抵销。

[2024 年报第 48 页](https://www.advantest.com/document/ja/investors/ir-library/report/IR_SecuritiesReport_82nd_jp.pdf#page=48)提到手机需求和服务器投资疲弱。[2025 年报第 46 页](https://www.advantest.com/document/ja/investors/ir-library/report/IR_SecuritiesReport_83rd_jp.pdf#page=46)提到高性能芯片和高带宽内存测试需求。同期[存货减值](https://www.advantest.com/document/ja/investors/ir-library/report/IR_SecuritiesReport_83rd_jp.pdf#page=114)从 73.47 亿升至 177.12 亿日元。公司没有逐件说明哪些库存后来卖出或减值。

[2022 年报第 30 页](https://www.advantest.com/document/ja/investors/ir-library/report/IR_SecuritiesReport_80th_jp.pdf#page=30)仍列订单和在手订单。随后三年因客户投资计划容易变化而省略，未用收入填补，也没找到连续可比的出货台数。

## 核对附注

可将[年报摘要导入 Research Desk](annual-evidence.zh-CN.md)，按页核对期末存货和订单披露。库存和订单都不能证明交付台数。

[分项表](../artifacts/studies/inventory-notes.csv)沿用[原报登记](inventory.zh-CN.md)的货币、单位和从 1 开始的 PDF 页码。东京电子直接用报表三项，成品含商品。任天堂分项与总额相差一至两百万日元。联想将原材料和在产品合列，备件单列。2019 年联想减值栏印有横杠，之后未核实的单项费用留空。

小米按扣减值准备前的分项比较，总额只扣一次准备余额。[2018 年报第 269 页](https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2021/07/27/4-59-41/2018%20AR.pdf#page=269)给出期初准备 668,142 千元。能核对的七年都满足期初加计提减售出转出等于期末。另两份分项取自公司全年业绩公告，[2021 年第 43 页](https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2022/03/31/1-55-53/ANNUAL%20RESULTS%20ANNOUNCEMENT%20FOR%20THE%20YEAR%20ENDED%20DECEMBER%2031%2C%202021.pdf#page=43)（2022 年 3 月 22 日，费用见第 40 页，转出留空）和 [2022 年第 38 页](https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2023/03/24/7-36-47/HKEX-EPS_20230324_10644396_0.PDF#page=38)（2023 年 3 月 24 日，元换算为千元）。其余公司当年减值费用也不重复从余额扣除。

## 离线复算

~~~sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar inventory-mix \
  artifacts/studies/inventory.csv artifacts/studies/inventory-changes.csv \
  artifacts/studies/inventory-notes.csv artifacts/studies/advantest-orders.csv \
  | python3 -B -m src.quant_alternative_data inventory-mix --verify - \
  | cmp - docs/inventory-notes.mjs
python3 -B -m src.quant_alternative_data inventory-mix --summary
python3 -B -m unittest tests.test_inventory_mix
node tests/inventory-mix.test.mjs
~~~

[Java](../src/java/src/main/java/filings/inventory/InventoryMix.java) · [Python](../src/quant_alternative_data/evaluation/inventory_mix.py)
