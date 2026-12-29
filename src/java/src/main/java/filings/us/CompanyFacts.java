package filings.us;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.core.JsonToken;
import com.fasterxml.jackson.core.StreamReadFeature;
import java.io.IOException;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.security.DigestInputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Instant;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;

/** Stream one SEC Companyfacts response. The accession map is local to a single CIK. */
final class CompanyFacts {
    static final JsonFactory JSON = JsonFactory.builder()
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build();
    private static final String BASE = "https://data.sec.gov/api/xbrl/companyfacts/";

    private CompanyFacts() {}

    @FunctionalInterface
    private interface Field {
        void visit(String name) throws IOException;
    }

    // Enter at START_OBJECT and leave at END_OBJECT, including for ignored subtrees.
    private static void fields(JsonParser parser, Field handler) throws IOException {
        if (!parser.isExpectedStartObjectToken()) throw new IOException("Expected a JSON object");
        while (parser.nextToken() != JsonToken.END_OBJECT) {
            if (!parser.hasToken(JsonToken.FIELD_NAME)) throw new IOException("Malformed JSON field");
            String name = parser.currentName();
            parser.nextToken();
            handler.visit(name);
            parser.skipChildren();
        }
    }

    private static void fact(JsonParser parser, Statements.Metric metric,
                             Map<String, Statements> originals) throws IOException {
        var row = new HashMap<String, String>();
        fields(parser, key -> {
            if (!parser.currentToken().isScalarValue() || parser.hasToken(JsonToken.VALUE_NULL)) return;
            if (key.equals("val") && !parser.currentToken().isNumeric()) throw new IOException("Invalid amount");
            row.put(key, parser.getText());
        });
        if (!"10-K".equals(row.get("form"))) return;
        var report = originals.get(row.get("accn"));
        if (report == null || !row.containsKey("val")) return;
        report.add(metric, row.get("start"), row.get("end"), row.get("filed"),
                row.get("fy"), row.get("fp"), new BigDecimal(row.get("val")));
    }

    private static void concept(JsonParser p, Statements.Metric metric,
                                Map<String, Statements> originals) throws IOException {
        fields(p, key -> {
            if (key.equals("units")) fields(p, unit -> {
                if (!unit.equals("USD")) return;
                if (!p.isExpectedStartArrayToken()) throw new IOException("Invalid USD facts");
                while (p.nextToken() != JsonToken.END_ARRAY) fact(p, metric, originals);
            });
        });
    }

    static void decode(JsonParser p, String cik, Map<String, Statements> originals) throws IOException {
        decode(p, cik, originals, Statements.TAGS);
    }

    static void decode(JsonParser p, String cik, Map<String, Statements> originals,
                               Map<String, Statements.Metric> tags) throws IOException {
        var found = new java.util.HashSet<String>();
        p.nextToken();
        fields(p, key -> {
            switch (key) {
                case "cik" -> {
                    String raw = p.getText();
                    if (!raw.matches("[0-9]{1,10}") || !("0".repeat(10 - raw.length()) + raw).equals(cik))
                        throw new IOException("Wrong Companyfacts issuer");
                    found.add(key);
                }
                case "facts" -> {
                    fields(p, taxonomy -> {
                        if (taxonomy.equals("us-gaap")) fields(p, name -> {
                            var metric = tags.get(name);
                            if (metric != null) concept(p, metric, originals);
                        });
                    });
                    found.add(key);
                }
                default -> { }
            }
        });
        if (found.size() != 2 || p.nextToken() != null) throw new IOException("Invalid Companyfacts envelope");
    }

    static String read(Path folder, String cik, Map<String, Statements> originals,
                       Map<String, Statements.Metric> tags) throws IOException {
        String name = "CIK" + cik + ".json";
        Path source = folder.resolve(name);
        if (Files.size(source) > 64L * 1024 * 1024) throw new IOException("Oversized Companyfacts file");
        var receipt = receipt(folder.resolve(name + ".meta"), source, BASE + name);
        var digest = digest();
        try (var in = Files.newInputStream(source, LinkOption.NOFOLLOW_LINKS);
             var stream = new DigestInputStream(in, digest);
             var parser = JSON.createParser(stream)) {
            decode(parser, cik, originals, tags);
        }
        if (!HexFormat.of().formatHex(digest.digest()).equals(receipt.get("sha256")))
            throw new IOException("Companyfacts checksum mismatch for " + cik);
        return receipt.get("received_at");
    }

    static MessageDigest digest() {
        try {
            return MessageDigest.getInstance("SHA-256");
        } catch (NoSuchAlgorithmException e) {
            throw new AssertionError(e);
        }
    }

    static Map<String, String> receipt(Path meta, Path source, String expected) throws IOException {
        var fields = new HashMap<String, String>();
        try (var in = Files.newInputStream(meta, LinkOption.NOFOLLOW_LINKS);
             var parser = JSON.createParser(in)) {
            parser.nextToken();
            fields(parser, key -> fields.put(key, parser.getText()));
            if (parser.nextToken() != null) throw new IOException("Trailing receipt data");
        }
        if (!Files.isRegularFile(source, LinkOption.NOFOLLOW_LINKS) || !expected.equals(fields.get("url"))
                || !Long.toString(Files.size(source)).equals(fields.get("bytes")))
            throw new IOException("Wrong SEC source or size");
        if (Instant.parse(fields.getOrDefault("received_at", "")).isBefore(Instant.parse("2026-06-01T04:00:00Z")))
            throw new IOException("Snapshot predates the last cutoff");
        return fields;
    }
}
