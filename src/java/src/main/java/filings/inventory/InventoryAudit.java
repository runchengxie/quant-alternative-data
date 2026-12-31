package filings.inventory;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.math.BigInteger;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.CSVRecord;
import org.apache.commons.csv.DuplicateHeaderMode;

/** Compare group inventory with the next year's sales and gross margin. Use integer tests before rounding. */
public final class InventoryAudit {
    private InventoryAudit() {}

    public static final String HELP = "java -jar filing-audit.jar inventory INVENTORY.csv CHANGES.csv";
    private static final String FACTS = "id,end,sales,cost,gross,inventory,finished,work,materials,"
            + "income_page,inventory_page,report";
    private static final String CHANGES = "id,end,page,transition,inventory,finished,work,sales,cost";
    private static final String RESULTS = "id,end,stock,days,average,margin,phase,group,average_up,"
            + "outcome,growth,margin_change,days_fell,prior_basis_days,prior_basis_margin";
    private static final List<String> FIRMS = List.of("nintendo","electron","advantest","lenovo","xiaomi");

    static void require(boolean ok) {
        if (!ok) throw new IllegalArgumentException("Check fields, sequence and accounting scope");
    }

    static List<CSVRecord> read(Path path, String columns) throws IOException {
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        try (var reader = Files.newBufferedReader(path); var parser = format.parse(reader)) {
            require(parser.getHeaderNames().equals(List.of(columns.split(","))));
            var records = parser.getRecords();
            require(records.stream().allMatch(CSVRecord::isConsistent));
            return records;
        }
    }

    static long positive(String raw) {
        require(raw.matches("[1-9][0-9]{0,14}"));
        return Long.parseLong(raw);
    }

    private static Long impact(String raw) {
        if (raw.isEmpty()) return null;
        require(raw.matches("-?[1-9][0-9]{0,14}"));
        return Long.valueOf(raw);
    }

    record Key(String id, LocalDate end) {
        Key(CSVRecord row) {
            this(row.get("id"),LocalDate.parse(row.get("end")));
            require(end.toString().equals(row.get("end")));
        }
    }

    private record Change(boolean seam, Long inventory, Long cost, Long sales) {
        static Change parse(CSVRecord row) {
            positive(row.get("page"));
            boolean seam = switch (row.get("transition")) {
                case "break" -> true;
                case "minor" -> false;
                default -> throw new IllegalArgumentException("Invalid transition");
            };
            Long stock = impact(row.get("inventory"));
            Long goods = impact(row.get("finished")), work = impact(row.get("work"));
            if (goods!=null || work!=null) {
                require(goods!=null && work!=null && stock==null);
                stock = goods+work;
            }
            Long cost = impact(row.get("cost")), sales = impact(row.get("sales"));
            // These four notes identify different reporting changes. Do not infer a
            // cost effect for Advantest, or allow a break to move to a different year.
            String key = row.get("id") + "/" + row.get("end");
            require(switch (key) {
                case "nintendo/2022-03-31", "lenovo/2019-03-31" ->
                        !seam && stock==null && sales==null && cost==null;
                case "electron/2022-03-31" ->
                        seam && goods!=null && goods<0 && work>0 && cost!=null && cost>0 && sales!=null && sales>0;
                case "advantest/2019-03-31" ->
                        seam && goods==null && stock!=null && stock<0 && cost==null && sales==null;
                default -> false;
            });
            return new Change(seam,stock,cost,sales);
        }
    }

    record Figures(long stock, long cost, long sales) {
        Figures {
            require(stock>0 && cost>0 && sales>0);
        }
        double days() { return 365.0*stock/cost; }
        double margin() { return 100.0*(sales-cost)/sales; }

        // Compare two positive ratios exactly. Cross-products can exceed a long.
        int compare(long amount, Figures other, long otherAmount) {
            return BigInteger.valueOf(amount).multiply(BigInteger.valueOf(other.cost))
                    .compareTo(BigInteger.valueOf(otherAmount).multiply(BigInteger.valueOf(cost)));
        }
        boolean daysAbove(Figures other) { return compare(stock,other,other.stock)>0; }
        String group(Figures prior) {
            return stock>prior.stock ? (daysAbove(prior) ? "both" : "amount")
                                    : (daysAbove(prior) ? "days" : "neither");
        }
        String outcome(Figures next) {
            // Gross margin holds if sales/cost does not fall.
            boolean held = next.compare(next.sales,this,sales)>=0;
            return next.sales>sales ? (held ? "both" : "sales") : (held ? "margin" : "neither");
        }
    }

