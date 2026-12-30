package filings.rd;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonGenerator;
import com.fasterxml.jackson.core.JsonToken;
import com.fasterxml.jackson.core.StreamReadFeature;
import filings.model.VenueSelection;
import filings.model.VenueSelection.Actual;
import filings.model.VenueSelection.FirmScore;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/** Independently join the two sealed, non-reserved populations and replay sales forecasts. */
public final class SelectionAudit {
    private SelectionAudit() {}

    public static final String HELP = "java -jar filing-audit.jar rd-selection COMPONENTS.csv REPORTS.json";
    private static final String COMPONENTS = "bef691aecfcace5b402d66c7698f405998fcd0900f2977a65575c81f822a2e9a";
    private static final String REPORTS = "fe0ee67f6dd568231a7ad39df0e03b767b44b8ed5a9b1ed5e992b9f91bc2a583";
    private static final JsonFactory JSON = JsonFactory.builder()
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build();
    private static final Pattern DAY = Pattern.compile(
            "https://static\\.cninfo\\.com\\.cn/finalpage/([0-9-]{10})/[0-9]+\\.(?:pdf|PDF)");

    static byte[] sealed(Path input, String expected, int limit) throws IOException {
        if (!input.toRealPath().equals(input) || !Files.isRegularFile(input) || Files.size(input)>limit)
            throw new IllegalArgumentException("Use a canonical input file");
        byte[] data=Files.readAllBytes(input);
        try {
            byte[] digest=MessageDigest.getInstance("SHA-256").digest(data);
            if (!expected.equals(HexFormat.of().formatHex(digest))) throw new IllegalArgumentException("Changed file");
        } catch (NoSuchAlgorithmException ex) {
            throw new IllegalStateException(ex);
        }
        return data;
    }

    record Reports(Map<String,String> classes, Set<String> pilot) {
        String category(String symbol,int year) {
            if (!symbol.matches("(?:(?:60|68)[0-9]{4}\\.SH|(?:00|30)[0-9]{4}\\.SZ)"))
                throw new IllegalArgumentException("Invalid ticker");
            if (pilot.contains(symbol)) return "pilot";
            return classes.getOrDefault(year+symbol,"unmatched");
        }
    }

    static String classify(Map<String,String> row, int year) {
        var match=DAY.matcher(row.get("url"));
        if (!match.matches()) throw new IllegalArgumentException("Invalid announcement");
        LocalDate day=LocalDate.parse(match.group(1));
        if (day.getYear()!=year+1) throw new IllegalArgumentException("Unexpected year");
        if (day.getMonthValue()>5) return "late";
        if (!"ok".equals(row.get("status"))) return "unreadable";
        if (Integer.parseInt(row.get("heading_page"))>0 || Integer.parseInt(row.get("nearby_page"))>0)
            return "original";
        return Integer.parseInt(row.get("outlook_page"))>0 ? "added" : "miss";
    }

    static Reports index(byte[] reports) throws IOException {
        var pilot=new HashSet<String>();
        var groups=new HashMap<String,String>();
        var expanded=new HashSet<String>();
        try (var input=JSON.createParser(reports)) {
            if (input.nextToken()!=JsonToken.START_ARRAY) throw new IllegalArgumentException();
            while (input.nextToken()!=JsonToken.END_ARRAY) {
                if (input.currentToken()!=JsonToken.START_OBJECT) throw new IllegalArgumentException();
                var row=new HashMap<String,String>();
                while (input.nextToken()!=JsonToken.END_OBJECT) {
                    if (input.currentToken()!=JsonToken.FIELD_NAME) throw new IllegalArgumentException();
                    String key=input.currentName();
                    input.nextToken();
                    row.put(key,input.getValueAsString());
                    input.skipChildren();
                }
                String id=row.get("code")+"."+row.get("exchange");
                int year=Integer.parseInt(row.get("year"));
                switch (row.get("group")) {
                    case "pilot","other_pilot_year" -> pilot.add(id);
                    case "expansion" -> expanded.add(id);
                    default -> throw new IllegalArgumentException("Unexpected filing group");
                }
                if (groups.put(year+id,classify(row,year))!=null) throw new IllegalArgumentException("Duplicate");
            }
            if (input.nextToken()!=null || pilot.stream().anyMatch(expanded::contains))
                throw new IllegalArgumentException("Inconsistent population");
        }
        return new Reports(groups,pilot);
    }

