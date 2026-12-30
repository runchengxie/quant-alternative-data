package filings;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.Locale;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

class PanelRangeTest {
    @TempDir Path root;
    Path list, pdfs, stop;
    String digest;
    final ByteArrayOutputStream out = new ByteArrayOutputStream();
    final ByteArrayOutputStream err = new ByteArrayOutputStream();

    @BeforeEach void fixture() throws Exception {
        pdfs = Files.createDirectory(root.resolve("input"));
        stop = root.resolve("STOP");
        list = root.resolve("list.csv");
        // Quoted newlines must not move the one-based record numbers.
        Files.writeString(list, "\ufeff" + AuditTest.HEADER + ",path,note\r\n"
            + AuditTest.ROW + ",a.pdf,\"multi\r\nline\"\r\n"
            + AuditTest.OTHER + ",b.pdf,x\r\n"
            + AuditTest.ROW.replace("123.PDF","789.PDF") + ",c.PDF,z\r\n");
        digest = hash(list);
    }

    static String hash(Path path) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }

    int run(String first, String last) {
        out.reset();
        err.reset();
        return Audit.run(new String[]{"panel-range",list.toString(),digest,pdfs.toString(),
            first,last,stop.toString()},new PrintStream(out),new PrintStream(err));
    }

    @Test void acceptsOnlyTheChosenRecordsAndKeepsOneLineSeparateFromTheFullPanel() throws Exception {
        Files.writeString(pdfs.resolve("b.pdf"), "abc");
        Files.writeString(pdfs.resolve("c.PDF"), "abc");
        assertEquals(0,run("2","3"),err.toString());
        assertEquals("registry_sha256="+digest+" registry_rows=3 first=2 last=3 ok=2 bytes=6",
            out.toString().strip());
        assertEquals(0,err.size());
        assertEquals(0,run("2","2"));
        assertTrue(out.toString().contains("first=2 last=2 ok=1 bytes=3"));
        assertEquals(1,run("1","3"));
        assertTrue(err.toString().contains("record=1 status=missing"));
        assertEquals(0,out.size());
    }

    @ParameterizedTest
    @CsvSource({"0,1","1,0","1,4","4,4","3,2","-1,2","01,2","1,1.0","1,9999999999999999"})
    void neverTruncateAnInvalidRange(String first, String last) {
        assertEquals(2,run(first,last));
        assertEquals(0,out.size());
    }

    @Test void validateTheWholeOriginalListBeforeOpeningAnInRangeFile() throws Exception {
        Files.writeString(pdfs.resolve("b.pdf"), "abc");
        Files.writeString(list,Files.readString(list).replace("a.pdf","other.pdf"));
        assertEquals(2,run("2","2"));
        Files.writeString(list,Files.readString(list).replace("other.pdf","b.pdf"));
        digest = hash(list);
        assertEquals(2,run("2","2"));
        assertEquals(0,out.size());
    }

    @Test void neverReportASuccessfulPrefixWhenAFileFails() throws IOException {
        Files.writeString(pdfs.resolve("a.pdf"), "abc");
        Files.writeString(pdfs.resolve("b.pdf"), "changed");
        assertEquals(1,run("1","3"));
        assertTrue(err.toString().contains("record=2 status=mismatch"));
        assertFalse(err.toString().contains("record=3"));
        assertFalse(err.toString().contains(root.toString()));
        assertEquals(0,out.size());
    }

    @Test void doNotFollowLinkedFilesOrRoots() throws IOException {
        Files.writeString(pdfs.resolve("a.pdf"), "abc");
        Files.createSymbolicLink(pdfs.resolve("b.pdf"),pdfs.resolve("a.pdf"));
        assertEquals(1,run("2","2"));
        assertTrue(err.toString().contains("status=unsafe"));
        pdfs=Files.createSymbolicLink(root.resolve("alias"),pdfs);
        assertEquals(2,run("1","1"));
        assertEquals(0,out.size());
    }

    @Test void stopBeforeReadingIfTheSentinelIsPresentOrCannotBeChecked() throws IOException {
        stop=Files.createSymbolicLink(root.resolve("interrupt"),root.resolve("absent"));
        assertEquals(2,run("1","2"));
        stop=root.resolve("missing").resolve("STOP");
        assertEquals(2,run("1","2"));
        stop=root.resolve("interrupt-2");
        Files.createFile(pdfs.resolve("STOP"));
        assertEquals(2,run("1","2"));
        assertEquals(0,out.size());
    }

    @Test void closedOutputIsAnError() throws IOException {
        Files.writeString(pdfs.resolve("b.pdf"),"abc");
        var sink = new PrintStream(out);
        sink.close();
        assertEquals(2,Audit.run(new String[]{"panel-range",list.toString(),digest,pdfs.toString(),
            "2","2",stop.toString()},sink,new PrintStream(err)));
    }

    @Test void numericFieldsAreIndependentOfTheOperatorsLocale() throws IOException {
        Files.writeString(pdfs.resolve("b.pdf"),"abc");
        var before=Locale.getDefault(Locale.Category.FORMAT);
        try {
            Locale.setDefault(Locale.Category.FORMAT,Locale.forLanguageTag("ar-EG"));
            assertEquals(0,run("2","2"));
            assertTrue(out.toString().contains("first=2 last=2 ok=1 bytes=3"));
            assertEquals(1,run("1","1"));
            assertTrue(err.toString().contains("record=1 status=missing"));
        } finally {
            Locale.setDefault(Locale.Category.FORMAT,before);
        }
    }
}
