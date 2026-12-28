package filings.us;

import com.fasterxml.jackson.core.JsonFactory;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static filings.us.Statements.Metric.*;
import static org.junit.jupiter.api.Assertions.*;

class SecPanelTest {
    @TempDir Path dir;
    static final String HEADER = "cik,sic,accession,form,report,filed,accepted,xbrl,audit\n";
    static final String ROW = "0000000007,2810,0000000007-21-000003,10-K,2020-12-31,2021-02-01,2021-02-01T19:30:00Z,1,verified\n";
    static final String SAMPLE = """
        {"cik":7,"facts":{"us-gaap":{"NetIncomeLoss":{"units":{
          "USD":[
            {"accn":"0000000007-21-000003","form":"10-K","fy":2020,"fp":"FY","start":"2020-01-01","end":"2020-12-31","filed":"2021-02-01","val":39},
            {"accn":"0000000007-21-000004","form":"10-K/A","fy":2020,"fp":"FY","start":"2020-01-01","end":"2020-12-31","filed":"2021-02-01","val":45},
            {"accn":"0000000007-22-000005","form":"10-K","fy":2021,"fp":"FY","start":"2020-01-01","end":"2020-12-31","filed":"2022-02-01","val":46}
          ],
          "EUR":[{"accn":"0000000007-21-000003","form":"10-K","fy":2020,"fp":"FY","start":"2020-01-01","end":"2020-12-31","filed":"2021-02-01","val":56}]
        }}}}}
        """;

    void put(String cik, String statement) throws Exception {
        String name = "CIK" + cik + ".json";
        Path file = Files.writeString(dir.resolve(name), statement);
        String digest = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(file)));
        Files.writeString(dir.resolve(name + ".meta"), """
                {"url":"https://data.sec.gov/api/xbrl/companyfacts/%s","bytes":%d,
                 "sha256":"%s","received_at":"2026-12-26T00:00:00Z"}
                """.formatted(name, Files.size(file), digest));
    }

    @Test void twoCiksCanShareOneAccessionButNotOneAmount() throws Exception {
        var index = Files.writeString(dir.resolve("index.csv"), HEADER + ROW + ROW.replace("0000000007,", "0000000008,"));
        put("0000000007", SAMPLE);
        put("0000000008", SAMPLE.replace("\"cik\":7", "\"cik\":8").replace(":39}", ":88}"));
        var rows = SecPanel.build(SecPanel.read(index),dir);
        assertEquals(22, rows.size());
        assertEquals("missing", rows.getFirst().choice().status());
        assertEquals(new BigDecimal("39"), rows.get(5).values().get(PROFIT));
        assertEquals(new BigDecimal("88"), rows.get(16).values().get(PROFIT));
        assertNull(rows.get(5).values().get(ASSETS));
    }

    @Test void separateCashRunPreservesXbrlSignAndOriginalScope() throws Exception {
        var index = Files.writeString(dir.resolve("i.csv"), HEADER+ROW);
        var input = SAMPLE.replace("NetIncomeLoss","IncreaseDecreaseInInventories").replace(":39}",":-39}");
        put("0000000007", input);
        var cash = new ByteArrayOutputStream();
        assertEquals(0,Vintages.run(new String[]{"us-sec",index.toString(),dir.toString(),"--cash"},
                new PrintStream(cash),System.err));
        var lines = cash.toString().lines().toList();
        assertTrue(lines.getFirst().endsWith(",inventory,receivables,payables,conflicts"));
        assertEquals(12,lines.size());
        assertTrue(lines.get(6).endsWith(",-39,,,"),lines.get(6));
        var standard = new ByteArrayOutputStream();
        SecPanel.run(index,dir,new PrintStream(standard));
        assertFalse(standard.toString().contains("-39"));
        assertFalse(standard.toString().contains("inventory"));
    }

    @Test void receiptMismatchNeverLeavesPartialOutput() throws Exception {
        var index = Files.writeString(dir.resolve("i.csv"), HEADER+ROW);
        put("0000000007", SAMPLE);
        Files.writeString(dir.resolve("CIK0000000007.json"), SAMPLE.replace(":39}",":40}"));
        var body = new ByteArrayOutputStream();
        var err = new ByteArrayOutputStream();
        assertEquals(2,Vintages.run(new String[]{"us-sec",index.toString(),dir.toString()},
                new PrintStream(body),new PrintStream(err)));
        assertEquals(0,body.size());
        assertTrue(err.toString().contains("checksum"));
    }

    @Test void wrongCikOrDuplicateAccessionStops() throws Exception {
        var file = Files.writeString(dir.resolve("index.csv"), HEADER+ROW+ROW);
        assertThrows(IllegalArgumentException.class, ()->SecPanel.read(file));
        try (var parser = new JsonFactory().createParser(SAMPLE)) {
            assertThrows(IOException.class, ()->CompanyFacts.decode(parser, "0000000001", Map.of()));
        }
    }
}
