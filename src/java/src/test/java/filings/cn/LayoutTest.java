package filings.cn;

import static filings.cn.Layout.*;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import java.math.BigDecimal;

class LayoutTest {
    private static final String DUAL =
            """
            合并及银行利润表
            2024年度（除另有标明外，以人民币百万元列示）
            本集团        本行
            附注     2024年     2023年    2024年    2023年
            """;
    private static final String INCOME =
            """
            3、合并利润表
            单位：元  币种：人民币
            项目   附注     2024年度         2023年度
            """;

    private Result read(String text, Field field) {
        return extract(text, 2024).get(field);
    }

    @Test
    void usesGroupAmountAndRecordsDisplayPrecisionAndPhysicalPage() {
        var result =
                read(
                        "导言\f" + DUAL + "一、营业收入  五、9   2,017   1,900    1,800    1,700",
                        Field.revenue);
        assertEquals("candidate", result.status());
        var fact = result.fact();
        assertEquals(2, fact.page());
        assertEquals(5, fact.line());
        assertEquals(4, fact.columns());
        assertEquals(0, new BigDecimal("2017000000").compareTo(fact.amount()));
        assertEquals(0, new BigDecimal("1000000").compareTo(fact.step()));
    }

    @Test
    void isolatesParentAndRejectsSubstitutes() {
        var text =
                INCOME
                        + """
                        营业总收入         2,001.00     1,501.00
                        研发投入           7,600.00     7,500.00
                        归属于母公司所有者的净利润    2,400.00   2,300.00
                        母公司利润表
                        单位：元
                        项目   附注     2024年度         2023年度
                        营业收入      1,500.00     1,400.00
                        研发费用      1,100.00     1,000.00
                        净利润        1,010.00     1,000.00
                        """;
        var fields = extract(text, 2024);
        assertEquals("2001.00", fields.remove(Field.total_revenue).fact().amount().toPlainString());
        assertTrue(fields.values().stream().allMatch(r -> r.fact() == null));
    }

    @Test
    void preservesSignZeroAndMissingValues() {
        var text =
                INCOME
                        + """
                        其中：营业收入 七.60  9,800.30  8,000.00
                        研发费用                0.00      9.00
                        四、净利润（净亏损以“－”号填列）  (341.07)   5.38
                        """;
        assertEquals("9800.30", read(text, Field.revenue).fact().amount().toPlainString());
        assertEquals(0, read(text, Field.rd_expenses).fact().amount().signum());
        assertEquals("-341.07", read(text, Field.net_profit).fact().amount().toPlainString());
        assertNull(read(text.replace("0.00      9.00", "—      9.00"), Field.rd_expenses).fact());
    }

    @ParameterizedTest
    @ValueSource(
            strings = {
                "合并利润表\n项目 2024年 2023年", // no unit
                "合并利润表\n单位：美元\n项目 2024年 2023年",
                "合并利润表\n单位：元\n2024年第三季度 2023年第三季度",
                "合并利润表\n单位：元\n项目 2023年 2024年",
                "合并利润表\n单位：元\n项目 2024年1-6月 2023年1-6月",
                "合并利润表\n单位：元\n金额单位：千元\n2024年 2023年",
                "合并利润表\n单位：元\n2023年 2022年",
                "合并利润表分析\n单位：元\n项目 2024年 2023年",
                "利润表\n单位：元\n2024年 2023年",
                "合并及公司利润表\n本公司 本集团\n单位：元\n2024年 2023年",
                "合并及公司利润表\n单位：元\n2024年 2023年"
            })
    void needsUnambiguousAnnualGroupHeading(String header) {
        assertNull(read(header + "\n营业收入   1,111.00  1,000.00", Field.revenue).fact());
    }

