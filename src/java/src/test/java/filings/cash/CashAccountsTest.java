package filings.cash;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class CashAccountsTest {
    @TempDir Path folder;
    private static final String HEADER = "id,end,published,unit,basis,earnings,inventory,receivables," +
            "payables,ocf,earnings_page,changes_page,cash_page,document\n";
    private static final String YEAR = "tagen,2023-12-31,2024-04-17,CNY,net,11.23,-9.02,2.02,-4.09,12.56," +
            "162,163,163,https://static.cninfo.com.cn/finalpage/2024-04-17/1219637253.PDF\n";
    private static final String NEXT = "tagen,2024-12-31,2025-04-22,CNY,net,0.00,12.04,2.02,0.01,1.23," +
            "177,177,177,https://static.cninfo.com.cn/finalpage/2025-04-22/1223189112.PDF\n";
    private final ByteArrayOutputStream bytes = new ByteArrayOutputStream();

    private int run(String csv) throws Exception {
        Path path = Files.writeString(folder.resolve("cash.csv"), HEADER + csv);
        bytes.reset();
        return CashAccounts.run(new String[]{"cash-accounts", path.toString()},
                new PrintStream(bytes), new PrintStream(new ByteArrayOutputStream()));
    }

    @Test void originalYuanAndChangesRemainExactToOneFen() throws Exception {
        assertEquals(0, run(YEAR+NEXT));
        var js = bytes.toString();
        assertTrue(js.startsWith("export const cashAccounts = ["));
        assertTrue(js.contains("\"amounts\":[1123,-902,202,-409,1242,1256]"));
        assertTrue(js.contains("\"change\":null"));
        assertTrue(js.contains("\"change\":[-1123,2106,0,410,-2526,-1133]"));
    }

    @Test void neverCompareAcrossIssuersOrTreatMissingAsZero() throws Exception {
        String japan = "nintendo,2024-03-31,2024-06-28,JPY_m,pretax,101,-18,5,1,100," +
                "54,54,54,https://www.nintendo.co.jp/ir/pdf/2024/security_q2403.pdf\n";
        assertEquals(0, run(YEAR+japan));
        assertEquals(2, bytes.toString().split("\"change\":null",-1).length-1);
        assertTrue(bytes.toString().contains("\"amounts\":[101,-18,5,1,11,100]"));
        assertEquals(1, run(YEAR + japan.replace(",-18,",",,")));
        assertEquals(1, run(YEAR + japan.replace(",-18,",",-18.0,")));
        assertEquals(1, run(YEAR + japan + NEXT));
    }

    @Test void rejectUnsafeIntermediateTotalsEvenWhenTheFinalValueIsSafe() throws Exception {
        String high = "90071992547409.91";
        String running = YEAR.replace("11.23,-9.02,2.02,-4.09",high + ",0.01,-0.02,0.00");
        String subtotal = YEAR.replace("11.23,-9.02,2.02,-4.09","-1.00," + high + ",0.01,-0.02");
        String delta = NEXT.replace("0.00,12.04,2.02,0.01","0.25,-1.00,0.00,1.99");
        for (String csv : new String[]{running, subtotal, YEAR.replace("11.23,-9.02,2.02,-4.09",
                high + ",-0.01,0.00,0.00") + delta}) {
            assertEquals(1, run(csv));
            assertEquals(0, bytes.size());
        }
    }

    @Test void invalidInputNeverPublishesAPartialSeries() throws Exception {
        for(String wrong : new String[]{"", YEAR+YEAR, NEXT+YEAR, YEAR+NEXT.replace("2024-12","2025-12"),
                YEAR.replace("2024-04-17","2025-04-17"),YEAR.replace("2024-04-17","2023-12-31"),
                YEAR.replace("1219637253.PDF","1234567890.html"),YEAR.replace("cninfo","elsewhere"),
                YEAR.replace("/2024-04-17/","/2024-04-18/"),YEAR.replace("tagen","lenovo"),
                YEAR.replace(",163,",",0,"),YEAR.replace("net","pretax"),YEAR.replace("CNY","JPY_m"),
                YEAR.replace("11.23","1E2"),YEAR.replace("11.23","0.001"),
                YEAR.replace("11.23","90071992547409.92"),YEAR.replace("11.23","-90071992547409.91"),
                YEAR+NEXT.replace("0.00","")}) {
            assertEquals(1, run(wrong), wrong);
            assertEquals(0,bytes.size());
        }
    }
}