    static VenueSelection.Year annual(int year, List<Observation> rows, Reports gate,
            List<LagForecast.Example> training) {
        var base=LagForecast.fit(training,List.of(LagForecast.Example::sales));
        var full=LagForecast.fit(training,List.of(LagForecast.Example::sales,LagForecast.Example::current));
        var ranks=new Ranks(rows);
        double[] h=ranks.centered(Observation::history), i=ranks.centered(Observation::intensity);
        var firms=new ArrayList<FirmScore>();
        int n=rows.size();
        for (int k=0;k<n;k++) {
            var row=rows.get(k);
            double history=h[k]/n;
            firms.add(new FirmScore(row.id(),row.sector(),gate.category(row.id(),year),
                    base[0]*history, full[0]*history+full[1]*(i[k]/n)));
        }
        var paired=WindowAudit.eligible(rows.stream().filter(r->r.next()!=null).toList());
        var future=new Ranks(paired);
        double[] centered=future.centered(Observation::next), order=future.rank(Observation::next);
        var labels=new HashMap<String,Actual>();
        for (int k=0;k<paired.size();k++) {
            labels.put(paired.get(k).id(),new Actual(centered[k]/paired.size(),order[k]/paired.size()));
        }
        return VenueSelection.year(year,training.size(),firms,labels);
    }

    static List<VenueSelection.Year> calculate(Map<String,List<Observation>> samples, Reports gate) {
        var previous=new HashMap<Integer,List<LagForecast.Example>>();
        var history=new ArrayList<LagForecast.Example>();
        var annual=new ArrayList<VenueSelection.Year>();
        for (int year=2020;year<=2024;year++) {
            var formed=WindowAudit.eligible(samples.get("CN"+year));
            if (year>=2022) {
                var batch=previous.get(year-2);
                if (batch.isEmpty()) throw new IllegalArgumentException("Incomplete training years");
                history.addAll(batch);
                annual.add(annual(year,formed,gate,history));
            }
            var paired=WindowAudit.eligible(formed.stream().filter(r->r.next()!=null).toList());
            previous.put(year,LagForecast.examples(formed,paired));
        }
        return annual;
    }

    private static void write(JsonGenerator g,Object value) throws IOException {
        switch (value) {
            case Map<?,?> rows -> {
                g.writeStartObject();
                for (var row:rows.entrySet()) {
                    g.writeFieldName((String)row.getKey());
                    write(g,row.getValue());
                }
                g.writeEndObject();
            }
            case List<?> rows -> {
                g.writeStartArray();
                for (var row:rows) write(g,row);
                g.writeEndArray();
            }
            case Double d when Double.isFinite(d) -> g.writeNumber(d);
            case Long n -> g.writeNumber(n);
            case Integer n -> g.writeNumber(n);
            case String s -> g.writeString(s);
            default -> throw new IllegalArgumentException("Unexpected audit value");
        }
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && "--help".equals(args[1])) { out.println(HELP); return 0; }
        if (args.length!=3) { err.println(HELP); return 2; }
        try {
            var components=sealed(Path.of(args[1]),COMPONENTS,20_000_000);
            var reports=index(sealed(Path.of(args[2]),REPORTS,96_000_000));
            if (reports.pilot.size()!=20 || reports.classes.size()!=12636) throw new IllegalArgumentException();
            var samples=WindowAudit.readComponents(
                    new InputStreamReader(new ByteArrayInputStream(components),StandardCharsets.UTF_8));
            var periods=calculate(samples,reports);
            try (var g=JSON.createGenerator(out)) {
                g.disable(JsonGenerator.Feature.AUTO_CLOSE_TARGET);
                write(g,Map.of("annual",periods.stream().map(VenueSelection.Year::data).toList(),
                        "checks",periods.stream().map(VenueSelection.Year::checks).toList()));
            }
            if (out.checkError()) throw new IOException();
            return 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException e) {
            err.println("Check the two sealed R&D inputs and the local audit output.");
            return 2;
        }
    }
}