    @Test
    void missingCurrentColumnCannotShiftPriorOrParentIntoPlace() {
        for (var row :
                new String[] {
                    "营业收入  1,500   1,400   1,300",
                    "营业收入  —  1,500   1,400   1,300",
                    "营业收入  2,000   1,500   1,400   1,300   1,200",
                    "营业收入  1,233.00%   1,500   1,400   1,300"
                }) {
            assertNull(read(DUAL + row, Field.revenue).fact());
        }
        assertNull(
                read(
                                DUAL.replace("本集团        本行", "本行    本集团")
                                        + "营业收入  2,000 1,500 1,400 1,300",
                                Field.revenue)
                        .fact());
    }

    @Test
    void carriesAnnualContextButStopsAtParentOrNotes() {
        var text =
                """
                一、合并资产负债表
                单位：万元   2024年12月31日   2023年12月31日
                流动资产合计   1,100.00   1,000.00
                资产总计      1,500.52   1,200.00
                \f第二页
                非流动负债合计  120.00    90.00
                负债合计        320.00   300.00
                合并现金流量表
                单位：人民币千元
                项目  2024年度   2023年度
                经营活动产生的现金流量净额   -155   240
                合并财务报表附注
                经营活动产生的现金流量净额   24     16
                """;
        assertEquals(
                0,
                new BigDecimal("15005200")
                        .compareTo(read(text, Field.total_assets).fact().amount()));
        assertEquals(
                0,
                new BigDecimal("3200000")
                        .compareTo(read(text, Field.total_liabilities).fact().amount()));
        assertEquals(2, read(text, Field.total_liabilities).fact().page());
        assertEquals(
                0, new BigDecimal("-155000").compareTo(read(text, Field.ocf_net).fact().amount()));
    }

    @Test
    void duplicateVersionsCannotSilentlyWin() {
        var text = INCOME + "营业收入  2,400.00  2,300.00\f" + INCOME + "营业收入  2,500.00  2,100.00";
        assertEquals("conflict", read(text, Field.revenue).status());
        assertNull(read(text, Field.revenue).fact());
        assertEquals("empty_text", read("\f \f\n", Field.revenue).status());
    }

    @Test
    void splitLabelIsOnlyJoinedWithinOneTableAndPage() {
        var cash = "合并现金流量表\n单位：元\n项目  2024年度 2023年度\n";
        var row = "经营活动产生的现金流  5,640.53  4,700.25\n";
        assertNull(read(cash + row + "量流入小计", Field.ocf_net).fact());
        assertNull(read(cash + row + "\f量净额", Field.ocf_net).fact());
        assertEquals(
                "5640.53", read(cash + row + "量净额", Field.ocf_net).fact().amount().toPlainString());
        var net = "五、净利润（净亏损以“－”号填\n -14.20  (51.09)\n列）";
        assertEquals(
                "-14.20", read(INCOME + net, Field.net_profit).fact().amount().toPlainString());
        assertNull(read(INCOME + net.replace("列）", "所得税费用"), Field.net_profit).fact());
    }

    @Test
    void openingDateIsNotAnIncomeComparison() {
        var body = "单位：元\n项目 2024年12月31日  2024年1月1日\n";
        assertNotNull(
                read("合并资产负债表\n" + body + "资产总计  4,980.00   4,400.00", Field.total_assets).fact());
        assertNull(read("合并利润表\n" + body + "营业收入  4,980.00   4,400.00", Field.revenue).fact());
    }

    @Test
    void usesExplicitUnitOnSamePageBeforeRepeatedTitleAndSeparatesTotalRevenue() {
        var text =
                "2024年度合并及公司利润表\n金额单位为人民币元\n合并及公司利润表\n"
                        + "2024年度   2023年度    2024年度    2023年度\n附注 合并  合并  公司  公司\n"
                        + "营业总收入   3,401.00  2,401.00   2,015.00  1,966.00\n"
                        + "其中：营业收入  五(40)/十六(5)  3,400.00  2,400.00   2,014.00  1,965.00";
        assertEquals("3401.00", read(text, Field.total_revenue).fact().amount().toPlainString());
        assertEquals("3400.00", read(text, Field.revenue).fact().amount().toPlainString());
        assertNull(read(text.replace("元\n合并及公司利润表", "元\f合并及公司利润表"), Field.revenue).fact());
    }

