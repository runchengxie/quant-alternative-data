package filings.cash;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonGenerator;
import java.io.IOException;
import java.io.PrintStream;
import java.io.StringWriter;
import java.io.UncheckedIOException;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.MonthDay;
import java.time.format.DateTimeParseException;
import java.util.HashSet;
import java.util.List;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVRecord;
import org.apache.commons.csv.DuplicateHeaderMode;

/** Build the signed cash flow reconciliations from original company reports, in the reported unit. */
public final class CashAccounts {
    public static final String HELP = "java -jar filing-audit.jar cash-accounts ACCOUNTS.csv";
    private static final List<String> HEADER = List.of("id", "end", "published", "unit", "basis", "earnings",
            "inventory", "receivables", "payables", "ocf", "earnings_page", "changes_page", "cash_page", "document");
    private static final long LIMIT = 1L << 53;

    private CashAccounts() {}

    private enum Issuer {
        tagen("CNY", "net", 12), nintendo("JPY_m", "pretax", 3),
        lenovo("USD_k", "pretax", 3), txn("USD_m", "net", 12);

        final String unit, basis;
        final MonthDay close;

        Issuer(String unit, String basis, int month) {
            this.unit = unit;
            this.basis = basis;
            this.close = MonthDay.of(month, 31);
        }

        void source(String url, LocalDate end, LocalDate published) {
            int y = end.getYear();
            boolean valid = switch (this) {
                case tagen -> url.matches("https://static[.]cninfo[.]com[.]cn/finalpage/" +
                        published + "/[0-9]{10}[.]PDF");
                case nintendo -> url.equals("https://www.nintendo.co.jp/ir/pdf/" + y +
                        "/security_q" + y % 100 + "03.pdf");
                case lenovo -> url.equals("https://doc.irasia.com/listco/hk/lenovo/annual/" + y +
                        "/ar" + y + ".pdf");
                case txn -> url.matches("https://www[.]sec[.]gov/Archives/edgar/data/97476/0000097476" +
                        published.getYear() % 100 + "[0-9]{6}/txn-" + y + "1231[.]htm");
            };
            if (!valid || !close.equals(MonthDay.from(end)) || !published.isAfter(end)
                    || published.isAfter(end.plusMonths(5)) || y < 2020 || y > 2025)
                throw new IllegalArgumentException("Check document and dates");
        }

        long amount(String printed) {
            // Preserve fen for the one report series that prints decimals. No FX conversion.
            int scale = this == tagen ? 2 : 0;
            if (!printed.matches("-?(0|[1-9][0-9]{0,15})" + (scale == 2 ? "[.][0-9]{2}" : "")))
                throw new IllegalArgumentException("Check signed amount");
            return exact(new BigDecimal(printed).movePointRight(scale).longValueExact());
        }
    }

    private static long exact(long number) {
        if (number <= -LIMIT || number >= LIMIT) throw new IllegalArgumentException("Unsafe page amount");
        return number;
    }

    private static int page(CSVRecord row, String key) {
        if (!row.get(key).matches("[1-9][0-9]{0,2}")) throw new IllegalArgumentException("Check page");
        return Integer.parseInt(row.get(key));
    }

    private record Statement(Issuer issuer, LocalDate end, LocalDate published, int[] pages,
                             String source, long[] amounts) {
        // Check the same partial sums the browser will plot, even if a later step cancels one.
        static void checkSteps(long[] values) {
            long running = values[0], subtotal = 0;
            for (int i = 1; i <= 3; i++) {
                running = exact(running + values[i]);
                subtotal = exact(subtotal + values[i]);
            }
            if (exact(running + values[4]) != values[5])
                throw new IllegalArgumentException("Cash adjustments do not add up");
        }

        static Statement read(CSVRecord row) {
            if (!row.isConsistent()) throw new IllegalArgumentException("Incomplete row");
            var issuer = Issuer.valueOf(row.get("id"));
            if (!row.get("unit").equals(issuer.unit) || !row.get("basis").equals(issuer.basis))
                throw new IllegalArgumentException("Check unit and earnings definition");
            var end = LocalDate.parse(row.get("end"));
            var published = LocalDate.parse(row.get("published"));
            issuer.source(row.get("document"), end, published);
            int[] pages = {page(row,"earnings_page"), page(row,"changes_page"), page(row,"cash_page")};
            if (pages[1] < pages[0] || pages[1] > pages[0]+1
                    || (issuer == Issuer.lenovo ? pages[2] >= pages[1] : pages[2] != pages[1]))
                throw new IllegalArgumentException("Check statement and note pages");

            long profit = issuer.amount(row.get("earnings"));
            long stock = issuer.amount(row.get("inventory"));
            long due = issuer.amount(row.get("receivables"));
            long owed = issuer.amount(row.get("payables"));
            long cash = issuer.amount(row.get("ocf"));
            long rest = exact(cash - profit - stock - due - owed);
            return new Statement(issuer, end, published, pages, row.get("document"),
                    new long[]{profit, stock, due, owed, rest, cash});
        }

        void write(JsonGenerator json, Statement last) throws IOException {
            checkSteps(amounts);
            json.writeStartObject();
            json.writeStringField("id", issuer.name());
            json.writeStringField("end", end.toString());
            json.writeStringField("published", published.toString());
            json.writeStringField("unit", issuer.unit);
            json.writeStringField("basis", issuer.basis);
            json.writeStringField("document", source);
            json.writeFieldName("pages");
            json.writeArray(pages, 0, pages.length);
            json.writeFieldName("amounts");
            json.writeArray(amounts, 0, amounts.length);
            json.writeFieldName("change");
            if (last == null) {
                json.writeNull();
            } else {
                var changes = new long[amounts.length];
                for (int i = 0; i < amounts.length; i++)
                    changes[i] = exact(amounts[i] - last.amounts[i]);
                checkSteps(changes);
                json.writeArray(changes, 0, changes.length);
            }
            json.writeEndObject();
        }
    }

    private static String module(Path file) throws IOException {
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        var seen = new HashSet<Issuer>();
        var sources = new HashSet<String>();
        var output = new StringWriter();
        try (var in = Files.newBufferedReader(file); var rows = format.parse(in);
             var json = new JsonFactory().createGenerator(output)) {
            if (!rows.getHeaderNames().equals(HEADER)) throw new IllegalArgumentException("Check columns");
            json.writeStartArray();
            Statement last = null;
            for (var row : rows) {
                var item = Statement.read(row);
                if (last == null || last.issuer != item.issuer) {
                    if (!seen.add(item.issuer)) throw new IllegalArgumentException("Repeated company");
                    last = null;
                } else if (!item.end.equals(last.end.plusYears(1))) {
                    throw new IllegalArgumentException("Check closing years");
                }
                if (!sources.add(item.source)) throw new IllegalArgumentException("Repeated report");
                item.write(json,last);
                last = item;
            }
            if (last == null) throw new IllegalArgumentException("No annual reports");
            json.writeEndArray();
        }
        return "export const cashAccounts = " + output + ";\n";
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length != 2 || args[1].equals("--help")) {
            (args.length == 2 ? out : err).println(HELP);
            return args.length == 2 ? 0 : 2;
        }
        try {
            out.print(module(Path.of(args[1])));
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | ArithmeticException
                 | DateTimeParseException e) {
            err.println("Check signed cash flows, issuer, statement basis, pages and annual dates");
            return 1;
        }
    }
}
