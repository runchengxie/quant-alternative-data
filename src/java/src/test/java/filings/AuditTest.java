package filings;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import static org.junit.jupiter.api.Assertions.*;

class AuditTest {
    @TempDir Path root;
    final ByteArrayOutputStream out = new ByteArrayOutputStream();
    final ByteArrayOutputStream err = new ByteArrayOutputStream();
    static final String HEADER = "code,year,url,sha256";
    static final String SHA = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
    static final String ROW = "000001,2023,https://static.cninfo.com.cn/finalpage/2024-01-01/123.PDF," + SHA;
    static final String OTHER = ROW.replace("123.PDF", "456.pdf");

    int audit(String csv) throws IOException {
        var file = Files.writeString(root.resolve("registry.csv"), csv);
        return Audit.run(new String[]{file.toString(), root.toString()},
            new PrintStream(out), new PrintStream(err));
    }

    @Test void panelKeepsVersionsAndStatusButNoPrivatePath() throws IOException {
        Files.writeString(root.resolve("123.pdf"), "abc");
        var file = Files.writeString(root.resolve("r.csv"), HEADER + "\n" + ROW + "\n" + OTHER);
        int rc = Audit.run(new String[]{"--panel", file.toString(), root.toString()},
            new PrintStream(out), new PrintStream(err));
        assertEquals(1, rc);
        assertTrue(out.toString().contains("code,year,id,status,actual_sha256,expected_sha256,bytes"));
        assertTrue(out.toString().contains("000001,2023,123,ok," + SHA + "," + SHA + ",3"));
        assertTrue(out.toString().contains("000001,2023,456,missing,," + SHA + ","));
        assertFalse(out.toString().contains(root.toString()));
    }

    @Test void frozenLayoutAndQuotedFields() throws IOException {
        Files.writeString(root.resolve("123.pdf"), "abc");
        assertEquals(0, audit(HEADER + ",notes\r\n" + ROW + ",\"a,b\nc\"\r\n"));
        assertTrue(out.toString().contains("000001,2023,123,ok," + SHA));
    }

    @Test void differentVersionsAndDuplicateBytes() throws IOException {
        Files.createDirectory(root.resolve("batch"));
        Files.writeString(root.resolve("batch/a.PDF"), "abc");
        Files.writeString(root.resolve("b.pdf"), "abc");
        assertEquals(0, audit(HEADER + ",path\n" + ROW + ",batch/a.PDF\n" + OTHER + ",b.pdf"));
        assertTrue(err.toString().contains("ok=2 failed=0 distinct_sha256=1 company_years=1"));
    }

    @Test void continueAfterFindings() throws IOException {
        Files.writeString(root.resolve("456.pdf"), "changed");
        assertEquals(1, audit(HEADER + "\n" + ROW + "\n" + OTHER));
        assertTrue(out.toString().contains("123,missing,"));
        assertTrue(out.toString().contains("456,mismatch,"));
        assertTrue(err.toString().contains("failed=2 distinct_sha256=0 company_years=0"));
    }

    @ParameterizedTest
    @ValueSource(strings = {"../abc.pdf", "/abc.pdf", "a//b.pdf", "dir./b.pdf", "C:\\a.pdf", "", "abc.txt"})
    void invalidPath(String path) throws IOException {
        assertEquals(2, audit(HEADER + ",path\n" + ROW + "," + path));
        assertEquals(0, out.size());
    }

    @Test void bomAndMultipleBuffers() throws Exception {
        byte[] data = new byte[150001];
        data[data.length - 1] = 1;
        Files.write(root.resolve("123.pdf"), data);
        byte[] digest = java.security.MessageDigest.getInstance("SHA-256").digest(data);
        String expected = java.util.HexFormat.of().formatHex(digest);
        assertEquals(0, audit("\ufeff" + HEADER + "\n" + ROW.replace(SHA, expected)));
    }

    @Test void invalidInputs() throws IOException {
        var file = Files.createFile(root.resolve("file"));
        for (Path base : new Path[]{root, file}) {
            assertEquals(2, Audit.run(new String[]{root.resolve("missing.csv").toString(), base.toString()},
                new PrintStream(out), new PrintStream(err)));
        }
        assertEquals(1, audit(HEADER + ",path\n" + ROW + ",file/a.pdf"));
        assertTrue(out.toString().contains(",unsafe,"));
    }

    @Test void refusesLinks() throws IOException {
        var dir = Files.createDirectory(root.resolve("dir"));
        var pdf = Files.writeString(dir.resolve("a.pdf"), "abc");
        Files.createSymbolicLink(root.resolve("link"), dir);
        Files.createSymbolicLink(root.resolve("b.pdf"), pdf);
        assertEquals(1, audit(HEADER + ",path\n" + ROW + ",link/a.pdf\n" + OTHER + ",b.pdf"));
        assertEquals(2, out.toString().lines().filter(line -> line.contains(",unsafe,")).count());
    }

    @Test void rejectsAmbiguousRegistryBeforeOutput() throws IOException {
        for (String csv : new String[]{HEADER, HEADER + ",code\n" + ROW + ",000001",
                HEADER + "\n" + ROW + "\n" + ROW, HEADER + "\n" + ROW + ",extra",
                HEADER + "\n" + ROW.replace(SHA, "abc"), HEADER + "\n" + ROW.replace("000001", "1"),
                HEADER + "\n" + ROW.replace("cninfo", "example"), HEADER + "\n\"unclosed",
                HEADER + ",path\n" + ROW + ",a.pdf\n" + ROW + ",b.pdf",
                HEADER + ",path\n" + ROW + ",a.pdf\n" + OTHER + ",a.pdf"}) {
            assertEquals(2, audit(csv), csv);
            assertEquals(0, out.size());
        }
    }
}
