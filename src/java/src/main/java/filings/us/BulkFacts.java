package filings.us;

import java.io.IOException;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.security.DigestInputStream;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.zip.ZipFile;

/** Verify the retained archive once. Never extract members or fabricate per-company receipts. */
final class BulkFacts implements AutoCloseable {
    private static final String URL = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip";
    private static final Map<String, Statements.Metric> TAGS = new HashMap<>(Statements.CASH_TAGS);
    static {
        Statements.TAGS.forEach((name, metric) -> {
            switch (metric) {
                case PROFIT, ASSETS, OCF -> TAGS.put(name, metric);
                default -> { }
            }
        });
    }
    private final String received;
    private final ZipFile archive;

    static void checksum(Path file, String expected) throws IOException {
        var digest = CompanyFacts.digest();
        try (var in = Files.newInputStream(file, LinkOption.NOFOLLOW_LINKS);
             var stream = new DigestInputStream(in, digest)) {
            stream.transferTo(OutputStream.nullOutputStream());
        }
        if (!HexFormat.of().formatHex(digest.digest()).equals(expected))
            throw new IOException("SEC bulk checksum mismatch");
    }

    BulkFacts(Path folder) throws IOException {
        this(folder,null);
    }

    BulkFacts(Path folder, String expected) throws IOException {
        var file = folder.resolve("companyfacts.zip");
        var receipt = CompanyFacts.receipt(folder.resolve("companyfacts.meta"), file, URL);
        if (expected!=null && !expected.equals(receipt.get("sha256"))) throw new IOException("Unexpected Companyfacts snapshot");
        checksum(file, receipt.get("sha256"));
        received = receipt.get("received_at");
        archive = new ZipFile(file.toFile());
        if (archive.stream().map(e -> e.getName()).distinct().count() != archive.size()) {
            archive.close();
            throw new IOException("Repeated SEC bulk entry");
        }
    }

    String read(String cik, Map<String, Statements> originals) throws IOException {
        var member = archive.getEntry("CIK" + cik + ".json");
        if (member == null || member.getSize() < 1 || member.getSize() > 64L * 1024 * 1024)
            throw new IOException("Missing or oversized Companyfacts member for " + cik);
        try (var in = archive.getInputStream(member); var parser = CompanyFacts.JSON.createParser(in)) {
            CompanyFacts.decode(parser, cik, originals, TAGS);
        }
        return received;
    }

    @Override public void close() throws IOException {
        archive.close();
    }
}