    @Test
    void neverTreatUnsupportedColumnCountsOrReportingBasisAsAnAnnualAmount() {
        assertNull(read(INCOME.replace("附注", "") + "营业收入  100  200  300", Field.revenue).fact());
        assertNull(read("国际财务报告准则\n" + INCOME + "营业收入  2,500.00  2,400.00", Field.revenue).fact());
        assertNull(
                read(
                                INCOME
                                        + "营业收入  4,301.00  3,932.00\n"
                                        + "母公司利润表\n营业收入  2,000.00  1,900.00",
                                Field.net_profit)
                        .fact());
        var other =
                "合并及公司利润表\n金额单位为人民币元\n本公司 本集团\n"
                        + "2024年 2023年 2024年 2023年\n营业收入  1,000  1,200  1,600  1,800";
        assertNull(read(other, Field.revenue).fact());
    }

    @ParameterizedTest
    @ValueSource(strings = {"七·61", "七-61", "（六）39", "注释48", "七、(四十八)"})
    void acceptsDistinctNoteLabels(String reference) {
        assertEquals(
                "2309.25",
                read(INCOME + "营业收入 " + reference + "  2,309.25    1,450.41", Field.revenue)
                        .fact()
                        .amount()
                        .toPlainString());
    }

    @Test
    void bankNameDoesNotMakeAParentColumn() {
        var group =
                DUAL.replace("本集团        本行", "甲乙银行集团  甲乙银行")
                        + "营业收入   4,400    550    3,900   425";
        assertNotNull(read(group, Field.revenue).fact());
        assertNull(read(group.replace("甲乙银行集团  甲乙银行", "甲乙银行  甲乙银行集团"), Field.revenue).fact());
        assertNotNull(
                read(group.replace("附注     2024年", "附注\n六      2024年"), Field.revenue).fact());
    }

    @Test
    void splitUnitsMustBeExplicitAndConsistent() {
        var row = "合并利润表\n项目 2024年度 2023年度\n人民币 人民币\n百万元 百万元\n营业收入  2,500  1,200";
        assertEquals("2500000000", read(row, Field.revenue).fact().amount().toPlainString());
        assertNull(read(row.replace("百万元 百万元", "百万元 万元"), Field.revenue).fact());
        assertNull(read(row.replace("人民币 人民币", ""), Field.revenue).fact());
        assertNotNull(read(row.replace("人民币 人民币\n百万元 百万元", "单位：\n（人民币）元"), Field.revenue).fact());
    }

    @Test
    void noGuessWhenAColumnIsMissingOrAnAttributionLabelWraps() {
        assertNull(read(INCOME + "营业收入  48    924.00", Field.revenue).fact());
        assertNull(read(INCOME + "营业收入  (58)    924.00", Field.revenue).fact());
        assertNull(read(INCOME + "归属于母公司股东的\n净利润  7,898.00  8,603.00", Field.net_profit).fact());
        assertNull(read(INCOME + "其中：归属于少数股东的\n净利润   3,011.89  2,500.00", Field.net_profit).fact());
        assertNull(read(INCOME + "研发费用  33    2,900.00   1,500.00%", Field.rd_expenses).fact());
        assertNull(read(INCOME + "营业收入     2,000.00  -  1,500.00", Field.revenue).fact());
    }

    @Test
    void unusualPeriodsAndMixedUnitsDoNotInheritAnnualBasis() {
        String row = "营业收入  9,101.20   8,007.00";
        assertNull(read("2023年度合并利润表\n单位：元\n项目 2024年度 2023年度\n" + row, Field.revenue).fact());
        assertNull(
                read(INCOME + "营业成本   2,000.00    1,500.00\n\f币种：美元\n" + row, Field.revenue)
                        .fact());
        assertNull(
                read(INCOME + "营业成本   2,000.00    1,500.00\n\f2024年第三季度\n" + row, Field.revenue)
                        .fact());
        assertNull(read(INCOME + "2024年 2023年 2024年 2023年\n" + row, Field.revenue).fact());
        assertNull(read(INCOME + "附注 2023年度 2022年度\n" + row, Field.revenue).fact());
    }

