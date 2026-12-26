package filings.exits;

import com.fasterxml.jackson.core.JsonFactory;
import java.io.IOException;
import java.io.PrintStream;
import java.io.StringWriter;
import java.io.UncheckedIOException;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import org.apache.commons.csv.CSVRecord;
import static filings.exits.ExitWindow.*;

/** Rebuild the date comparison from the original assignments, without the Python gap or return tables. */
public final class NoticeAudit {
    private NoticeAudit() {}
    public static final String HELP = "java -jar filing-audit.jar cn-notices POSITIONS.csv DELISTING_TERMS.csv";

    private record Assignment(String study, Key key) {}
    private record Window(LocalDate entry, LocalDate delisted, boolean missing) {}
    private record Event(String symbol, LocalDate delisted) {}
    private record Notice(LocalDate posted, LocalDate other, LocalDate start, String board) {
        static Notice from(CSVRecord row, LocalDate ended) {
            String board = row.get("board_code");
            boolean schedule = row.get("form").equals("transfer_notice");
            boolean requireCode = switch (row.get("form")) {
                case "exchange", "election" -> false;
                case "registration", "transfer_notice", "board_record" -> true;
                default -> throw new IllegalArgumentException("Unknown notice");
            };
            var start = date(row.get("announced_start"));
            var other = date(row.get("alternate_delisted"));
            var posted = date(row.get("source_date"));
            if (ended == null || posted == null || ended.equals(other)
                    || (requireCode ? !board.matches("400[0-9]{3}") : !board.isEmpty())
                    || schedule != (start != null)
                    || (schedule && (!start.isAfter(ended) || posted.isAfter(start)
                                    || (other != null && !start.isAfter(other)))))
                throw new IllegalArgumentException("Invalid notice timeline");
            return new Notice(posted, other, start, board);
        }
    }

    private static Map<Event, Notice> register(Path file) throws IOException {
        var notices = new HashMap<Event, Notice>();
        var symbols = new HashSet<String>();
        var codes = new HashSet<String>();
        ExitAudit.read(file, row -> {
            var event = new Event(row.get("symbol"),date(row.get("delisted")));
            var notice = Notice.from(row, event.delisted);
            if (!symbols.add(event.symbol) || (!notice.board.isEmpty() && !codes.add(notice.board)))
                throw new IllegalArgumentException("Repeated security identifier");
            notices.put(event, notice);
        });
        if (notices.isEmpty()) throw new IllegalArgumentException("Empty notice register");
        return notices;
    }

    private static Map<Key, Window> windows(Path file) throws IOException {
        var windows = new HashMap<Key, Window>();
        var assignments = new HashSet<Assignment>();
        ExitAudit.read(file, row -> {
            Position p = Position.from(row);
            Window w = new Window(p.entry(), p.delisted(), p.original() == null);
            if (!assignments.add(new Assignment(p.study(),p.key()))
                    || !windows.computeIfAbsent(p.key(), key -> w).equals(w))
                throw new IllegalArgumentException("Repeated or inconsistent assignment");
        });
        return windows;
    }

    private static String counts(Path positions, Path terms) throws IOException {
        var notices = register(terms);
        var used = new HashSet<Event>();
        int delisted=0, missing=0, codes=0, conflicts=0, later=0, starts=0, deferred=0;
        for (var row : windows(positions).entrySet()) {
            Key key = row.getKey();
            Window w = row.getValue();
            if (!w.missing || w.delisted == null || w.delisted.isAfter(key.target())) continue;
            if (!w.delisted.isAfter(w.entry)) throw new IllegalArgumentException("Delisted by entry");
            delisted++;
            Event event = new Event(key.symbol(),w.delisted);
            Notice n = notices.get(event);
            if (n == null) {
                missing++;
                continue;
            }
            used.add(event);
            if (n.other != null) {
                if (!n.other.isAfter(w.entry) || n.other.isAfter(key.target()))
                    throw new IllegalArgumentException("Disputed delisting window");
                conflicts++;
            }
            if (!n.board.isEmpty()) codes++;
            if (n.posted.isAfter(key.target())) later++;
            if (n.start != null) {
                starts++;
                if (n.start.isAfter(key.target())) deferred++;
            }
        }
        if (!used.equals(notices.keySet())) throw new IllegalArgumentException("Unmatched public event");
        StringWriter result = new StringWriter();
        try (var json = new JsonFactory().createGenerator(result)) {
            json.writeStartObject();
            json.writeNumberField("delisted", delisted);
            json.writeNumberField("unreviewed", missing);
            json.writeNumberField("board_codes", codes);
            json.writeNumberField("date_conflicts", conflicts);
            json.writeNumberField("sources_later", later);
            json.writeNumberField("announced_starts", starts);
            json.writeNumberField("starts_later", deferred);
            json.writeEndObject();
        }
        return result.toString();
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        try {
            if (args.length == 2 && args[1].equals("--help")) out.println(HELP);
            else if (args.length == 3) out.println(counts(Path.of(args[1]), Path.of(args[2])));
            else {
                err.println(HELP);
                return 2;
            }
            return out.checkError() ? 2 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException e) {
            err.println("Could not reconcile assignments and notices. Check input files, keys and dates.");
            return 2;
        }
    }
}
