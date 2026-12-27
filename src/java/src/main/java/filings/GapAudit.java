package filings;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.DuplicateHeaderMode;

/** Offline inventory only. A fiscal-year match does not establish the filing version. */
final class GapAudit {
    static final String HELP = "java -jar filing-audit.jar cn-gaps REGISTRY.csv PLAN.csv";
    private record Key(String code, int year) {}
    private record Result(Key key, String id, String status, int prior) {}

    private static List<Result> compare(Path registry, Path plan) throws IOException {
        var years = new HashSet<Key>();
        var ids = new HashMap<String, Key>();
        for (var row : Registry.read(registry)) {
            var key = new Key(row.code(), Integer.parseInt(row.year()));
            years.add(key);
            ids.put(row.id(), key);
        }
        var seen = new HashSet<String>();
        var results = new ArrayList<Result>();
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        try (var reader = Files.newBufferedReader(plan); var rows = format.parse(reader)) {
            if (!rows.getHeaderNames().equals(List.of("code", "year", "id"))) {
                throw new IllegalArgumentException("Expected code,year,id");
            }
            for (var row : rows) {
                if (!row.isConsistent() || !row.get("code").matches("[0-9]{6}")
                        || !row.get("year").matches("[1-9][0-9]{3}") || !row.get("id").matches("[0-9]+")) {
                    throw new IllegalArgumentException("Invalid plan row " + row.getRecordNumber());
                }
                var key = new Key(row.get("code"), Integer.parseInt(row.get("year")));
                String id = row.get("id");
                if (!seen.add(id) || !ids.getOrDefault(id, key).equals(key)) {
                    throw new IllegalArgumentException("Conflicting announcement at row " + row.getRecordNumber());
                }
                int prior = 0;
                while (years.contains(new Key(key.code(), key.year() - prior - 1))) prior++;
                String status = ids.containsKey(id) ? "held" : years.contains(key) ? "other_version" : "missing";
                results.add(new Result(key, id, status, prior));
            }
        }
        if (results.isEmpty()) throw new IllegalArgumentException("Empty plan");
        results.sort(Comparator.comparingInt(Result::prior).reversed()
                .thenComparing(r -> r.key().code()).thenComparingInt(r -> r.key().year()).thenComparing(Result::id));
        return results;
    }

    static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length != 3) {
            err.println(HELP);
            return 2;
        }
        try {
            var rows = compare(Path.of(args[1]), Path.of(args[2]));
            var csv = new CSVPrinter(out, CSVFormat.RFC4180);
            csv.printRecord("code", "year", "id", "status", "prior_years");
            for (var row : rows) {
                csv.printRecord(row.key().code(), row.key().year(), row.id(), row.status(), row.prior());
            }
            csv.flush();
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException e) {
            err.println(e.getMessage());
            return 1;
        }
    }
}
