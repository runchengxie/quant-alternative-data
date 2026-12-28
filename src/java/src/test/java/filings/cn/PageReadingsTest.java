package filings.cn;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class PageReadingsTest {
    @TempDir Path dir;
    private static final String ID = "a".repeat(64);
    private static final String HEADER = "sha256,year,field,prior,status,heading_page,value_page,unit_page,currency,scale,displayed\n";
    private static final String CASH = ID + ",2024,ocf_net,empty_text,consolidated,1,1,2,CNY,6,-237\n";
    private final ByteArrayOutputStream bytes = new ByteArrayOutputStream();

    private int run(String group, String csv) throws Exception {
        byte[] payload = "\f\f".getBytes(java.nio.charset.StandardCharsets.UTF_8);
        Files.write(dir.resolve(ID + ".txt"), payload);
        String hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(payload));
        Path manifest = Files.writeString(dir.resolve("source.csv"),
                "code,year,group,sha256,layout_sha256,pages\n000123,2024," + group + "," + ID + "," + hash + ",2\n");
        Path pages = Files.writeString(dir.resolve("pages.csv"), HEADER + csv);
        bytes.reset();
        return StatementAudit.run(new String[]{"cn-statements", manifest.toString(), dir.toString(),
                        "--page-readings", pages.toString()},
                new PrintStream(bytes), new PrintStream(new ByteArrayOutputStream()));
    }

    @Test void currencyAndPrecisionCanComeFromAContinuationPage() throws Exception {
        String extra = ID + ",2024,total_assets,empty_text,consolidated,1,2,1,CNY,3,12.30\n";
        assertEquals(0, run("statements", CASH + extra));
        var lines = bytes.toString().lines().toList();
        assertEquals(3, lines.size());
        assertTrue(lines.contains(ID + ",2024,ocf_net,consolidated,-237000000,1000000"));
        assertTrue(lines.contains(ID + ",2024,total_assets,consolidated,12300,10"));
        assertEquals(0, run("statements", CASH.replace("6,-237", "0,-0.00")));
        assertTrue(bytes.toString().lines().anyMatch(s -> s.endsWith(",0.00,0.01")));
    }

    @Test void withholdAmountsWhenScopeOrCaptionIsUnclear() throws Exception {
        String uncertain = ID + ",2024,net_profit,empty_text,scope,1,,,,,\n";
        assertEquals(0, run("both", CASH.replace("consolidated","caption") + uncertain));
        assertTrue(bytes.toString().lines().anyMatch(s -> s.endsWith("caption,,")));
        assertTrue(bytes.toString().lines().anyMatch(s -> s.endsWith("scope,,")));
        assertFalse(bytes.toString().contains("237"));
        assertEquals(1, run("both", CASH.replace("consolidated","scope")));
    }

    @Test void noPartialResultsForWrongDocumentPriorPageOrUnit() throws Exception {
        for (String wrong : new String[]{"", CASH+CASH, CASH.replace(ID,"b".repeat(64)),
                CASH.replace("2024","2025"), CASH.replace("empty_text","row"),
                CASH.replace("empty_text","candidate"), CASH.replace("CNY","EUR"),
                CASH.replace("-237","-2e5"), CASH.replace("ocf_net","revenue"),
                CASH.replace("1,1,2","1,1,3"), CASH.replace("1,1,2","2,1,2"),
                CASH.replace(",6,",",2,"), CASH.replace("-237","1.234"), CASH.replace("-237","-237,")}) {
            assertEquals(1, run("both", wrong), wrong);
            assertEquals(0, bytes.size());
        }
        assertEquals(1, run("income", CASH));
    }
}
