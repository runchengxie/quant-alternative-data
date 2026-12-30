package filings;

import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.regex.Pattern;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.DuplicateHeaderMode;

record Registry(String code, String year, String id, String url, String expected, Path relative) {
    private static final Pattern SOURCE = Pattern.compile(
        "https://static\\.cninfo\\.com\\.cn/finalpage/\\d{4}-\\d{2}-\\d{2}/(\\d+)\\.(?:PDF|pdf)");
    private static final CSVFormat FORMAT = CSVFormat.RFC4180.builder()
        .setHeader().setSkipHeaderRecord(true)
        .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();

    static List<Registry> read(Path registry) throws IOException {
        try (var reader = Files.newBufferedReader(registry)) {
            return parse(reader);
        }
    }

    static List<Registry> read(byte[] contents) throws IOException {
        try (var reader = new BufferedReader(new InputStreamReader(
                new ByteArrayInputStream(contents),StandardCharsets.UTF_8.newDecoder()))) {
            return parse(reader);
        }
    }

    private static List<Registry> parse(BufferedReader reader) throws IOException {
        reader.mark(1);
        if (reader.read() != 0xfeff) reader.reset();
        var rows = new ArrayList<Registry>();
        var ids = new HashSet<String>();
        var paths = new HashSet<Path>();
        try (var parser = FORMAT.parse(reader)) {
            if (!parser.getHeaderNames().containsAll(List.of("code", "year", "url", "sha256"))) {
                throw new IllegalArgumentException("Missing required columns");
            }
            for (var row : parser) {
                String error = "Invalid record " + row.getRecordNumber();
                if (!row.isConsistent()) throw new IllegalArgumentException(error);
                String code = row.get("code");
                String year = row.get("year");
                String hash = row.get("sha256");
                var source = SOURCE.matcher(row.get("url"));
                if (!code.matches("[0-9]{6}") || !year.matches("[0-9]{4}")
                        || !hash.matches("[0-9a-f]{64}") || !source.matches()) {
                    throw new IllegalArgumentException(error);
                }
                String id = source.group(1);
                String name = row.isMapped("path") ? row.get("path") : id + ".pdf";
                for (String part : name.split("/", -1)) {
                    if (part.endsWith(".") || !part.matches("[A-Za-z0-9_-][A-Za-z0-9_.-]*")) {
                        throw new IllegalArgumentException(error + " (unsafe path)");
                    }
                }
                Path relative = Path.of(name);
                if (!name.endsWith(".pdf") && !name.endsWith(".PDF")) {
                    throw new IllegalArgumentException(error + " (expected PDF path)");
                }
                if (!ids.add(id) || !paths.add(relative)) {
                    throw new IllegalArgumentException(error + " (duplicate ID or path)");
                }
                rows.add(new Registry(code, year, id, row.get("url"), hash, relative));
            }
        }
        if (rows.isEmpty()) throw new IllegalArgumentException("Empty registry");
        return rows;
    }
}