    @Test
    void restatedComparatorNeedsTheRightHandColumnAndAnExplicitYear() {
        String candidate =
                """
                2024年度合并利润表
                人民币千元
                                         2023 年度
                项目   附注五   2024 年度
                                         （已重述）
                营业收入    48    5,008       4,344
                """;
        assertEquals("5008000", read(candidate, Field.revenue).fact().amount().toPlainString());
        assertNull(
                read(candidate.replace("                         2023", "  2023"), Field.revenue)
                        .fact());
        assertNull(read(candidate.replace("已重述", "另列"), Field.revenue).fact());
        assertNull(read(candidate.replace("2023", "2022"), Field.revenue).fact());
        assertNull(read(candidate.replace("附注五   2024", "附注五   2023"), Field.revenue).fact());
    }

    @Test
    void repeatedGroupAndParentColumnsNeedExplicitScope() {
        String balance =
                "合并资产负债表（续）\n单位：元\n负债和股东权益 附注 2024年 2023年\n合并 合并\n" + "负债合计  8,001.56  7,552.19";
        assertNotNull(read(balance, Field.total_liabilities).fact());
        assertNull(read(balance.replace("合并 合并", "母公司 母公司"), Field.total_liabilities).fact());
        assertNull(read(balance.replace("合并 合并", "母公司"), Field.total_liabilities).fact());
        assertNull(read(balance.replace("合并 合并", "合并 母公司"), Field.total_liabilities).fact());
        String dual = DUAL.replace("2024年     2023年    2024年    2023年", "本年发生额 上年发生额 本年发生额 上年发生额");
        assertNotNull(read(dual + "营业收入  2,030 1,750 1,180 1,091", Field.revenue).fact());
        assertNull(
                read(
                                dual.replace("本年发生额 上年发生额", "上年发生额 本年发生额")
                                        + "营业收入  2,030 1,750 1,180 1,091",
                                Field.revenue)
                        .fact());
    }

    @Test
    void cashFlowAcceptsExplicitUsedOrGeneratedButNotInflowsOrAmountsInNotes() {
        String header = "合并现金流量表\n人民币元\n附注 2024年度 2023年度\n";
        for (String row :
                new String[] {
                    "经营活动产生/（使用）的现金流量净额  四(57)(a)",
                    "经营活动产生的现金流量净额 四(57)(c)",
                    "经营活动（使用）/产生的现金流量净额  43(1)",
                    "经营活动产生的现金流量净\n额  五（48）"
                }) {
            assertEquals(
                    "-1109.12",
                    read(header + row + " (1,109.12)  3,234.78", Field.ocf_net)
                            .fact()
                            .amount()
                            .toPlainString());
        }
        assertNull(read(header + "经营活动现金流入小计  四(57)(a) 1,000 2,100", Field.ocf_net).fact());
        assertNull(read(header + "经营活动产生的现金流量净额  90.12 1,200 2,000", Field.ocf_net).fact());
        assertNull(read(header + "经营活动产生的现金流量净\n本期发生额  五（48）  1,200  2,100", Field.ocf_net).fact());
    }

    @Test
    void bankSubtotalHasToBeBoundedByTheCorrectSections() {
        String rows =
                """
                一、营业收入
                利息净收入  2,190 1,607 1,602 1,205
                手续费及佣金净收入  300 200 100 10
                小计   2,490 1,807 1,702 1,215
                二、营业支出
                """;
        for (String s :
                new String[] {
                    rows.replace("一、营业收入", "一、营业总收入"),
                    rows.replace("二、营业支出", "二、营业外收入"),
                    rows.replace("小计", "小计\n小计"),
                    rows.replace("利息净收入", "母公司利润表\n利息净收入"),
                    rows.replace("小计", "\f小计")
                }) assertNull(read(DUAL + s, Field.revenue).fact());
        var f = read(DUAL + rows, Field.revenue).fact();
        assertEquals(8, f.line());
        assertEquals("2490000000", f.amount().toPlainString());
    }

