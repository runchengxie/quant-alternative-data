package filings.us;

import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.CSVRecord;
import org.apache.commons.csv.DuplicateHeaderMode;

/** Show where the observed SimFin snapshot loses comparable cash-quality pairs. */
final class Snapshot {
    enum Mode { LATEST, PUBLISHED, BOUNDED }
    record Key(String id, int year) {}
    record Income(boolean positiveRevenue, boolean hasProfit) {}
    record Flags(boolean published, boolean bounded) {
        static Flags of(LocalDate end, String publish, String restated) {
            var cutoff = LocalDate.of(end.getYear()+1, 5, 31);
            if (publish.isEmpty()) return new Flags(false, false);
            var first = LocalDate.parse(publish);
            if (!first.isAfter(end) || first.isAfter(cutoff)) return new Flags(false, false);
            if (restated.isEmpty()) return new Flags(true, false);
            var last = LocalDate.parse(restated);
            return new Flags(true, !last.isBefore(first) && !last.isAfter(cutoff));
        }
    }

    // Exclude repeated keys, including a third occurrence after an earlier collision.
    static final class Unique<K,V> {
        final Map<K,V> rows = new HashMap<>();
        final Set<K> duplicates = new HashSet<>();
        void put(K key, V value) {
            if (duplicates.contains(key)) return;
            if (rows.putIfAbsent(key, value) != null) {
                rows.remove(key);
                duplicates.add(key);
            }
        }
    }

    private static final CSVFormat INPUT = CSVFormat.RFC4180.builder()
            .setHeader().setSkipHeaderRecord(true).setDelimiter(';')
            .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
    private final Unique<Key,Income> income = new Unique<>();
    private final Unique<Key,Boolean> assets = new Unique<>();
    private final Unique<Key,Boolean> cash = new Unique<>();

    private static double number(String raw) {
        if (raw.isEmpty()) return Double.NaN;
        double value = Double.parseDouble(raw);
        return Double.isFinite(value) ? value : Double.NaN;
    }

    private void take(String table, Key key, CSVRecord row) {
        switch (table) {
            case "income" -> income.put(key, new Income(number(row.get("Revenue")) > 0,
                    Double.isFinite(number(row.get("Net Income")))));
            case "balance" -> assets.put(key, number(row.get("Total Assets")) > 0);
            case "cashflow" -> cash.put(key, Double.isFinite(number(row.get("Net Cash from Operating Activities"))));
            default -> throw new IllegalArgumentException("Unsupported statement");
        }
    }

    private static void load(Path source, String table, Map<Mode, Snapshot> books,
                             Unique<String,String> sectors) throws IOException {
        try (var input = Files.newBufferedReader(source)) {
            input.mark(1);
            if (input.read() != 0xfeff) input.reset();
            try (var rows = INPUT.parse(input)) {
                if (!rows.getHeaderNames().contains("SimFinId")) throw new IOException("No issuer key");
                for (var row : rows) {
                    if (!row.isConsistent()) throw new IOException("Invalid " + table + " row " + row.getRecordNumber());
                    String id = row.get("SimFinId");
                    if (id.isBlank()) continue;
                    if (table.equals("companies")) {
                        sectors.put(id, row.get("IndustryId"));
                        continue;
                    }
                    String period = row.get("Fiscal Period"), end = row.get("Report Date");
                    if (!(period.equals("FY") || (table.equals("balance") && period.equals("Q4")))
                            || !row.get("Currency").equals("USD") || !end.endsWith("-12-31")) continue;
                    var date = LocalDate.parse(end);
                    int year = date.getYear();
                    if (year < 2015 || year > 2024 || !row.get("Fiscal Year").equals(Integer.toString(year))) continue;
                    Key key = new Key(id, year);
                    Flags flags = Flags.of(date, row.get("Publish Date"), row.get("Restated Date"));
                    books.get(Mode.LATEST).take(table, key, row);
                    if (flags.published) books.get(Mode.PUBLISHED).take(table, key, row);
                    if (flags.bounded) books.get(Mode.BOUNDED).take(table, key, row);
                }
            }
        }
    }

    private void summarize(CSVPrinter csv, Mode mode, int year, Map<String,String> sectors) throws IOException {
        int revenue = 0, profit = 0, balances = 0, features = 0, nextProfit = 0, pairs = 0;
        var groups = new HashMap<String,Integer>();
        for (var entry : income.rows.entrySet()) {
            var key = entry.getKey();
            var now = entry.getValue();
            if (key.year != year || !now.positiveRevenue) continue;
            revenue++;
            String sector = sectors.get(key.id);
            if (sector == null || sector.isBlank() || !now.hasProfit) continue;
            profit++;
            if (!Boolean.TRUE.equals(assets.rows.get(key))) continue;
            balances++;
            if (!Boolean.TRUE.equals(cash.rows.get(key))) continue;
            features++;
            var next = new Key(key.id, year+1);
            var after = income.rows.get(next);
            if (after == null || !after.hasProfit) continue;
            nextProfit++;
            if (!Boolean.TRUE.equals(assets.rows.get(next))) continue;
            pairs++;
            groups.merge(sector, 1, Integer::sum);
        }
        int peers = groups.values().stream().mapToInt(Integer::intValue).filter(n -> n >= 5).sum();
        csv.printRecord(mode, year, revenue, profit, balances, features, nextProfit, pairs, peers, peers >= 30);
    }

    static void run(Path folder, PrintStream out) throws IOException {
        var books = new EnumMap<Mode, Snapshot>(Mode.class);
        for (var mode : Mode.values()) books.put(mode, new Snapshot());
        var sectors = new Unique<String,String>();
        load(folder.resolve("us-companies.csv"), "companies", books, sectors);
        for (String table : new String[]{"income", "balance", "cashflow"})
            load(folder.resolve("us-"+table+"-annual-full.csv"), table, books, sectors);
        var latest = books.get(Mode.LATEST);
        if (sectors.rows.isEmpty() || latest.income.rows.isEmpty()
                || latest.assets.rows.isEmpty() || latest.cash.rows.isEmpty())
            throw new IOException("No qualifying rows in a required table");
        var csv = new CSVPrinter(out, CSVFormat.RFC4180);
        csv.printRecord("mode", "year", "revenue", "profit_industry", "assets", "cash_features",
                "next_profit", "pairs", "comparable", "meets_count");
        for (var mode : Mode.values()) {
            for (int y = 2015; y <= 2024; y++) books.get(mode).summarize(csv, mode, y, sectors.rows);
        }
        csv.flush();
    }
}
