package filings.hk;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

final class ReportWindowTest {
    @TempDir Path temp;
    static final String BASE = "https://www1.hkexnews.hk/listedco/listconews/sehk/";

    String item(String end, String posted, String title, String link) {
        return "[\"00123\",\"" + end + "\",\"" + posted + "\",\"" + title + "\",\"" + link + "\"]";
    }

    String entry(int year, String label) {
        return item(year + "-03-31", year + "-06-28", "例子(00123,80123) - [年報]" + label,
                BASE + year + "/0628/" + year + "062801234_c.pdf");
    }

    String audit(int expected, String... lines) throws Exception {
        var file = Files.write(temp.resolve("examples.jsonl"), List.of(lines));
        var out = new ByteArrayOutputStream();
        var err = new ByteArrayOutputStream();
        int code = ReportWindow.run(new String[]{"hk-report-window",file.toString()},
                                    new PrintStream(out), new PrintStream(err));
        assertEquals(expected, code, err::toString);
        assertFalse((err.toString()+out).contains("example-private"));
        if (code != 0) assertEquals(0, out.size());
        return out.toString();
    }

    @Test void chineseAndFiscalRanges() {
        for (String label : List.of("二零二四年年報", "二〇二四年度报告", "二○二四年报", "二O二四年报",
                "二零二三╱二零二四年年报", "２０２３／２４ 年報", "2023–24 Annual Report",
                "2024 年報 (2,019KB, PDF)", "Annual Report 2024 (2021 KB, PDF)")) {
            assertEquals("candidate", Title.status("00123", 2024, "例子（00123）-[年報]" + label), label);
        }
        assertEquals("other_year", Title.status("00123", 2024, "(00123) 2023年報"));
        assertEquals("ticker", Title.status("00123", 2024, "(80123)2024年報"));
        assertEquals("ticker", Title.status("00123", 2024, "(100123)2024年報"));
        assertEquals("ticker", Title.status("00123", 2024, "(80123)2024年報 (00123KB,PDF)"));
        assertEquals("ticker", Title.status("00123", 2024, "例子 (80123) [年報]2024年報 00123"));
        assertEquals("candidate", Title.status("00123", 2024, "例子（80123、00123）[年報]2024年報"));
        assertEquals("ticker", Title.status("00123", 2024, "(80123) [年報]2024年報 (00123)"));
        assertEquals("ticker", Title.status("00700", 2024, "二零二四年報告.pdf"));
        assertEquals("candidate", Title.status("00700", 2024, "(00700) 二零二四年報告.pdf"));
    }

    @Test void aFileSizeCategoryOrDuplicateCannotSupplyAYear() {
        for (String label : List.of("年报 (2024 KB, PDF)", "年報", "2024年可持续发展报告", "2024年報摘要",
                "2024年报更正", "2024年报1", "中期業績 2024 年報", "2024年報(修訂版)", "2024年報(附2050願景)",
                "2022/24年報", "2023/2025 annual report", "2024年報通知函", "2024年度报告（第二册）",
                "2024年報 (Part II)", "2024年報（修订）", "2024年報(一)", "２０２４年度报告(01/02)")) {
            assertNotEquals("candidate", Title.status("00123", 2024, "(00123) - [年報]" + label), label);
        }
        assertNotEquals("candidate", Title.status("02024", 2024, "Example (02024) Annual Report"));
        assertNotEquals("candidate", Title.status("00123", 2024, "(00123)(取消)[年报]2024年报"));
    }

    @Test void exactFourYearChainAndDuplicates() throws Exception {
        var a = entry(2022,"2021/22 年報");
        var b = entry(2023,"2022/23 年報");
        var c = entry(2024,"二零二四年報");
        var d = entry(2025,"2025年報");
        var all = audit(0, d, b, c, a);
        assertEquals(1, all.lines().filter(r -> r.endsWith(",true")).count());
        assertTrue(all.contains("3,00123,2024-03-31,2024-06-28,candidate,true"));
        for (String[] broken : List.of(new String[]{a,c,d},new String[]{a,b,c},new String[]{a,b,c,d,c},
                new String[]{a,b,c,d.replace("03-31","04-30")},new String[]{a,b,c,d.replace("00123","00023")})) {
            assertFalse(audit(0,broken).contains(",true"));
        }
        var revised = audit(0, a,b,c,d,c.replace("年報","年報更正"));
        assertTrue(revised.contains("multiple"));
        assertFalse(revised.contains(",true"));
        assertEquals(2, audit(0,c,c).lines().filter(v->v.contains(",multiple,")).count());
    }

    @Test void noNetworkAndStrictCalendarAndPaths() throws Exception {
        String title = "Example (00123) 2024 Annual report";
        String url = BASE + "2024/0831/2024083100123_c.pdf";
        String ok = item("2024-03-31","2024-08-31",title,url);
        assertTrue(audit(0,ok).contains("candidate"));
        assertTrue(audit(0,ok.replace("2024-08-31","2024-09-01")).contains("timing"));
        assertTrue(audit(0,ok.replace("2024-08-31","2024-03-31")).contains("timing"));
        assertTrue(audit(0,ok.replace("03-31","03-30")).contains("timing"));
        for (String bad : List.of(url+"?x=1",url+"#page=4",url.replace("www1.","www1.@"),
                url.replace("hk/","hk.example/"),url.replace("hk/","hk:443/"),url.replace("0831/","0830/"),
                url.replace("0831/","0831/../"),url.replace("0831/","0831/400/"),url.replace("0831/","0831/%2f"),
                url.replace("20240831","20240830"),"file:///example-private.pdf")) {
            assertTrue(audit(0,item("2024-03-31","2024-08-31",title,bad)).contains("link"),bad);
        }
        var historic = item("2018-12-31","2019-03-20","(00123) 2018年報",
                "http://www3.hkexnews.hk/listedco/listconews/sehk/2019/0320/LTN20190320001_C.PDF");
        assertTrue(audit(0,historic).contains("candidate"));
        assertFalse(audit(0,historic).contains("http"));
    }

    @Test void stopWithoutPartialOutputOnMalformedInput() throws Exception {
        var ok = entry(2023,"2023年報");
        for (String invalid : List.of("[]", "", "example-private",ok+" []",ok.replace("00123","123"),
                ok.replace("03-31","02-31"),ok.replace("\"00123\"","123"),
                ok.replace("年報","\\nexample-private"),ok.substring(0,ok.length()-1)+",null]")) {
            audit(2,ok,invalid);
        }
        audit(2);
    }
}
