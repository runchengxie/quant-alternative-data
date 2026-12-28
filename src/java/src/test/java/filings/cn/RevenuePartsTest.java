package filings.cn;

import static org.junit.jupiter.api.Assertions.*;

import java.math.BigDecimal;
import org.junit.jupiter.api.Test;

class RevenuePartsTest {
    private static String row(String label, String a, String b) {
        return String.format("%-26s%18s%18s%n", label, a, b).stripTrailing() + "\n";
    }

    private static String report(String revenue) {
        return "合并利润表\n2024 年度\n单位：人民币元\n项目 注释号 本期数 上年同期数\n"
                + row("一、营业总收入", "2,100.50", "1,300.00")
                + revenue
                + row("利息收入 2", "100.50", "100.00")
                + row("已赚保费", "", "")
                + row("手续费及佣金收入", "", "")
                + row("二、营业总成本", "1,200.00", "1,000.00")
                + "\f";
    }

    private static RevenueParts.Result parse(String text) {
        var total = Layout.extract(text, 2024).get(Layout.Field.total_revenue).fact();
        return RevenueParts.check(text, total);
    }

    @Test
    void onlyUsesAPrintedLineUnderTheCorrectTotal() {
        var text = report(row("其中：营业收入 1", "2,000.00", "1,200.00"));
        assertNull(Layout.extract(text, 2024).get(Layout.Field.revenue).fact());
        var r = parse(text);
        assertEquals("balanced", r.status());
        assertEquals(new BigDecimal("2000.00"), r.revenue().value());
        assertEquals(6, r.revenue().line());
        assertEquals(new BigDecimal("100.50"), r.interest().value());
        assertNull(r.premium().value());
        assertNull(r.fees().value());
        assertNull(parse(text.replace("注释号", "")).revenue());
        assertEquals("no_total", parse(text.replace("合并利润表", "母公司利润表")).status());
        assertEquals("no_total", parse(text.replace("人民币元", "港元")).status());
        assertEquals("no_total", parse(text.replace("2024 年度", "2023 年度")).status());
    }

    @Test
    void alignsASinglePrintedCellAndNeverFillsTheOtherColumn() {
        var text = report(row("其中：营业收入 （十六）", "2,000.00", ""));
        var result = parse(text);
        assertEquals("balanced", result.status());
        assertEquals(new BigDecimal("2000.00"), result.revenue().value());
        assertEquals("balanced",
                parse(report(row("其中：营业收入 十、七、61", "2,000.00", ""))).status());
        assertEquals("empty_revenue", parse(report(row("其中：营业收入", "", ""))).status());
        for (String line : new String[] {
                row("其中：营业收入 （十六）", "", "2,000.00"),
                row("其中：营业收入", "1", "2,000.00"),
                "其中：营业收入 1 2,000.00\n",
                row("其中：营业收入(1)", "2,00.00", ""),
                row("其中：营业收入", "2,000.00", "???")
        }) assertNull(parse(report(line)).revenue(), line);
    }

    @Test
    void preservesBlankValuesSignsAndUnits() {
        String text = report(row("其中：营业收入 十、七、61", "2,000.00", "1,200.00"))
                .replace("人民币元", "人民币千元")
                .replace("2,100.50", "1,889.50")
                .replace(row("利息收入 2", "100.50", "100.00"),
                        row("利息收入 2", "(100.50)", "100.00"))
                .replace("手续费及佣金收入\n", row("手续费及佣金收入", "-10.00", "1.00"));
        var r = parse(text);
        assertEquals("balanced", r.status());
        assertEquals(0, r.revenue().value().compareTo(new BigDecimal("2000000")));
        assertEquals(0, r.interest().value().compareTo(new BigDecimal("-100500")));
        assertEquals(0, r.fees().value().compareTo(new BigDecimal("-10000")));
        assertNull(r.premium().value());
        assertEquals("unbalanced", parse(text.replace("1,889.50", "1,889.51")).status());
    }

    @Test
    void noAmountIsInferredForAnEmptyLineOrANearbyBusinessLabel() {
        String empty = report(row("其中：营业收入", "", ""))
                .replace("利息收入 2", "利息收入 七（六十五）");
        assertEquals("empty_revenue", parse(empty).status());
        String main = report(row("其中：主营业务收入", "1,900.00", "1,100.00"))
                .replace("二、营业总成本",
                        row("其他业务收入", "100.00", "100.00") + "二、营业总成本");
        assertEquals("main_business", parse(main).status());
    }

    @Test
    void stopsOnDifferentLabelsSectionsAndAmbiguousRows() {
        var text = report(row("其中：营业收入", "2,000.00", "1,200.00"));
        for (String changed : new String[] {
                text.replace("其中：营业收入", "其中：主营业务收入"),
                text.replace("其中：营业收入", "其中：营业收入合计"),
                text.replace("其中：营业收入", "其中：营业收入增速"),
                text.replace("其中：营业收入", "母公司利润表\n其中：营业收入"),
                text.replace("其中：营业收入", "其中：营业收入 7\n其中：营业收入"),
                text.replace("利息收入", "利息净收入"),
                text.replace("已赚保费", "已赚保费\f"),
                text.replace("二、营业总成本", "二、其他项目"),
                text.replace("手续费及佣金收入", "已赚保费"),
                text.replace("已赚保费", "已赚保费 5")
        }) assertNull(parse(changed).revenue(), changed);
    }
}
