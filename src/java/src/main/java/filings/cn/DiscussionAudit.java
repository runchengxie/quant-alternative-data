package filings.cn;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.DuplicateHeaderMode;

/** One row per layout receipt. An adjacent section is a candidate, not verified guidance. */
public final class DiscussionAudit {
    private DiscussionAudit() {}
    public static final String HELP = "java -jar filing-audit.jar cn-mda MANIFEST.csv LAYOUT_DIR";
    private static final List<String> FIELDS = List.of(
            "code", "year", "id", "sha256", "status", "layout_sha256", "pages", "processed_at");
    private static final CSVFormat FORMAT = CSVFormat.RFC4180.builder().setHeader()
            .setSkipHeaderRecord(true).setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();

    private record Doc(String code, int year, String id, String hash, String status,
                       String layout, int pages, String processed) {
        String key() { return code + "/" + year; }
    }

    private static List<Doc> read(Path manifest) throws IOException {
        var list = new ArrayList<Doc>();
        var ids = new HashSet<String>();
        var hashes = new HashSet<String>();
        try (var file = Files.newBufferedReader(manifest); var csv = FORMAT.parse(file)) {
            if (!csv.getHeaderNames().equals(FIELDS)) throw new IllegalArgumentException("Manifest columns");
            for (var row : csv) {
                if (!row.isConsistent() || !row.get("code").matches("[0-9]{6}")
                        || !row.get("year").matches("20[0-9]{2}") || !row.get("id").matches("[0-9]+")
                        || !row.get("sha256").matches("[0-9a-f]{64}") || !ids.add(row.get("id"))
                        || !hashes.add(row.get("sha256"))) throw new IllegalArgumentException("Invalid or repeated filing");
                OffsetDateTime.parse(row.get("processed_at"));
                Doc doc = new Doc(row.get("code"), Integer.parseInt(row.get("year")), row.get("id"),
                        row.get("sha256"), row.get("status"), row.get("layout_sha256"),
                        Integer.parseInt(row.get("pages")), row.get("processed_at"));
                if (doc.status.equals("ok")) {
                    if (!doc.layout.matches("[0-9a-f]{64}") || doc.pages < 1)
                        throw new IllegalArgumentException("Missing layout receipt");
                } else if (!Set.of("reader_error", "timeout", "oversize").contains(doc.status)
                        || !doc.layout.isEmpty() || doc.pages != 0) throw new IllegalArgumentException("Invalid failure");
                list.add(doc);
            }
        }
        if (list.isEmpty()) throw new IllegalArgumentException("Empty manifest");
        list.sort(Comparator.comparing(Doc::code).thenComparingInt(Doc::year).thenComparing(Doc::id));
        return list;
    }

    static void verify(Path manifest, Path folder, PrintStream out) throws IOException {
        if (!Files.isDirectory(folder, LinkOption.NOFOLLOW_LINKS)
                || !Files.isRegularFile(manifest, LinkOption.NOFOLLOW_LINKS))
            throw new IllegalArgumentException("Missing or linked input");
        var docs = read(manifest);
        var versions = new HashMap<String, Integer>();
        for (var doc : docs) versions.merge(doc.key(), 1, Integer::sum);
        var csv = new CSVPrinter(out, CSVFormat.RFC4180);
        csv.printRecord("code", "year", "id", "sha256", "layout_sha256", "layout_at", "versions",
                "status", "kind", "start_page", "end_heading_page", "characters", "han", "trigrams",
                "prior_id", "pair_status", "shared", "union", "distance", "masked_distance");
        Doc prior = null;
        Discussion.Section earlier = null;
        for (var doc : docs) {
            var section = doc.status.equals("ok")
                    ? Discussion.locate(StatementAudit.layout(folder, doc.hash, doc.layout, doc.pages))
                    : Discussion.Section.missing(doc.status);
            boolean adjacent = prior != null && doc.code.equals(prior.code) && doc.year == prior.year + 1;
            String reason;
            Discussion.Change change = null, masked = null;
            if (versions.get(doc.key()) != 1) reason = "multiple_current";
            else if (!adjacent) reason = "no_prior_year";
            else if (versions.get(prior.key()) != 1) reason = "multiple_prior";
            else if (!section.status().equals("candidate")) reason = "current_missing";
            else if (!earlier.status().equals("candidate")) reason = "prior_missing";
            else if (!section.kind().equals(earlier.kind())) reason = "different_section";
            else {
                reason = "candidate";
                change = Discussion.diff(earlier.grams(), section.grams());
                masked = Discussion.diff(earlier.masked(), section.masked());
            }
            csv.printRecord(doc.code, doc.year, doc.id, doc.hash, doc.layout, doc.processed, versions.get(doc.key()),
                    section.status(), section.kind(), section.start() == 0 ? null : section.start(),
                    section.end() == 0 ? null : section.end(), section.start() == 0 ? null : section.characters(),
                    section.start() == 0 ? null : section.han(), section.grams().isEmpty() ? null : section.grams().size(),
                    adjacent && versions.get(prior.key()) == 1 ? prior.id : null, reason,
                    change == null ? null : change.shared(), change == null ? null : change.union(),
                    change == null ? null : change.distance(), masked == null ? null : masked.distance());
            prior = doc;
            earlier = section;
        }
        csv.flush();
        if (out.checkError()) throw new IOException("Output failure");
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length == 2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        if (args.length != 3) {
            err.println(HELP);
            return 2;
        }
        try {
            verify(Path.of(args[1]), Path.of(args[2]), out);
            return 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeParseException e) {
            err.println("Invalid discussion inputs or output failure. Discard any partial output.");
            return 1;
        }
    }
}
