package filings;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class LinkAuditTest {
    @TempDir Path root;
    Path inventory;
    Path sources;
    String row;
    String prefix;
    final ByteArrayOutputStream log = new ByteArrayOutputStream();

    @BeforeEach void input() throws Exception {
        var pdf = Files.writeString(root.resolve("123.pdf"), "%PDF-1.5 example");
        String digest = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(pdf)));
        inventory = root.resolve("registry.csv");
        sources = root.resolve("sources.csv");
        prefix = "code,year,url,sha256";
        row = "000111,2021,https://static.cninfo.com.cn/finalpage/2022-04-11/123.PDF," + digest;
        Files.writeString(inventory, prefix + "\n" + row + "\n");
        rows(row + ",9,links,宏图|A1");
    }

    private void rows(String content) throws IOException {
        Files.writeString(sources, prefix + ",page,kind,labels\n" + content + "\n");
    }

    private int run(LinkAudit.PageReader reader) {
        return LinkAudit.run(new String[]{"cn-links", inventory.toString(), root.toString(), sources.toString()},
                new PrintStream(log), new PrintStream(log), reader);
    }

    @Test void readsOnlyTheCitedPageAndCountsLabelsAfterNormalization() throws IOException {
        assertEquals(0, run((file, page) -> {
            assertEquals(root.toRealPath().resolve("123.pdf"), file);
            assertEquals(9, page);
            return "宏  \n图 Ａ１";
        }));
        assertTrue(log.toString().contains("links=2 context=0 missing=0"));
        assertFalse(log.toString().contains("宏图"));
    }

    @Test void doesNotPublishTextOrTreatContextAsAnEdge() throws IOException {
        rows(row + ",27,context,宏图|A1");
        assertEquals(1, run((file, page) -> "宏图 other details"));
        assertTrue(log.toString().contains("links=0 context=2 missing=1"));
        assertFalse(log.toString().contains("other details"));
    }

    @Test void checksTheArchiveBeforeOpeningThePage() throws IOException {
        Files.writeString(root.resolve("123.pdf"), "replaced");
        assertEquals(2, run((file, page) -> fail("opened a modified PDF")));
    }

    @Test void rejectsUnmatchedIdentitiesAndEmptyOrRepeatedLabels() throws IOException {
        for (String bad : new String[]{row.replace("000111","000112"), row.replace("2021,","2020,"),
                row.replace("04-11","04-10"), row.replace("123.PDF","122.PDF")}) {
            rows(bad + ",1,links,label");
            assertEquals(2, run((file,page) -> fail("bad identity")));
        }
        for (String suffix : new String[]{"0,links,X", "1,unknown,X","4,links,","5,links,A|",
                "3,links,X|Ｘ", "1,links,X\n"+row+",2,links,X"}) {
            rows(row+","+suffix);
            assertEquals(2, run((file,page) -> "X"));
        }
    }

    @Test void readerFailureIsDifferentFromAnAbsentName() {
        assertEquals(2, run((file,page) -> {throw new IOException("unavailable");}));
    }

    @Test void ignoredAndMissingInputsAreNotEvidence() throws IOException {
        Files.writeString(inventory, "code,year,url,sha256\n" + row + "\n" +
                row.replace("123.PDF", "124.PDF").replace("000111", "000222") + "\n");
        assertEquals(0, run((file, page) -> "宏图 A1"));
        assertEquals(2, run((file, page) -> "　 \t\n"));
        Files.delete(root.resolve("123.pdf"));
        assertEquals(2, run((file, page) -> fail("opened a missing report")));
    }

    @Test void validatesAllCitationsBeforeStartingExtraction() throws IOException {
        rows(row + ",1,links,第一项\n" + row.replace("000111","000222") + ",2,links,第二项");
        assertEquals(2, run((file, page) -> fail("opened a page from a malformed list")));
    }

    @Test void helpWorksWithoutInputs() {
        assertEquals(0, Audit.run(new String[]{"cn-links","--help"}, new PrintStream(log), System.err));
        assertTrue(log.toString().contains("cn-links"));
    }
}
