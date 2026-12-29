package filings.jp;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.core.JsonToken;
import com.fasterxml.jackson.core.StreamReadFeature;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;

/** Read the daily lists independently. Emit a private membership comparison, never a price signal. */
public final class JapanWindow {
    public static final String HELP = "java -jar filing-audit.jar jp-window DIRECTORY.csv INDEX_DIR";
    static final LocalDate START = LocalDate.of(2016, 12, 29);
    static final LocalDate END = LocalDate.of(2026, 12, 28);
    static final DateTimeFormatter STAMP = DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm")
        .withResolverStyle(java.time.format.ResolverStyle.STRICT);
    static final JsonFactory JSON = JsonFactory.builder().enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build();
    private static final Set<String> FIELDS = Set.of("docTypeCode", "docID", "edinetCode", "secCode",
            "periodStart", "periodEnd", "parentDocID", "submitDateTime", "ordinanceCode", "formCode",
            "withdrawalStatus", "disclosureStatus", "docInfoEditStatus", "pdfFlag", "xbrlFlag");
    record Event(String id, String issuer, String code, String start, String end,
                 String parent, LocalDate submitted, LocalTime time) {
        LocalDate periodEnd() { return LocalDate.parse(end); }
        String key() { return issuer + "/" + periodEnd().getYear(); }
        String clock(boolean standard) {
            int year = periodEnd().getYear();
            if (!standard || !periodEnd().equals(LocalDate.of(year,3,31))
                    || !submitted.equals(LocalDate.of(year,6,30))) return "";
            if (submitted.getDayOfWeek().getValue()>5) return "weekend";
            if (time.isBefore(LocalTime.of(9,0))) return "pre_open";
            int closeMinute = submitted.isBefore(LocalDate.of(2024,11,5)) ? 0 : 30;
            return time.isBefore(LocalTime.of(15,closeMinute)) ? "pre_close" : "after";
        }
    }

    final Map<String,String> directory;
    final Map<String,Event> originals = new HashMap<>(), corrections = new HashMap<>();
    final Set<String> ambiguous = new HashSet<>(), repeated = new HashSet<>();
    final Map<String,Event> selected = new TreeMap<>();
    final Map<String,Integer> uses = new HashMap<>();

    JapanWindow(Map<String,String> directory) { this.directory = directory; }

    static void require(boolean condition) {
        if (!condition) throw new IllegalArgumentException("Unexpected EDINET input");
    }

    static void file(Path path, long limit) throws IOException {
        require(Files.isRegularFile(path, LinkOption.NOFOLLOW_LINKS)
                && path.toAbsolutePath().equals(path.toRealPath())
                && Files.size(path)>0 && Files.size(path)<=limit);
    }

    static Map<String,String> directory(Path path) throws IOException {
        file(path, 2_000_000);
        var companies = new HashMap<String,String>();
        try (var reader = Files.newBufferedReader(path);
             var rows = CSVFormat.DEFAULT.builder().setHeader().setSkipHeaderRecord(true).get().parse(reader)) {
            require(rows.getHeaderNames().equals(List.of("id", "code", "close", "industry")));
            for (var row : rows) {
                String code = row.get("code"), issuer = row.get("id");
                require(row.isConsistent() && code.matches("[0-9A-Z]{4}0") && issuer.matches("E[0-9]{5}")
                        && companies.putIfAbsent(issuer,code)==null);
            }
        }
        require(companies.size()==3812 && new HashSet<>(companies.values()).size()==3812);
        return companies;
    }

    void record(LocalDate day, Map<String,String> data) {
        var stats = calendar.computeIfAbsent(day.getYear(), k -> new HashMap<>());
        stats.merge("records",1,Integer::sum);
        boolean original = "120".equals(data.get("docTypeCode"));
        if (!original && !"130".equals(data.get("docTypeCode"))) return;
        stats.merge(original ? "originals" : "amendments",1,Integer::sum);
        if (original) {
            if (!"0".equals(data.get("docInfoEditStatus"))) stats.merge("edited",1,Integer::sum);
            if (!"0".equals(data.get("withdrawalStatus"))) stats.merge("withdrawn",1,Integer::sum);
            if (!"0".equals(data.get("disclosureStatus"))) stats.merge("restricted",1,Integer::sum);
        }
        var stamp = LocalDateTime.parse(data.get("submitDateTime"),STAMP);
        var event = new Event(data.get("docID"), data.get("edinetCode"), data.get("secCode"),
                data.get("periodStart"), data.get("periodEnd"), data.get("parentDocID"),
                stamp.toLocalDate(), stamp.toLocalTime());
        String id = event.id();
        require(id.matches("[A-Z0-9]{8}") && event.issuer().matches("E[0-9]{5}"));
        require(!(original ? corrections : originals).containsKey(id));
        Event existing = (original ? originals : corrections).putIfAbsent(id,event);
        if (existing!=null) {
            if (original) repeated.add(id);
            else repeats++;
            if (!existing.equals(event)) ambiguous.add(id);
        }
        if (!original || event.end()==null || !day.equals(event.submitted())
                || !"010".equals(data.get("ordinanceCode")) || !"030000".equals(data.get("formCode"))
                || event.code()==null || !event.code().equals(directory.get(event.issuer()))
                || event.periodEnd().getYear()<2016 || event.periodEnd().getYear()>2025
                || !"1".equals(data.get("pdfFlag")) || !"1".equals(data.get("xbrlFlag"))
                || !"0".equals(data.get("withdrawalStatus")) || !"0".equals(data.get("disclosureStatus"))
                || !"0".equals(data.get("docInfoEditStatus"))) return;
        require(selected.putIfAbsent(id,event)==null);
        uses.merge(event.key(),1,Integer::sum);
        stats.merge("eligible",1,Integer::sum);
    }

