package filings.us;

import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.DuplicateHeaderMode;
import static filings.us.Statements.Metric.*;

/** Emit all eleven fiscal years for every issuer in the frozen development cohort. */
final class SecPanel {
    private SecPanel() {}

    record Issuer(String sector, String audit, Map<String, Filing> filings) {}
    record Observation(String cik, String sector, String audit, int year, Filing.Choice choice,
                       Statements values, String acquired) {}

    static Map<String, Issuer> read(Path index) throws IOException {
        var issuers = new TreeMap<String, Issuer>();
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        try (var reader = Files.newBufferedReader(index); var rows = format.parse(reader)) {
            for (var row : rows) {
                String cik = row.get("cik"), sector = row.get("sic"), audit = row.get("audit");
                if (!row.isConsistent() || !cik.matches("[0-9]{10}") || cik.equals("0000000000")
                        || !sector.matches("[0-9]{4}") || !List.of("verified", "review").contains(audit))
                    throw new IllegalArgumentException("Invalid issuer in row " + row.getRecordNumber());
                var issuer = issuers.computeIfAbsent(cik, k -> new Issuer(sector, audit, new HashMap<>()));
                var filing = Filing.parse(row);
                if (!issuer.sector.equals(sector) || !issuer.audit.equals(audit)
                        || issuer.filings.putIfAbsent(filing.accession(), filing) != null)
                    throw new IllegalArgumentException("Duplicate accession or inconsistent issuer " + cik);
            }
        }
        if (issuers.isEmpty()) throw new IllegalArgumentException("Empty filing index");
        return issuers;
    }

    static List<Observation> build(Map<String, Issuer> issuers, Path folder) throws IOException {
        return build(issuers, folder, Statements.TAGS);
    }

    private static List<Observation> build(Map<String, Issuer> issuers, Path folder,
                                           Map<String, Statements.Metric> tags) throws IOException {
        var panel = new ArrayList<Observation>();
        for (var entry : issuers.entrySet()) {
            var issuer = entry.getValue();
            var chosen = new TreeMap<Integer, Filing.Choice>();
            var originals = new HashMap<String, Statements>();
            for (int year = 2015; year <= 2025; year++) {
                var end = java.time.LocalDate.of(year, 12, 31);
                var choice = Filing.select(issuer.filings.values().stream().filter(f -> f.report().equals(end)).toList());
                chosen.put(year, choice);
                if (choice.status().equals("original"))
                    originals.put(choice.filing().accession(), new Statements(choice.filing()));
            }
            String received = CompanyFacts.read(folder, entry.getKey(), originals, tags);
            chosen.forEach((year, choice) -> {
                var values = choice.status().equals("original")
                        ? originals.get(choice.filing().accession()) : new Statements(null);
                panel.add(new Observation(entry.getKey(), issuer.sector, issuer.audit, year, choice, values, received));
            });
        }
        return panel;
    }

    static void run(Path index, Path folder, PrintStream out) throws IOException {
        run(index, folder, out, false);
    }

    static void run(Path index, Path folder, PrintStream out, boolean cash) throws IOException {
        // Finish every input and receipt check before writing any observations.
        var panel = build(read(index), folder, cash ? Statements.CASH_TAGS : Statements.TAGS);
        var csv = new CSVPrinter(out, CSVFormat.RFC4180);
        List<Statements.Metric> columns = cash ? List.of(INVENTORY, RECEIVABLES, PAYABLES)
                : List.of(REVENUE, PROFIT, ASSETS, OCF, RD);
        var header = new ArrayList<>(List.of("cik", "sic", "audit", "year", "status", "amendments",
                "accession", "filed", "accepted", "received"));
        for (var metric : columns) header.add(metric.name().toLowerCase(java.util.Locale.ROOT));
        header.add("conflicts");
        csv.printRecord(header);
        for (var r : panel) {
            var filing = r.choice.filing();
            var v = r.values;
            var fields = new ArrayList<Object>(List.of(r.cik, r.sector, r.audit, r.year, r.choice.status(),
                    r.choice.amendments(), filing == null ? "" : filing.accession(), filing == null ? "" : filing.filed(),
                    filing == null ? "" : filing.accepted(), r.acquired));
            for (var metric : columns) fields.add(v.get(metric));
            fields.add(v.conflicts());
            csv.printRecord(fields);
        }
        csv.flush();
    }
}
