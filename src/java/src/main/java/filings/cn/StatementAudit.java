package filings.cn;

import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.DuplicateHeaderMode;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Set;

/** Local layout receipts in, one row per field per document out, including failures. */
public final class StatementAudit {
    private StatementAudit() {}

    public static final String HELP =
            "java -jar filing-audit.jar cn-statements MANIFEST.csv LAYOUT_DIR "
                    + "[--revenue-parts | --revenue-columns | --revenue-continuations | --revenue-periods | --business-note"
                    + " | --rd-headings | --page-readings READINGS.csv]";
    private enum Output { CURRENT, PARTS, COLUMNS, CONTINUATIONS, PERIODS, BUSINESS, RD }
    private static final List<String> FIELDS = List.of(
            "sha256", "layout_sha256", "field", "status", "page", "line",
            "heading_page", "columns", "scale", "amount", "step");
    private static final List<String> HEADER =
            List.of("code", "year", "group", "sha256", "layout_sha256", "pages");
    static final CSVFormat INPUT =
            CSVFormat.RFC4180
                    .builder()
                    .setHeader()
                    .setSkipHeaderRecord(true)
                    .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW)
                    .get();

    private static String digest(byte[] bytes) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (NoSuchAlgorithmException e) {
            throw new AssertionError(e);
        }
    }

    static String layout(Path folder, String id, String expected, int pages)
            throws IOException {
        Path path = folder.resolve(id + ".txt");
        if (!Files.isRegularFile(path, LinkOption.NOFOLLOW_LINKS)
                || Files.size(path) > 64L * 1024 * 1024)
            throw new IllegalArgumentException("Expected bounded layout file");
        byte[] bytes = Files.readAllBytes(path);
        if (!digest(bytes).equals(expected)) throw new IllegalArgumentException("Changed layout");
        String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString();
        if (pages < 1
                || !text.endsWith("\f")
                || text.chars().filter(c -> c == '\f').count() != pages)
            throw new IllegalArgumentException("Page count mismatch");
        return text;
    }

    private static void verify(Path manifest, Path folder, PrintStream out, Output mode, PageReadings readings)
            throws IOException {
        if (!Files.isDirectory(folder, LinkOption.NOFOLLOW_LINKS)
                || !Files.isRegularFile(manifest, LinkOption.NOFOLLOW_LINKS))
            throw new IllegalArgumentException("Missing or linked source");
        var ids = new HashSet<String>();
        var years = new HashSet<String>();
        var csv = new CSVPrinter(out, CSVFormat.RFC4180);
        if (readings == null)
            csv.printRecord(switch (mode) {
                case CURRENT -> FIELDS;
                case PARTS -> RevenueParts.HEADER;
                case COLUMNS -> RevenueColumns.HEADER;
                case CONTINUATIONS -> RevenueColumns.WINDOW_HEADER;
                case PERIODS -> RevenuePeriods.HEADER;
                case BUSINESS -> BusinessNote.HEADER;
                case RD -> RdHeadings.HEADER;
            });
        try (var in = Files.newBufferedReader(manifest);
                var records = INPUT.parse(in)) {
            if (!records.getHeaderNames().equals(HEADER))
                throw new IllegalArgumentException("Manifest columns");
            for (var record : records) {
                if (!record.isConsistent()) throw new IllegalArgumentException("Malformed receipt");
                String id = record.get("sha256"), layoutId = record.get("layout_sha256");
                String code = record.get("code"), fiscal = record.get("year");
                if (!id.matches("[0-9a-f]{64}")
                        || !layoutId.matches("[0-9a-f]{64}")
                        || !code.matches("[0-9]{6}")
                        || !fiscal.matches("20[0-9]{2}")
                        || !record.get("pages").matches("[1-9]\\d{0,4}")
                        || !(mode == Output.RD ? "rd".equals(record.get("group"))
                                : Set.of("both", "income", "statements").contains(record.get("group")))
                        || !ids.add(id)
                        || !years.add(code + fiscal))
                    throw new IllegalArgumentException("Invalid or duplicate receipt");
                int pages = Integer.parseInt(record.get("pages"));
                String text = layout(folder, id, layoutId, pages);
                if (mode == Output.RD) {
                    RdHeadings.read(text).print(csv, id, layoutId);
                    continue;
                }
                if (mode == Output.PERIODS) {
                    RevenuePeriods.read(text, Integer.parseInt(fiscal)).print(csv, id, layoutId);
                    continue;
                }
                if (mode == Output.BUSINESS) {
                    BusinessNote.read(text, Integer.parseInt(fiscal)).print(csv, id, layoutId);
                    continue;
                }
                if (mode == Output.COLUMNS || mode == Output.CONTINUATIONS) {
                    boolean pagesAllowed = mode == Output.CONTINUATIONS;
                    RevenueColumns.read(text, Integer.parseInt(fiscal), pagesAllowed)
                            .print(csv, id, layoutId, pagesAllowed);
                    continue;
                }
                var results = Layout.extract(text, Integer.parseInt(fiscal));
                if (readings != null) {
                    readings.check(id, fiscal, record.get("group"), pages, results);
                    continue;
                }
                if (mode == Output.PARTS) {
                    var total = results.get(Layout.Field.total_revenue).fact();
                    RevenueParts.check(text, total).print(csv, id, layoutId, total);
                    continue;
                }
                for (var field : Layout.Field.values()) {
                    var result = results.get(field);
                    var f = result.fact();
                    if (f == null)
                        csv.printRecord(
                                id, layoutId, field, result.status(), "", "", "", "", "", "", "");
                    else
                        csv.printRecord(
                                id,
                                layoutId,
                                field,
                                result.status(),
                                f.page(),
                                f.line(),
                                f.heading(),
                                f.columns(),
                                f.scale(),
                                f.amount().toPlainString(),
                                f.step().toPlainString());
                }
            }
        }
        if (ids.isEmpty()) throw new IllegalArgumentException("Empty manifest");
        if (readings != null) readings.print(csv);
        csv.flush();
        if (out.checkError()) throw new IOException("Output failure");
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length == 2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        Output mode = Output.CURRENT;
        if (args.length == 4 && args[3].equals("--revenue-parts")) mode = Output.PARTS;
        if (args.length == 4 && args[3].equals("--revenue-columns")) mode = Output.COLUMNS;
        if (args.length == 4 && args[3].equals("--revenue-continuations")) mode = Output.CONTINUATIONS;
        if (args.length == 4 && args[3].equals("--revenue-periods")) mode = Output.PERIODS;
        if (args.length == 4 && args[3].equals("--business-note")) mode = Output.BUSINESS;
        if (args.length == 4 && args[3].equals("--rd-headings")) mode = Output.RD;
        boolean readings = args.length == 5 && args[3].equals("--page-readings");
        if (args.length != 3 && mode == Output.CURRENT && !readings) {
            err.println(HELP);
            return 2;
        }
        try {
            verify(Path.of(args[1]), Path.of(args[2]), out, mode,
                    readings ? new PageReadings(Path.of(args[4])) : null);
            return 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException e) {
            err.println(
                    "Cannot reconcile annual statement layouts. Check receipts and discard partial"
                            + " output.");
            return 1;
        }
    }
}
