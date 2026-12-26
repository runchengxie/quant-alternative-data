package filings.exits;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

class ExitAuditTest {
    @TempDir Path dir;
    static final String HEADER = "study,year,symbol,side,entry,target,initial,original,listed,delisted\n";
    static final String HIGH = "cash,2020,000001.SZ,high,20210601,20220601,10,0,20110101,\n";
    static final String LOW = "cash,2020,600002.SH,low,20210601,20220601,10,0.1,20110101,\n";
    static final String DATA = """
            symbol,target,offset,day,present,volume,close,high,low,factor,up,down
            000001.SZ,20220601,0,20220601,1,123,10,10,10,1,11,9
            600002.SH,20220601,0,20220601,1,123,11,11,11,1,11,9
            """;

    @Test void reusesSameQuoteAcrossStudiesWithOppositeSides() throws Exception {
        String pair = HIGH+LOW;
        String second = pair.replace("cash","rd").replace("high","tmp").replace("low","high").replace("tmp","low");
        Files.writeString(dir.resolve("positions.csv"), HEADER+pair+second);
        Files.writeString(dir.resolve("quotes.csv"),DATA);
        var results = ExitAudit.reconcile(dir);
        assertEquals(4,results.size());
        assertEquals(ExitWindow.Limit.one_price,results.get(1).atTarget());
        assertEquals(ExitWindow.Limit.away,results.getLast().atTarget());
    }

    @Test void noOutputOnDuplicatedOrMissingPositionOrInvalidMarketDate() throws Exception {
        for (var bad : new String[]{HIGH+HIGH, HIGH, HIGH+LOW.replace("20220601","20220602"),
                                    HIGH+LOW.replace("0.1,","0.3,")}) {
            Files.writeString(dir.resolve("positions.csv"), HEADER+bad);
            Files.writeString(dir.resolve("quotes.csv"), DATA);
            var buffer = new ByteArrayOutputStream();
            assertEquals(2, ExitAudit.run(new String[]{"cn-exits",dir.toString()},
                    new PrintStream(buffer), new PrintStream(new ByteArrayOutputStream())));
            assertEquals(0,buffer.size());
        }
    }
}
