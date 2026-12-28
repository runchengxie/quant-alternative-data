package filings.rd;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.math.BigInteger;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.YearMonth;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.CSVRecord;
import org.apache.commons.csv.DuplicateHeaderMode;

/** Numerical cross-check for the public annual table. Python separately validates the source register. */
public final class AnnualAudit {
    public static final String HELP = "java -jar filing-audit.jar rd-annual ANNUAL.csv";
    private static final List<String> INPUT = List.of("id", "end", "published", "unit", "sales", "rd",
            "admin", "sales_page", "rd_page", "document");

    private AnnualAudit() {}

    private record Year(String id, LocalDate end, String unit, long sales, long rd) {
        static Year read(CSVRecord row) {
            if (!row.isConsistent()) throw new IllegalArgumentException();
            var end = LocalDate.parse(row.get("end"));
            var publication = LocalDate.parse(row.get("published"));
            String id = row.get("id"), unit = row.get("unit");
            long sales = amount(row.get("sales")), rd = amount(row.get("rd"));
            if (!id.matches("[a-z][a-z0-9_]{0,39}") || !unit.matches("JPY_m|CNY_m|CNY_k|USD_k")
                    || end.getDayOfMonth() != end.lengthOfMonth() || sales == 0
                    || !publication.isAfter(end) || publication.isAfter(YearMonth.from(end).plusMonths(5).atEndOfMonth())
                    || row.get("document").isBlank() || amount(row.get("rd_page")) == 0
                    || amount(row.get("sales_page")) == 0
                    || !row.get("admin").isEmpty() && amount(row.get("admin")) > rd)
                throw new IllegalArgumentException();
            return new Year(id, end, unit, sales, rd);
        }

        private static long amount(String s) {
            if (!s.matches("[0-9]{1,16}")) throw new IllegalArgumentException();
            long n = Long.parseLong(s);
            if (n >= (1L << 53)) throw new IllegalArgumentException();
            return n;
        }

        double ratio() {
            return (double) rd / sales;
        }

        // Compare each intermediate ratio to the midpoint of the starting and ending ratios.
        // Cancel common denominators exactly, including at a tie and for large reported amounts.
        String driver(Year last) {
            var start = product(last.rd, sales);
            var finish = product(rd, last.sales);
            if (finish.compareTo(start) <= 0) return "flatOrLower";
            var sum = start.add(finish);
            int budget = product(rd, sales).shiftLeft(1).compareTo(sum);
            int revenue = product(last.rd, last.sales).shiftLeft(1).compareTo(sum);
            if (budget < 0 && revenue > 0) return "sales";
            if (budget > 0 && revenue < 0) return "budget";
            return "sensitive";
        }

        private static BigInteger product(long a, long b) {
            return BigInteger.valueOf(a).multiply(BigInteger.valueOf(b));
        }
    }

    private static List<Year> load(Path path) throws IOException {
        var rows = new ArrayList<Year>();
        var seen = new HashSet<String>();
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        try (var reader = Files.newBufferedReader(path); var csv = format.parse(reader)) {
            if (!INPUT.equals(csv.getHeaderNames())) throw new IllegalArgumentException();
            Year previous = null;
            for (var record : csv) {
                Year now = Year.read(record);
                if (previous == null || !now.id.equals(previous.id)) {
                    if (!seen.add(now.id)) throw new IllegalArgumentException();
                } else if (!previous.unit.equals(now.unit)
                        || !YearMonth.from(previous.end).plusYears(1).atEndOfMonth().equals(now.end)) {
                    throw new IllegalArgumentException();
                }
                rows.add(now);
                previous = now;
            }
        }
        if (rows.isEmpty()) throw new IllegalArgumentException();
        return rows;
    }

    private static void write(List<Year> rows, PrintStream out) throws IOException {
        var csv = new CSVPrinter(out, CSVFormat.RFC4180);
        csv.printRecord("id", "end", "intensity", "stock", "own", "total",
                "budget_first", "sales_second", "budget_second", "sales_first", "reason");
        Year older = null, prior = null;
        for (Year now : rows) {
            if (prior != null && !prior.id.equals(now.id)) older = prior = null;
            if (prior == null) {
                csv.printRecord(now.id, now.end, now.ratio(), "", "", "", "", "", "", "", "");
            } else {
                double budgetOnly = (double) now.rd / prior.sales;
                double salesOnly = (double) prior.rd / now.sales;
                csv.printRecord(now.id, now.end, now.ratio(),
                        older == null ? null : (now.rd + .8 * prior.rd + .64 * older.rd) / now.sales,
                        older == null ? null : now.ratio() + .8 * prior.ratio() + .64 * older.ratio(),
                        100 * (now.ratio() - prior.ratio()),
                        100 * (budgetOnly - prior.ratio()), 100 * (now.ratio() - budgetOnly),
                        100 * (now.ratio() - salesOnly), 100 * (salesOnly - prior.ratio()), now.driver(prior));
            }
            older = prior;
            prior = now;
        }
        csv.flush();
        if (out.checkError()) throw new IOException();
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length != 2 || args[1].equals("--help")) {
            (args.length == 2 ? out : err).println(HELP);
            return args.length == 2 ? 0 : 2;
        }
        try {
            write(load(Path.of(args[1])), out);
            return 0;
        } catch (IOException | UncheckedIOException | DateTimeException | IllegalArgumentException ex) {
            err.println("Annual R&D audit failed. Check dates, units and consecutive issuer records.");
            return 2;
        }
    }
}