    record Components(long finished, long work, long materials) {}
    record Lines(Figures figures, Components components) {
        static Lines parse(Key key, CSVRecord row) {
            long sales = positive(row.get("sales")), cost = positive(row.get("cost"));
            var stock = row.get("inventory");
            long total = 0;
            Components components = null;
            if (key.id().equals("electron")) {
                require(stock.isEmpty());
                components = new Components(positive(row.get("finished")),
                        positive(row.get("work")), positive(row.get("materials")));
                total = components.finished()+components.work()+components.materials();
            } else {
                for (String field : List.of("finished","work","materials")) require(row.get(field).isEmpty());
                total = positive(stock);
            }
            positive(row.get("income_page"));
            positive(row.get("inventory_page"));
            return new Lines(new Figures(total,cost,sales),components);
        }
    }

    record Report(Key key, Figures figures, boolean seam, Figures priorBasis, Components components) {
        static Report parse(Key key, CSVRecord row, Change change) {
            var lines = Lines.parse(key, row);
            var amounts = lines.figures();
            long sales = amounts.sales(), cost = amounts.cost(), total = amounts.stock();
            boolean japan = FIRMS.indexOf(key.id())<3;
            require(japan==row.get("report").isEmpty());
            require(Math.abs(sales-cost-positive(row.get("gross"))) <= (japan ? 1 : 0));
            boolean seam = change!=null && change.seam();
            Figures prior = null;
            if (seam && change.cost()!=null) {
                prior = new Figures(total-change.inventory(),cost-change.cost(),sales-change.sales());
            }
            return new Report(key,amounts,seam,prior,lines.components());
        }
    }

    static List<Report> load(Path input, Path policy) throws IOException {
        Map<Key,Change> changes = new HashMap<>();
        for (var row : read(policy,CHANGES)) require(changes.put(new Key(row),Change.parse(row))==null);
        require(changes.size()==4);
        var records = read(input,FACTS);
        require(records.size()==FIRMS.size()*8);
        List<Report> result = new ArrayList<>();
        for (var row : records) {
            var key = new Key(row);
            String name = FIRMS.get(result.size()/8);
            LocalDate end = LocalDate.of(2018+result.size()%8,name.equals("xiaomi") ? 12 : 3,31);
            require(key.equals(new Key(name,end)));
            result.add(Report.parse(key,row,changes.remove(key)));
        }
        require(changes.isEmpty());
        return result;
    }

    static Boolean averageUp(List<Report> reports, int i) {
        if (i%8<2 || reports.get(i).seam() || reports.get(i-1).seam()) return null;
        var t = reports.get(i).figures();
        var prior = reports.get(i-1).figures();
        var older = reports.get(i-2).figures();
        return t.compare(t.stock()+prior.stock(),prior,prior.stock()+older.stock())>0;
    }

    private static void write(List<Report> reports, PrintStream out) throws IOException {
        var csv = new CSVPrinter(out,CSVFormat.RFC4180);
        csv.printRecord((Object[])RESULTS.split(","));
        for (int i=0; i<reports.size(); i++) {
            var r = reports.get(i);
            var t = r.figures();
            int index = i%8;
            var prior = index==0 || r.seam() ? null : reports.get(i-1).figures();
            var next = index==7 || reports.get(i+1).seam() ? null : reports.get(i+1).figures();
            var status = index==0 ? "first" : index==7 ? "pending"
                    : prior==null || next==null ? "policy" : "paired";
            Boolean averageUp = averageUp(reports,i);
            csv.printRecord(r.key().id(),r.key().end(),t.stock(),t.days(),
                    prior==null ? null : 182.5*(t.stock()+prior.stock())/t.cost(),t.margin(),status,
                    prior==null ? null : t.group(prior),averageUp,
                    next==null ? null : t.outcome(next),
                    next==null ? null : 100.0*(next.sales()-t.sales())/t.sales(),
                    next==null ? null : next.margin()-t.margin(),
                    next==null ? null : t.daysAbove(next),
                    r.priorBasis()==null ? null : r.priorBasis().days(),
                    r.priorBasis()==null ? null : r.priorBasis().margin());
        }
        csv.flush();
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        if (args.length!=3) {
            err.println(HELP);
            return 2;
        }
        try {
            write(load(Path.of(args[1]),Path.of(args[2])),out);
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException ex) {
            err.println("Cannot verify the annual inventory tables: "+ex.getMessage());
            return 1;
        }
    }
}
