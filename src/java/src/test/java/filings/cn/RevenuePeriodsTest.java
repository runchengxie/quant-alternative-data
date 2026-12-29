package filings.cn;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class RevenuePeriodsTest {
    static final String HEADER = "3、合并利润表\n2025年度\n单位：人民币千元\n";
    static final String RELATIVE = "项目   附注五  本期金额  上期金额\n";
    static final String YEARS = "项目   附注五  2025年度  2024年度\n";
    static final String ROW = "一、营业总收入   345,678.90  12.00\n其中：营业收入 （十一）  123,456.70  10.0\n";
    static final String NEXT = "212\n\f示例公司 2025 年年度报告全文\n";

    @Test void previousPeriodRequiresASeparateAnnualAnchor() {
        var r = RevenuePeriods.read(HEADER+RELATIVE+ROW, 2025);
        assertEquals("relative",r.basis());
        String caption = HEADER.replace("单位：人民币千元","（除特别注明外，金额单位均为人民币千元）");
        assertEquals("relative",RevenuePeriods.read(caption+RELATIVE+ROW,2025).basis());
        assertNull(RevenuePeriods.read(caption.replace("注明外","注明调整")+RELATIVE+ROW,2025).result().fact());
        assertEquals("candidate",r.result().status());
        assertEquals("CNY",r.result().currency());
        assertEquals("123456700",r.result().fact().amount().toPlainString());
        assertEquals("10000",r.result().prior().toPlainString());
        assertEquals("100",r.result().priorStep().toPlainString());
        for (var year : new String[]{"2025年1—12月","2025年1月1日至2025年12月31日","2025年12月31日止年度"})
            assertEquals("relative", RevenuePeriods.read(HEADER.replace("2025年度",year)+RELATIVE+ROW,2025).basis());
        for (var year : new String[]{"","2024年度","2025年","2025年1—9月","2025年12月31日",
                "2025年1月1日至2026年12月31日","2025年度上半年"})
            assertNull(RevenuePeriods.read(HEADER.replace("2025年度",year)+RELATIVE+ROW,2025).result().fact(),year);
    }

    @Test void repeatedHeaderMustBeIdenticalOnTheNextPage() {
        var r = RevenuePeriods.read(HEADER+YEARS+NEXT+YEARS+ROW,2025);
        assertEquals("repeated",r.basis());
        assertEquals(2,r.result().yearPage());
        assertEquals(2,r.result().fact().page());
        for(var part:new String[]{NEXT+YEARS.replace("2024","2023"),NEXT+RELATIVE,YEARS,
                NEXT+"\f"+YEARS,NEXT+"更正\n"+YEARS,NEXT.replace("2025","2024")+YEARS})
            assertNull(RevenuePeriods.read(HEADER+YEARS+part+ROW,2025).result().fact());
    }

    @Test void keepScopeNotesAndUnitUnambiguous() {
        String direct = "合并利润表\n编制单位：示例公司 2025年度 单位：元\n"+YEARS
                +"一、营业收入 七、（六十一）1  200.00  180.00\n";
        assertEquals("years",RevenuePeriods.read(direct,2025).basis());
        for(String bad:new String[]{direct+direct,direct.replace("合并","合并及母公司"),
                direct.replace("附注五",""),direct.replace("（六十一）1","(99.2)"),
                direct.replace("单位：元","单位：美元"),direct.replace("单位：元","单位：元\n单位：千元"),
                direct.replace("200.00","200.00 34.00"),direct.replace("2024年度","2024年度（已调整）"),
                direct.replace("营业收入","营业总收入"),
                direct.replace("2025年度 单位","2024年度 单位")}) {
            assertNull(RevenuePeriods.read(bad,2025).result().fact(),bad);
        }
    }
    @Test void noRelativeColumnsOnAnotherPageOrMixedPeriods() {
        for (String part : new String[]{RELATIVE+NEXT, RELATIVE+YEARS, RELATIVE+RELATIVE,
                RELATIVE.replace("上期金额","上期数"),RELATIVE.replace("本期金额","上期金额"),
                RELATIVE+"其中：营业收入  123  12  34  56\n"}) {
            assertNull(RevenuePeriods.read(HEADER+part+ROW,2025).result().fact());
        }
    }

    @Test void aThirdNumericTokenRequiresAPrintedNoteColumn() {
        String row = ROW.replace("（十一）", "6");
        String labels = RELATIVE.replace("附注五", "注释号");
        assertEquals("relative", RevenuePeriods.read(HEADER + labels + row, 2025).basis());
        assertNull(RevenuePeriods.read(HEADER + labels.replace("注释号", "") + row, 2025).result().fact());
        assertNull(RevenuePeriods.read(HEADER + labels + row.replace(" 6 ", " 6.5 "), 2025).result().fact());
    }
}