    @Test
    void acceptsOnlyBalanceSheetTotalsWithCompleteUnit() {
        String header = "合并资产负债表\n金额单位：人民币百万元\n2024年12月31日 2023年12月31日\n";
        String rows = "资产总额  1,543  2,214\n负债总额  1,210  1,796";
        assertEquals(
                "1543000000",
                read(header + rows, Field.total_assets).fact().amount().toPlainString());
        assertEquals(
                "1210000000",
                read(header + rows, Field.total_liabilities).fact().amount().toPlainString());
        assertNull(read(header + "非流动资产总额   1,090  1,810", Field.total_assets).fact());
        assertNull(read(header + rows.replace("资产总额", "资产总额占比"), Field.total_assets).fact());
        assertNull(read(header.replace("人民币百万元", "") + rows, Field.total_assets).fact());
    }

    @Test
    void narrowlyJoinsAnExactSplitCashFlowLabelAroundOneNumericLine() {
        String header = "合并现金流量表\n人民币元\n附注 2024年度 2023年度\n";
        for (String row :
                new String[] {
                    "经营活动产生的现金流\n6,104.10 4,023.00\n量净额",
                    "经营活动 (使用) / 产生的\n现金流量净额  五、42(1) 6,104.10 4,023.00",
                    "经营活动产生/（使用）的现金流\n60(5)\n量净额  6,104.10 4,023.00"
                }) {
            assertEquals(
                    "6104.10", read(header + row, Field.ocf_net).fact().amount().toPlainString());
        }
        for (String row :
                new String[] {
                    "经营活动产生的现金流\n6,104.10 4,023.00\n量流入小计",
                    "经营活动产生的现金流\n6,104.10 4,023.00\f量净额",
                    "经营活动产生的现金流\n其他经营收入  6,104.10 4,023.00\n量净额",
                    "经营活动产生的现金流\n母公司现金流量表\n量净额 6,104.10 4,023.00"
                }) assertNull(read(header + row, Field.ocf_net).fact());
    }

    @Test
    void previousHeadingDoesNotSupplyUnitsAfterATableChange() {
        var income = INCOME + "营业收入  1,910.00  1,622.00\n";
        for (String title :
                new String[] {
                    "母公司利润表",
                    "母公司利润表（续）",
                    "公司利润表",
                    "母公司损益表",
                    "母公司利润表（未经审计）",
                    "母公司财务报表项目注释",
                    "财务报表附注"
                }) {
            assertNull(
                    read(income + title + "\n净利润  600.00  588.00", Field.net_profit).fact(), title);
        }
        assertNull(
                read(income + "合并利润表（续）\n2024年度 2023年度\n净利润  600.00  588.00", Field.net_profit)
                        .fact());
    }

    @Test
    void linebreakBeforeCashOrAfterEndOfPrefixKeepsSign() {
        var heading = "合并现金流量表\n人民币元\n附注 2024年度 2023年度\n";
        for (String s :
                new String[] {
                    "经营活动 (使用) / 产生的现金\n流量净额   五、43  (1,251.00)  1,204.00",
                    "经营活动产生 / ( 使用 ) 的现金流\n60(5)\n量净额  (1,251.00)  1,204.00"
                })
            assertEquals(
                    "-1251.00", read(heading + s, Field.ocf_net).fact().amount().toPlainString());
    }

    @Test
    void dashContinuationRequiresOwnYearAndUnit() {
        var heading = "合并及母公司资产负债表 - 续\n2024年12月31日\n人民币元\n本集团 本公司\n2024年 2023年 2024年 2023年\n";
        String data = "负债合计  1,209.00  3,042.00  1,045.00  2,910.00";
        assertNotNull(read(heading + data, Field.total_liabilities).fact());
        assertNull(read(heading.replace("人民币元", "") + data, Field.total_liabilities).fact());
    }
}
