package filings.exits;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.function.Consumer;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.CSVRecord;
import org.apache.commons.csv.DuplicateHeaderMode;
import static filings.exits.ExitWindow.*;

/** Read the two private tables generated from the original, receipt-checked decade run. */
public final class ExitAudit {
    private ExitAudit() {}
    public static final String HELP = "java -jar filing-audit.jar cn-exits PRIVATE_INPUT_DIRECTORY";
    private static final CSVFormat INPUT = CSVFormat.RFC4180.builder().setHeader()
            .setSkipHeaderRecord(true).setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();

    private static void read(Path file, Consumer<CSVRecord> consume) throws IOException {
        try (var in = Files.newBufferedReader(file); var records = INPUT.parse(in)) {
            for (var r : records) {
                if (!r.isConsistent()) throw new IllegalArgumentException("Malformed CSV row");
                consume.accept(r);
            }
        }
    }

    private record Session(LocalDate target, int offset) {}
    private record Group(String study, int year) {}
    private record Dates(LocalDate entry, LocalDate target) {}
    private record Member(Group group, String symbol) {}

    static List<Finding> reconcile(Path dir) throws IOException {
        var windows = new HashMap<Key,List<Quote>>();
        var calendar = new HashMap<Session,LocalDate>();
        read(dir.resolve("quotes.csv"), r -> {
            var key = Key.from(r);
            var q = Quote.from(r);
            var session = new Session(key.target(), q.offset());
            if (!calendar.computeIfAbsent(session, s -> q.day()).equals(q.day()))
                throw new IllegalArgumentException("Securities disagree on session dates");
            windows.computeIfAbsent(key, k -> new ArrayList<>()).add(q);
        });
        var known = new HashSet<Member>();
        var sides = new HashMap<Group,Integer>();
        var annual = new HashMap<Integer,Dates>();
        var used = new HashSet<Key>();
        var findings = new ArrayList<Finding>();
        read(dir.resolve("positions.csv"), r -> {
            var p = Position.from(r);
            var dates = new Dates(p.entry(),p.key().target());
            var group = new Group(p.study(), p.year());
            if (!known.add(new Member(group, p.key().symbol())))
                throw new IllegalArgumentException("Repeated assignment");
            if (!annual.computeIfAbsent(p.year(), y -> dates).equals(dates))
                throw new IllegalArgumentException("Inconsistent entry or target");
            sides.merge(group, p.side() == Side.high ? 1 : -1, Integer::sum);
            used.add(p.key());
            findings.add(check(p, windows.getOrDefault(p.key(), List.of())));
        });
        if (findings.isEmpty() || !used.equals(windows.keySet()) || sides.values().stream().anyMatch(v -> v!=0))
            throw new IllegalArgumentException("Empty or unmatched cohort");
        return findings;
    }

    private static void export(List<Finding> findings, PrintStream out) throws IOException {
        var csv = new CSVPrinter(out, CSVFormat.RFC4180);
        csv.printRecord("study","year","symbol","side","reason","limit","identity","offset","later","risk","change");
        for (var f : findings) {
            var p = f.position();
            var q = f.delayed();
            csv.printRecord(p.study(), p.year(), p.key().symbol(), p.side(), f.reason(), f.atTarget(), f.identity(),
                    q == null ? null : q.offset(), q == null ? null : FORMAT.format(q.day()),
                    q == null ? null : q.risk(p.side()), q == null ? null : q.change(p));
        }
        csv.flush();
        if (out.checkError()) throw new IOException("Output failed");
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        try {
            if (args.length != 2) {
                err.println(HELP);
                return 2;
            }
            if (args[1].equals("--help")) out.println(HELP);
            else export(reconcile(Path.of(args[1])), out);
            return 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException e) {
            err.println("Exit audit error: " + e.getMessage());
            return 2;
        }
    }
}
