package filings.inventory;

import static filings.inventory.InventoryAudit.positive;
import static filings.inventory.InventoryAudit.read;
import static filings.inventory.InventoryAudit.require;

import filings.AuditValues;
import filings.inventory.InventoryAudit.Figures;
import filings.inventory.InventoryAudit.Key;
import filings.inventory.InventoryAudit.Lines;
import filings.inventory.InventoryAudit.Report;
import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Objects;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.CSVRecord;

/** Assign the inventory group from two results releases, with comparability decided separately. */
public final class InventoryResults {
    private InventoryResults() {}

    public static final String HELP = "java -jar filing-audit.jar inventory-results "
            + "INVENTORY.csv CHANGES.csv ANNUAL.csv RESULTS.csv";
    private static final String REGISTER = "id,end,published,unit,sales,rd,admin,sales_page,rd_page,document";
    private static final String RELEASES = "id,end,dated,unit,sales,cost,inventory,finished,work,materials,"
            + "income_page,inventory_page,date_page,policy_page,url";
    private static final String OUTPUT = "id,end,dated,published,lead,sales,cost,stock,finished,work,materials,"
            + "match,group,annualGroup,phase,outcome,releaseOutcome";
    private static final String REVIEWED = "08d5cc2c55957ece8270437ce40c89f16064fa1f4699407face5efd5b5427b7e";

    static List<Object[]> audit(List<Report> reports, Path annual, Path results) throws IOException {
        var dates = new HashMap<Key, CSVRecord>();
        for (var record : read(annual, REGISTER)) require(dates.put(new Key(record), record) == null);
        var releases = read(results, RELEASES);
        require(releases.size() == reports.size());
        var lines = releases.stream().map(r -> Lines.parse(new Key(r), r)).toList();
        var anchors = new ArrayList<String>();
        var rows = new ArrayList<Object[]>();
        Figures previous = null;
        for (int i = 0; i < releases.size(); i++) {
            var row = releases.get(i);
            var report = reports.get(i);
            var key = new Key(row);
            require(key.equals(report.key()));
            var ref = dates.get(key);
            require(ref != null && ref.get("unit").equals(row.get("unit"))
                    && positive(ref.get("sales")) == report.figures().sales());
            var dated = LocalDate.parse(row.get("dated"));
            var published = LocalDate.parse(ref.get("published"));
            require(dated.isAfter(key.end()) && dated.isBefore(key.end().plusYears(1)));
            anchors.add(String.join("\t", key.id(), row.get("end"), row.get("dated"), row.get("income_page"),
                    row.get("inventory_page"), row.get("date_page"), row.get("policy_page"), row.get("url"),
                    ref.get("published"), row.get("unit")));

            var actual = lines.get(i);
            var now = actual.figures();
            var parts = actual.components();
            boolean match = now.equals(report.figures()) && Objects.equals(parts, report.components());
            boolean first = i % 8 == 0, last = i % 8 == 7;
            String group = first || last ? null : now.group(previous);
            previous = now;

            // Look at the following annual accounts only after assignment. Keep all three breaks visible.
            String annualGroup = first || last ? null : report.figures().group(reports.get(i - 1).figures());
            String phase = first ? "first" : last ? "pending"
                    : report.seam() || reports.get(i + 1).seam() ? "policy" : "paired";
            String outcome = phase.equals("paired") ? report.figures().outcome(reports.get(i + 1).figures()) : null;
            String releaseOutcome = phase.equals("paired") ? now.outcome(lines.get(i + 1).figures()) : null;
            rows.add(new Object[]{key.id(), key.end(), dated, published, ChronoUnit.DAYS.between(dated, published),
                    now.sales(), now.cost(), now.stock(), parts == null ? null : parts.finished(),
                    parts == null ? null : parts.work(), parts == null ? null : parts.materials(),
                    match, group, annualGroup, phase, outcome, releaseOutcome});
        }
        require(REVIEWED.equals(AuditValues.signature(anchors.stream())));
        return rows;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length == 2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        if (args.length != 5) {
            err.println(HELP);
            return 2;
        }
        try {
            var reports = InventoryAudit.load(Path.of(args[1]), Path.of(args[2]));
            var rows = audit(reports, Path.of(args[3]), Path.of(args[4]));
            var csv = new CSVPrinter(out, CSVFormat.RFC4180);
            csv.printRecord((Object[]) OUTPUT.split(","));
            for (Object[] row : rows) csv.printRecord(row);
            csv.flush();
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException ex) {
            err.println("Cannot compare results announcements: " + ex.getMessage());
            return 1;
        }
    }
}
