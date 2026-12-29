package filings.cn;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class BusinessNoteTest {
    static final String SCOPE = "七、合并财务报表项目注释\n";
    static final String PARENT = "十九、母公司财务报表主要项目注释\n";
    static final String TABLE = """
            61、营业收入和营业成本
            单位：元
                          本期发生额                   上期发生额
            项  目
                    收入       成本              收入       成本
            主营业务  880.00    730.00          1,500.00  1,296.00
            其他业务  120.00    110.00          (100.00)   10.00
            合  计   1,000.00   840.00         1,400.00  1,306.00
            """;
    static final String BASE = """
            3、合并利润表
            单位：元
            项目  2025年度  2024年度
            一、营业总收入    1,000.00  1,400.00
            其中：营业收入     1,000.00  1,400.00
            二、营业总成本      905.00  1,380.00
            其中：营业成本       840.00  1,306.00
            """;
    static final String GROUP = BASE + "\f" + SCOPE + "\f" + TABLE;

    @Test
    void preservesBothPeriodsAndSeparateSignsEvenWhenTheParentLooksSimilar() {
        var r = BusinessNote.read(GROUP + PARENT + TABLE, 2025);
        assertEquals("candidate", r.status());
        assertEquals(2, r.note().scope().page());
        assertEquals(3, r.note().title().page());
        assertEquals("unit_only", r.note().currency());
        assertEquals("880.00", r.note().main().getFirst().toPlainString());
        assertEquals("-100.00", r.note().other().get(2).toPlainString());
        assertEquals("840.00", r.note().total().get(1).toPlainString());
        assertEquals(1, r.cost().page());
        assertEquals(7, r.cost().number());
    }

    @Test
    void acceptsExplicitYearsAndRmbWithVerifiedLabels() {
        var r = BusinessNote.read(GROUP.replace("本期发生额", "2025年").replace("上期发生额", "2024年")
                .replace("单位：元", "单位：元 币种：人民币"), 2025);
        assertEquals("candidate", r.status());
        assertEquals("CNY", r.note().currency());
        assertNotEquals("candidate", BusinessNote.read(GROUP.replace("本期发生额", "2024年")
                .replace("上期发生额", "2025年"), 2025).status());
    }

    @Test
    void neverPicksAConvenientScopeOrAmountFromTwoNotes() {
        assertNotEquals("candidate", BusinessNote.read(BASE + PARENT + TABLE, 2025).status());
        assertNotEquals("candidate", BusinessNote.read(BASE + SCOPE + PARENT + TABLE, 2025).status());
        assertNotEquals("candidate", BusinessNote.read(GROUP + TABLE, 2025).status());
        assertNotEquals("candidate", BusinessNote.read(GROUP + TABLE.replace("120.00", "90.00"), 2025).status());
        assertNotEquals("candidate", BusinessNote.read(GROUP.replace("合并利润表", "母公司利润表"), 2025).status());
        assertNotEquals("candidate", BusinessNote.read(GROUP.replace("其中：营业成本", "其中：营业总成本"), 2025).status());
        assertNotEquals("candidate", BusinessNote.read(GROUP.replace("其中：营业成本", "母公司利润表\n其中：营业成本"), 2025).status());
    }

    @ParameterizedTest
    @ValueSource(strings={"上期发生额|上期发生额（调整后）", "收入       成本|成本       收入",
            "单位：元|单位：美元", "单位：元|单位：万元", "其他业务|其他收益",
            "120.00|—", "730.00|730.01", "1,500.00|150.01", "(100.00)|-100.001",
            "1,306.00|1,300.00", "合  计|小计", "110.00|110.00 0.00"})
    void noGuesses(String change) {
        String[] parts = change.split("\\|");
        var r = BusinessNote.read(BASE + SCOPE + TABLE.replace(parts[0], parts[1]), 2025);
        assertNull(r.note());
        assertNotEquals("candidate", r.status());
    }

    @Test
    void noteMustTieToBothColumnsInTheSameStatements() {
        for (String value : new String[]{"1,000.00", "1,400.00", "840.00", "1,306.00"}) {
            var r = BusinessNote.read(BASE.replace(value, "343.22") + SCOPE + TABLE, 2025);
            assertNotEquals("candidate", r.status());
        }
    }

    @ParameterizedTest
    @ValueSource(strings={"母公司财务报表附注", "本公司财务报表", "母公司利润表", "母公司报表附注（续）",
            "十、其他事项", "八、合并范围的变更", "第十一节 其他资料"})
    void aNewSectionEndsTheConsolidatedNotes(String stop) {
        assertNull(BusinessNote.read(BASE + SCOPE + stop + "\n" + TABLE, 2025).note());
    }

    @Test
    void theNumberingOfItemsInsideANoteRestartsAtOne() {
        var r = BusinessNote.read(BASE + SCOPE + "一、合营企业\n二、累计折旧\n三、减值准备\n四、账面价值\n" + TABLE, 2025);
        assertEquals("candidate", r.status());
        assertEquals("scope_or_title", BusinessNote.read(BASE + SCOPE + "一、母公司财务报表附注\n" + TABLE, 2025).status());
    }

    @Test
    void aCheckedSubheadingCanRefineTheTitleButCannotReverseThePeriods() {
        var a = GROUP.replace("61、营业收入和营业成本",
                "61、营业收入和营业成本\n(1). 营业收入和营业成本情况\n√适用 □不适用");
        assertEquals("candidate", BusinessNote.read(a, 2025).status());
        assertNull(BusinessNote.read(a.replace("√适用 □不适用", "□适用 √不适用"), 2025).note());
        assertNull(BusinessNote.read(a.replace("本期发生额", "上期发生额"), 2025).note());
    }

    @Test
    void onlyPassTheThreeEmptyFinancialRowsInOrder() {
        String blank = "利息收入\n已赚保费\n手续费及佣金收入\n";
        String full = GROUP.replace("二、营业总成本", blank + "二、营业总成本");
        assertEquals("candidate", BusinessNote.read(full, 2025).status());
        for (String gap : new String[]{"利息收入  120  120\n已赚保费\n手续费及佣金收入\n",
                "利息收入\n已赚保费\n", "已赚保费\n利息收入\n手续费及佣金收入\n",
                "利息收入\n已赚保费\n手续费及佣金收入\n母公司利润表\n", "担保收入\n", "利息收入\n\f已赚保费\n手续费及佣金收入\n"}) {
            assertNull(BusinessNote.read(full.replace(blank, gap), 2025).note());
        }
    }

    private static final String BREAK = "99\n\f示例股份有限公司 2025 年年度报告全文\n";

    @Test
    void printedFooterAndYearBannerCanBridgeOnePageOnly() {
        var note = BusinessNote.read(GROUP.replace("其他业务", BREAK + "其他业务"), 2025);
        assertEquals("candidate", note.status());
        assertEquals(3, note.note().first().page());
        assertEquals(4, note.note().second().page());
        assertEquals(4, note.note().sum().page());
        var cost = BusinessNote.read(GROUP.replace("二、营业总成本", BREAK + "二、营业总成本"), 2025);
        assertEquals("candidate", cost.status());
        assertEquals(2, cost.cost().page());
        for (String gap : new String[]{"\f", "99\n\f母公司利润表\n", "99\n\f示例公司 2024年年度报告\n",
                BREAK + BREAK, BREAK + "重述\n", "母公司报表\n" + BREAK}) {
            assertNull(BusinessNote.read(GROUP.replace("其他业务", gap + "其他业务"), 2025).note(), gap);
            assertNull(BusinessNote.read(GROUP.replace("其中：营业成本", gap + "其中：营业成本"), 2025).note(), gap);
        }
    }

    @Test
    void zeroFinanceCellsAndNestedEmployeeSchedulesAreNotFinancialRevenue() {
        String text = GROUP.replace("二、营业总成本", """
                利息收入 0.00 0.00
                已赚保费  0.00  0.00
                手续费及佣金收入
                二、营业总成本""")
                .replace("61、", "七、短期利润分享计划\n八、其他短期薪酬 1 2\n61、");
        assertEquals("candidate", BusinessNote.read(text, 2025).status());
        for (String values : new String[]{"0.00", "12.00 0.00", "199.00 1.00", "0.00 0.00 0.00"}) {
            assertNull(BusinessNote.read(text.replace("利息收入 0.00 0.00", "利息收入 " + values), 2025).note());
        }
    }

    @Test
    void repeatedItemAndRepeatedFiscalLabelsStayOut() {
        assertNull(BusinessNote.read(GROUP.replace("61、", "61、营业收入和营业成本\n61、"), 2025).note());
        assertNull(BusinessNote.read(GROUP.replace("本期发生额", "本期发生额 上期发生额\n本期发生额"), 2025).note());
    }
}