    void load(LocalDate day, JsonParser p) throws IOException {
        require(p.nextToken()==JsonToken.START_OBJECT);
        calendar.computeIfAbsent(day.getYear(), k -> new HashMap<>()).merge("days",1,Integer::sum);
        boolean found = false;
        while (p.nextToken()!=JsonToken.END_OBJECT) {
            require(p.currentToken()==JsonToken.FIELD_NAME);
            if (!"results".equals(p.currentName())) {
                p.nextToken();
                p.skipChildren();
                continue;
            }
            require(!found && p.nextToken()==JsonToken.START_ARRAY);
            found = true;
            while (p.nextToken()!=JsonToken.END_ARRAY) {
                require(p.currentToken()==JsonToken.START_OBJECT);
                var row = new HashMap<String,String>();
                while (p.nextToken()!=JsonToken.END_OBJECT) {
                    require(p.currentToken()==JsonToken.FIELD_NAME);
                    String key = p.currentName();
                    p.nextToken();
                    if (FIELDS.contains(key)) {
                        require(p.currentToken()==JsonToken.VALUE_NULL || p.currentToken()==JsonToken.VALUE_STRING);
                        row.put(key,p.getValueAsString());
                    } else p.skipChildren();
                }
                record(day,row);
            }
        }
        require(found && p.nextToken()==null);
    }

    static final List<String> COUNTS = List.of("days", "records", "originals", "amendments",
            "eligible", "edited", "withdrawn", "restricted");
    static final List<String> LINKS = List.of("unresolved","issuer","earlier","matched","code_change",
            "ambiguous","repeats","affected");
    final Map<Integer,Map<String,Integer>> calendar = new TreeMap<>();
    int repeats = 0;

    record Links(Map<String,LocalDate> first, Map<String,Integer> counts) {}

    Links changes() {
        var changes = new HashMap<String,LocalDate>();
        var counts = new HashMap<String,Integer>();
        counts.put("repeats",repeats);
        for (var current : corrections.values()) {
            var parent = originals.get(current.parent());
            String key;
            if (ambiguous.contains(current.id()) || (parent!=null && ambiguous.contains(parent.id()))) {
                key = "ambiguous";
            } else if (parent==null) {
                key = "unresolved";
            } else if (!current.issuer().equals(parent.issuer())) {
                key = "issuer";
            } else if (current.submitted().atTime(current.time()).isBefore(parent.submitted().atTime(parent.time()))) {
                key = "earlier";
            } else {
                key = "matched";
                if (!java.util.Objects.equals(parent.code(),current.code())) counts.merge("code_change",1,Integer::sum);
                changes.merge(parent.id(),current.submitted(),(a,b)->a.isAfter(b)? b:a);
            }
            counts.merge(key,1,Integer::sum);
        }
        counts.put("affected",changes.size());
        return new Links(changes,counts);
    }

    void statistics(CSVPrinter csv, Map<String,Integer> links) throws IOException {
        for (var year : calendar.entrySet()) {
            csv.print(year.getKey());
            for (String key : COUNTS) csv.print(year.getValue().getOrDefault(key,0));
            csv.println();
        }
        csv.print("links");
        for (String key : LINKS) csv.print(links.getOrDefault(key,0));
        csv.println();
    }

    void output(CSVPrinter csv) throws IOException {
        var links = changes();
        statistics(csv,links.counts());
        var changes = links.first();
        csv.printRecord("doc", "issuer", "start", "end", "filed", "minute", "clock", "changed", "unique",
                        "standard", "day90", "month3", "followed", "changed365");
        for (var e : selected.values()) {
            var end = e.periodEnd();
            var submitted = e.submitted();
            var changed = changes.get(e.id());
            boolean unique = !repeated.contains(e.id()) && uses.get(e.key())==1;
            long length = e.start()==null ? 0 : ChronoUnit.DAYS.between(LocalDate.parse(e.start()),end)+1;
            boolean standard = unique && length>=350 && length<=380 && !submitted.isBefore(end);
            boolean observed = standard && !submitted.plusDays(365).isAfter(END);
            csv.printRecord(e.id(), e.issuer(), e.start(), end, submitted, e.time(), e.clock(standard),
                    changed, unique, standard,
                    standard && !submitted.isAfter(end.plusDays(90)),
                    standard && !submitted.isAfter(end.plusMonths(3)),
                    observed, observed && changed!=null && !changed.isAfter(submitted.plusDays(365)));
        }
        csv.flush();
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length!=3) { err.println(HELP); return 2; }
        try {
            var index = new JapanWindow(directory(Path.of(args[1])));
            Path base = Path.of(args[2]);
            for (var day=START; !day.isAfter(END); day=day.plusDays(1)) {
                Path path = base.resolve(day+".json");
                file(path,16_777_216);
                try (var parser = JSON.createParser(Files.readAllBytes(path))) {
                    index.load(day, parser);
                }
            }
            index.output(new CSVPrinter(out, CSVFormat.DEFAULT));
            return out.checkError()? 1:0;
        } catch (RuntimeException | IOException e) {
            err.println("Could not verify EDINET annual list inputs");
            return 1;
        }
    }
}
