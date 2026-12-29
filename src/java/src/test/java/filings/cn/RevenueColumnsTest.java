package filings.cn;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class RevenueColumnsTest {
    private static final String HEAD = "3、合并利润表\n单位：人民币千元\n项目 附注 2025年度  2024年度\n";
    private static final String ROW = "其中：营业收入  五、9  1,212.31   (1,103.0)";
    private RevenueColumns.Result read(String text) {
        return RevenueColumns.read(text, 2025);
    }

    @Test
    void recordsBothPrecisionsAndPhysicalCoordinates() {
        var r = read("preface\f\n" + HEAD + "\n营业总收入   1,345    1,555\n" + ROW);
        assertEquals("candidate", r.status());
        assertEquals(2, r.fact().page());
        assertEquals(2, r.title());
        assertEquals(4, r.years());
        assertEquals(7, r.fact().line());
        assertEquals("CNY", r.currency());
        assertEquals("1212310", r.fact().amount().toPlainString());
        assertEquals("10", r.fact().step().toPlainString());
        assertEquals("-1103000", r.prior().toPlainString());
        assertEquals("100", r.priorStep().toPlainString());
    }

    @ParameterizedTest
    @ValueSource(strings = {"（经重述）", "调整前  调整后", "前期差错更正", "上年重列"})
    void flagsNonOriginalHeaders(String label) {
        assertEquals("adjusted", read(HEAD + label + "\n" + ROW).status());
    }

    @Test
    void blocksRepeatedRowsEvenWhenCurrentValuesAgree() {
        String text = HEAD + ROW + "\f" + HEAD + ROW.replace("1,103.0", "1,103.1");
        assertEquals("candidate", Layout.extract(text, 2025).get(Layout.Field.revenue).status());
        assertEquals("repeated", read(text).status());
        assertEquals("conflict", read(text + "\n" + ROW.replace("1,212.31", "1,212.32")).status());
    }

    @Test
    void rejectsUnverifiedYearUnitAndScope() {
        assertEquals("split_page", read(HEAD + "\f" + ROW).status());
        assertEquals("unit_outside_header", read("人民币千元\n" + HEAD.replace("单位：人民币千元", "") + ROW).status());
        assertEquals("year_labels", read("2025年度合并利润表\n单位：元\n项目 本期金额 上期金额\n" + ROW).status());
        assertEquals("multi_scope", read("合并及银行利润表\n单位：人民币百万元\n本集团 本行\n"
                + "附注 2025年 2024年 2025年 2024年\n" + ROW + " 800 733").status());
        assertNull(read(HEAD.replace("2024年度", "2023年度") + ROW).fact());
        assertNull(read(HEAD + "币种：澳元\n" + ROW).fact());
    }

    @Test
    void rejectsSubstitutesAndMalformedAmounts() {
        assertEquals("label", read(HEAD + ROW.replace("营业收入", "营业收入合计")).status());
        assertNull(read(HEAD + ROW.replace("营业收入", "营业总收入")).fact());
        assertNull(read(HEAD + ROW.replace("1,103.0", "1,03.0")).fact());
        assertNull(read(HEAD + "母公司利润表\n" + ROW).fact());
        assertNull(read(HEAD + ROW.replace("1,103.0", "1,103.123")).fact());
        assertEquals("empty_text", read("\f").status());
        var zero = read(HEAD + ROW.replace("(1,103.0)", "0"));
        assertEquals("0", zero.prior().toPlainString());
        assertEquals("1000", zero.priorStep().toPlainString());
    }
}
