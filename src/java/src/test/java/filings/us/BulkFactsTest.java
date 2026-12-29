package filings.us;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

class BulkFactsTest {
    @TempDir Path folder;
    private final ByteArrayOutputStream output = new ByteArrayOutputStream();

    void archive(String input) throws Exception {
        var zip = folder.resolve("companyfacts.zip");
        try (var stream = new ZipOutputStream(Files.newOutputStream(zip))) {
            stream.putNextEntry(new ZipEntry("CIK0000000007.json"));
            stream.write(input.getBytes(java.nio.charset.StandardCharsets.UTF_8));
        }
        var hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(zip)));
        Files.writeString(folder.resolve("companyfacts.meta"), """
                {"url":"https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip",
                 "bytes":%d,"sha256":"%s","received_at":"2026-12-28T11:47:40.815143+00:00"}
                """.formatted(Files.size(zip),hash));
    }

    int run(String index) throws Exception {
        output.reset();
        var file = Files.writeString(folder.resolve("index.csv"), SecPanelTest.HEADER+index);
        return Vintages.run(new String[]{"us-sec",file.toString(),folder.toString(),"--bulk-cash"},
                new PrintStream(output), new PrintStream(new ByteArrayOutputStream()));
    }

    @Test void extractOriginalSignsAndRetainMissingYears() throws Exception {
        archive(SecPanelTest.SAMPLE.replace("NetIncomeLoss","IncreaseDecreaseInInventories"));
        assertEquals(0,run(SecPanelTest.ROW));
        var lines = output.toString().lines().toList();
        assertEquals(11,lines.size());
        assertTrue(lines.getFirst().endsWith(",profit,assets,ocf,inventory,receivables,payables,conflicts"));
        assertTrue(lines.get(5).endsWith("2026-12-28T11:47:40.815143+00:00,,,,39,,,"));
        assertTrue(lines.get(1).contains(",2016,missing,"));
    }

    @Test void noPartialPanelForMissingMemberWrongIdentityOrMutatedArchive() throws Exception {
        archive(SecPanelTest.SAMPLE);
        assertEquals(2,run(SecPanelTest.ROW + SecPanelTest.ROW.replace("0000000007,", "0000000008,")));
        assertEquals(0,output.size());
        archive(SecPanelTest.SAMPLE.replace("\"cik\":7","\"cik\":9"));
        assertEquals(2,run(SecPanelTest.ROW));
        assertEquals(0,output.size());
        archive(SecPanelTest.SAMPLE);
        var meta = folder.resolve("companyfacts.meta");
        Files.writeString(meta,Files.readString(meta).replaceAll("[0-9a-f]{64}","0".repeat(64)));
        assertEquals(2,run(SecPanelTest.ROW));
        assertEquals(0,output.size());
    }
}
