package filings.exits;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

class NoticeAuditTest {
    @TempDir Path dir;
    static final String POSITIONS = "study,year,symbol,side,entry,target,initial,original,listed,delisted\n";
    static final String POSITION = "cash,2020,600000.SH,high,20210601,20220601,10,,20180101,20220529\n";
    static final String HEADER = "symbol,delisted,form,board_code,source_date,announced_start,alternate_delisted\n";
    static final String NOTICE = "600000.SH,20220529,transfer_notice,400002,20220605,20220610,20220530\n";

    private String invoke(String input, String register, int status) throws Exception {
        var p = Files.writeString(dir.resolve("positions.csv"), POSITIONS + input);
        var r = Files.writeString(dir.resolve("register.csv"), HEADER + register);
        var output = new ByteArrayOutputStream();
        int actual = NoticeAudit.run(new String[]{"cn-notices", p.toString(), r.toString()},
                new PrintStream(output), new PrintStream(new ByteArrayOutputStream()));
        assertEquals(status, actual);
        return output.toString().strip();
    }

    @Test void readsOriginalRowsOncePerStockAndDayAndExportsOnlyCounts() throws Exception {
        String repeated = POSITION.replace("cash","rd").replace("high","low");
        String result = invoke(POSITION + repeated, NOTICE, 0);
        assertEquals("""
                {"delisted":1,"unreviewed":0,"board_codes":1,"date_conflicts":1,"sources_later":1,"announced_starts":1,"starts_later":1}""", result);
    }

    @Test void includesTheTargetDayAndDoesNotCountOtherMissingQuotes() throws Exception {
        String other = POSITION.replace("600000","600001").replace("20220529","");
        String missing = POSITION.replace("600000","600002");
        String result = invoke(POSITION + other + missing, NOTICE
                .replace("20220605","20220531").replace("20220610","20220601"), 0);
        assertTrue(result.contains("\"delisted\":2,\"unreviewed\":1"));
        assertTrue(result.contains("\"starts_later\":0"));
        String onTarget = NOTICE.replace("20220530","20220601").replace("transfer_notice","registration")
                .replace("20220610","");
        assertTrue(invoke(POSITION,onTarget,0).contains("\"date_conflicts\":1"));
    }

    @Test void noPartialOutputForMismatchedEvents() throws Exception {
        for (var bad : new String[]{NOTICE+NOTICE, NOTICE.replace("20220530","20220602"),
                NOTICE.replace("20220530","20210601"), NOTICE.replace("20220529","20220528"),
                NOTICE.replace("20220610","20220529"), NOTICE.replace("400002","600000"),
                NOTICE.replace("20220605","20220229"), NOTICE.replace("transfer_notice","election")}) {
            assertEquals("",invoke(POSITION,bad,2));
        }
        for (String bad : new String[]{POSITION+POSITION, POSITION.replace("10,,","10,1,"),
                POSITION + POSITION.replace("cash","rd").replace("20220529","20220531")}) {
            assertEquals("",invoke(bad,NOTICE,2));
        }
    }
}
