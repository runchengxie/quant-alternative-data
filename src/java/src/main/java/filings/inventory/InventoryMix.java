package filings.inventory;

import static filings.inventory.InventoryAudit.positive;
import static filings.inventory.InventoryAudit.read;
import static filings.inventory.InventoryAudit.require;

import filings.inventory.InventoryAudit.Report;
import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.util.ArrayList;
import java.util.List;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.CSVRecord;

/** Attribute movements in closing inventory without allocating a group allowance to finished goods. */
public final class InventoryMix {
    private InventoryMix() {}
    public static final String HELP = "java -jar filing-audit.jar inventory-mix INVENTORY.csv CHANGES.csv NOTES.csv ORDERS.csv";
    private static final String NOTES = "id,end,source,page,finished,work,materials,combined,parts,other,"
            + "allowance,charge,charge_page,transfer,opening";
    private static final String ORDERS = "end,orders,backlog,orders_page,systems,mechatronics,services,elimination,sales_page";
    private static final String OUTPUT = "id,end,finished,inputs,rest,rounding,allowance,charge,transfer,orders,backlog,"
            + "systems,delta_total,delta_finished,delta_inputs,delta_rest,delta_rounding,larger,group,outcome,average_up";

    private static long entry(CSVRecord r, String key, boolean present) {
        if (present) return positive(r.get(key));
        require(r.get(key).isEmpty());
        return 0;
    }

    record Note(long finished, long inputs, long rest, long rounding, Long allowance, Long charge, Long transfer) {
        static Note parse(Report report, CSVRecord r, Note prev) {
            var key = report.key();
            require(key.equals(new InventoryAudit.Key(r)));
            boolean face = report.components()!=null;
            boolean combined = key.id().equals("lenovo");
            boolean gross = key.id().equals("xiaomi");
            int year = key.end().getYear();
            boolean results = gross && (year==2021 || year==2022);
            require(r.get("source").equals(face ? "face" : results ? "results" : "note"));
            entry(r,"page",!face);
            long finished = entry(r,"finished",!face);
            long inputs = entry(r,"combined",combined) + entry(r,"materials",!face && !combined)
                    + entry(r,"work",!face && !combined);
            if (face) {
                var c = report.components();
                finished = c.finished();
                inputs = c.materials()+c.work();
            }
            long allowance = entry(r,"allowance",gross);
            long rest = entry(r,"parts",combined || gross)+entry(r,"other",gross)-allowance;
            long rounding = report.figures().stock()-finished-inputs-rest;
            require(rounding>=0 && rounding<=(key.id().equals("nintendo") ? 2 : 0));

            long charge = entry(r,"charge",!combined || year==2018);
            entry(r,"charge_page",!combined || year<=2019);
            // The 2021 results give the closing allowance and the expense but no transfer.
            long transfer = entry(r,"transfer",gross && year!=2021);
            long initial = entry(r,"opening",gross && prev==null);
            if (gross && transfer!=0) {
                long opening = prev==null ? initial : prev.allowance();
                require(opening+charge-transfer==allowance);
            }
            return new Note(finished,inputs,rest,rounding,gross ? allowance : null,
                    charge==0 ? null : charge,transfer==0 ? null : transfer);
        }
    }

    record Activity(Long orders, Long backlog, Long systems) {
        static Activity parse(Report report, CSVRecord r) {
            require(report.key().end().toString().equals(r.get("end")));
            int year = report.key().end().getYear();
            long orders = entry(r,"orders",year<=2022);
            long backlog = entry(r,"backlog",year<=2022);
            positive(r.get("orders_page"));
            positive(r.get("sales_page"));
            long systems = positive(r.get("systems"));
            long total = systems+positive(r.get("mechatronics"))+positive(r.get("services"));
            var elimination = r.get("elimination");
            if (year<2024) {
                require(elimination.startsWith("-"));
                total -= positive(elimination.substring(1));
            } else require(elimination.isEmpty());
            require(total==report.figures().sales());
            return new Activity(orders==0 ? null : orders,backlog==0 ? null : backlog,systems);
        }
    }

    private static List<Object[]> audit(List<Report> reports, List<CSVRecord> notes, List<CSVRecord> orders) {
        require(reports.size()==notes.size() && orders.size()==8);
        List<Object[]> results = new ArrayList<>();
        Note last = null;
        int k = 0;
        for (int i=0; i<reports.size(); i++) {
            Report r = reports.get(i);
            var key = r.key();
            Note n = Note.parse(r,notes.get(i),i%8==0 ? null : last);
            Activity business = key.id().equals("advantest") ? Activity.parse(r,orders.get(k++))
                    : new Activity(null,null,null);
            var before = i%8==0 || r.seam() ? null : reports.get(i-1).figures();
            boolean paired = before!=null && i%8!=7 && !reports.get(i+1).seam();
            String larger = null;
            if (paired && r.figures().stock()>before.stock()) {
                long diff = (n.finished()-last.finished())-(n.inputs()-last.inputs());
                larger = diff==0 ? "equal" : diff>0 ? "finished" : "inputs";
            }
            results.add(new Object[]{key.id(),key.end(),n.finished(),n.inputs(),n.rest(),n.rounding(),
                    n.allowance(),n.charge(),n.transfer(),business.orders(),business.backlog(),business.systems(),
                    before==null ? null : r.figures().stock()-before.stock(),
                    before==null ? null : n.finished()-last.finished(),
                    before==null ? null : n.inputs()-last.inputs(),
                    before==null ? null : n.rest()-last.rest(),
                    before==null ? null : n.rounding()-last.rounding(),larger,
                    paired ? r.figures().group(before) : null,
                    paired ? r.figures().outcome(reports.get(i+1).figures()) : null,
                    larger==null ? null : InventoryAudit.averageUp(reports,i)});
            last = n;
        }
        return results;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        if (args.length!=5) {
            err.println(HELP);
            return 2;
        }
        try {
            var rows = audit(InventoryAudit.load(Path.of(args[1]),Path.of(args[2])),
                    read(Path.of(args[3]),NOTES),read(Path.of(args[4]),ORDERS));
            var csv = new CSVPrinter(out,CSVFormat.RFC4180);
            csv.printRecord((Object[])OUTPUT.split(","));
            for (Object[] row : rows) csv.printRecord(row);
            csv.flush();
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException ex) {
            err.println("Cannot verify inventory notes: "+ex.getMessage());
            return 1;
        }
    }
}
