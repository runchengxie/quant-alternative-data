package filings.cn;

import java.io.IOException;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.CSVRecord;

/** Check a separate reading against the original failed extraction. Never overwrite a fact. */
final class PageReadings {
    private static final List<String> HEADER = List.of("sha256", "year", "field", "prior", "status",
            "heading_page", "value_page", "unit_page", "currency", "scale", "displayed");
    private final Map<String, List<CSVRecord>> pending = new HashMap<>();
    private final List<List<String>> checked = new ArrayList<>();

    PageReadings(Path path) throws IOException {
        if (!Files.isRegularFile(path, LinkOption.NOFOLLOW_LINKS))
            throw new IllegalArgumentException("Expected a private reading file");
        try (var in = Files.newBufferedReader(path); var rows = StatementAudit.INPUT.parse(in)) {
            if (!rows.getHeaderNames().equals(HEADER)) throw new IllegalArgumentException("Reading columns");
            for (var row : rows) {
                if (!row.isConsistent()) throw new IllegalArgumentException("Incomplete reading");
                pending.computeIfAbsent(row.get("sha256"), k -> new ArrayList<>()).add(row);
            }
        }
    }

    private static int page(CSVRecord row, String column, int pages) {
        String raw = row.get(column);
        if (!raw.matches("[1-9][0-9]{0,4}") || Integer.parseInt(raw) > pages)
            throw new IllegalArgumentException("Invalid physical page");
        return Integer.parseInt(raw);
    }

    void check(String id, String year, String group, int pages, Map<Layout.Field, Layout.Result> original) {
        var readings = pending.remove(id);
        if (readings == null) return;
        var seen = new HashSet<Layout.Field>();
        for (var row : readings) {
            var field = Layout.Field.valueOf(row.get("field"));
            String prior = row.get("prior"), status = row.get("status");
            if ("income".equals(group) || !year.equals(row.get("year")) || !seen.add(field)
                    || field == Layout.Field.revenue || field == Layout.Field.total_revenue
                    || !Set.of("empty_text", "no_heading", "row").contains(prior)
                    || !original.get(field).status().equals(prior) || original.get(field).fact() != null)
                throw new IllegalArgumentException("Not a missing statement field");
            int heading = page(row, "heading_page", pages);
            String amount = "", step = "";
            if (status.equals("scope")) {
                for (String key : List.of("value_page", "unit_page", "currency", "scale", "displayed"))
                    if (!row.get(key).isEmpty()) throw new IllegalArgumentException("Scope is unknown");
            } else {
                int value = page(row, "value_page", pages);
                int unit = page(row, "unit_page", pages);
                if (!Set.of("consolidated", "caption").contains(status)
                        || !"CNY".equals(row.get("currency")) || !row.get("scale").matches("[0346]")
                        || value < heading || value > heading + 2 || unit < heading || unit > value + 1
                        || !row.get("displayed").matches("-?(0|[1-9][0-9]{0,15})(\\.[0-9]{1,2})?"))
                    throw new IllegalArgumentException("Check amount, label, unit or continuation");
                // A conflicting caption stays unresolved even if its subtotals reconcile.
                if (status.equals("consolidated")) {
                    int scale = Integer.parseInt(row.get("scale"));
                    var shown = new BigDecimal(row.get("displayed"));
                    amount = shown.movePointRight(scale).toPlainString();
                    step = BigDecimal.ONE.scaleByPowerOfTen(scale - shown.scale()).toPlainString();
                }
            }
            checked.add(List.of(id, year, field.name(), status, amount, step));
        }
    }

    void print(CSVPrinter csv) throws IOException {
        if (!pending.isEmpty() || checked.isEmpty()) throw new IllegalArgumentException("Unmatched readings");
        csv.printRecord("sha256", "year", "field", "status", "amount", "step");
        for (var row : checked) csv.printRecord(row);
    }
}
