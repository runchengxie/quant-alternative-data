package filings.jp;

import static filings.jp.JapanWindow.require;
import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonGenerator;
import filings.AuditValues;
import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.MonthDay;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVRecord;

/** Independent replay from the exact jp-window output, without company labels or trained estimates. */
public final class JapanReviews {
    private JapanReviews() {}

    public static final String HELP = "java -jar filing-audit.jar jp-reviews WINDOWS.csv";
    static final String INPUT = "44026a6034fb747731f3180d8cb7adc1929c886b8f53cb94f0c163c6d4c849e7";
    static final List<String> MODELS = List.of("constant", "shift", "history", "both", "week");

    record Filing(String issuer, LocalDate end, LocalDate submitted, LocalDate amended) {
        Filing {
            require(issuer.matches("E[0-9]{5}") && !submitted.isBefore(end));
            require(amended == null || !amended.isBefore(submitted));
        }

        boolean by(LocalDate asOf) {
            return amended != null && !amended.isAfter(asOf);
        }
    }

    record Case(String issuer, int history, int shift, int week, int event) {
        int group(String model) {
            return switch (model) {
                case "constant" -> 0;
                case "shift" -> shift;
                case "history" -> history;
                case "both" -> 2 * history + shift;
                case "week" -> 2 * history + week;
                default -> throw new IllegalArgumentException("Unexpected model");
            };
        }
        String row() {
            return issuer + "|" + history + shift + week + event;
        }
    }

    static Case compare(Filing current, Filing previous) {
        int year = current.end.getYear();
        LocalDate cut = LocalDate.of(year,6,30);
        require(previous.end.plusYears(1).equals(current.end) && previous.issuer.equals(current.issuer)
                && !previous.submitted.isAfter(cut.minusYears(1)) && !current.submitted.isAfter(cut)
                && !current.by(cut));
        return new Case(current.issuer, previous.by(cut) ? 1 : 0,
                current.submitted.isBefore(previous.submitted.plusYears(1).plusWeeks(1)) ? 0 : 1,
                current.submitted.isAfter(cut.minusWeeks(1)) ? 1 : 0,
                current.by(cut.plusYears(1)) ? 1 : 0);
    }

    static List<Filing> read(byte[] input) throws IOException {
        var data = new ArrayList<Filing>();
        int lines = 0;
        try (var csv = CSVFormat.DEFAULT.parse(new java.io.StringReader(new String(input,StandardCharsets.US_ASCII)))) {
            for (CSVRecord row : csv) {
                // The first eleven calendar totals, correction counts and header belong to jp-window.
                if (++lines < 13) continue;
                if (lines == 13) {
                    require(row.toList().equals(List.of("doc","issuer","start","end","filed","minute","clock",
                            "changed","unique","standard","day90","month3","followed","changed365")));
                    continue;
                }
                require(row.size() == 14);
                if (!"true".equals(row.get(9))) continue;
                data.add(new Filing(row.get(1), LocalDate.parse(row.get(3)), LocalDate.parse(row.get(4)),
                        row.get(7).isEmpty() ? null : LocalDate.parse(row.get(7))));
            }
        }
        require(lines == 30694 + 13 && data.size() == 30464);
        return data;
    }

    // Every comparison is between ratios of counts. Compare as integers, not rounded percents.
    record Rate(int n, int d) implements Comparable<Rate> {
        Rate {
            require(d > 0 && 0 <= n && n <= d);
            int gcd = BigInteger.valueOf(n).gcd(BigInteger.valueOf(d)).intValueExact();
            n /= gcd;
            d /= gcd;
        }
        public int compareTo(Rate b) {
            return Long.compare((long)n * b.d, (long)d * b.n);
        }
        double value() { return (double)n / d; }
        @Override public String toString() { return n + "/" + d; }
    }

    record Score(Case target, Rate probability, Rate weight) {
        String row() { return target.issuer + "|" + probability + "|" + weight; }
    }

    static List<Score> allocate(List<Case> train, List<Case> test, String model, int slots) {
        require(!train.isEmpty() && slots > 0 && slots <= test.size());
        int[] totals = new int[4], hits = new int[4];
        int events = 0;
        for (var c : train) {
            int i = c.group(model);
            totals[i]++;
            hits[i] += c.event;
            events += c.event;
        }
        var predicted = new HashMap<String,Rate>();
        for (var c : test) {
            int i = c.group(model);
            Rate p = totals[i] == 0 ? new Rate(events+1, train.size()+2) : new Rate(hits[i]+1, totals[i]+2);
            require(predicted.putIfAbsent(c.issuer,p) == null);
        }
        var ordered = new ArrayList<>(test);
        ordered.sort(Comparator.<Case,Rate>comparing(c -> predicted.get(c.issuer)).reversed());
        var result = new ArrayList<Score>();
        for (int begin = 0; begin < ordered.size();) {
            int end = begin + 1;
            Rate p = predicted.get(ordered.get(begin).issuer);
            while (end < ordered.size() && p.equals(predicted.get(ordered.get(end).issuer))) end++;
            Rate weight = new Rate(Math.max(0,Math.min(slots,end)-begin), end-begin);
            for (int k=begin; k<end; k++) result.add(new Score(ordered.get(k),p,weight));
            begin = end;
        }
        return result;
    }

    static Map<String,Object> measure(List<Score> scores, Map<String,Rate> reference, int slots) {
        var result = new LinkedHashMap<String,Object>();
        int events = 0;
        double found = 0, shifted = 0, loss = 0;
        for (var s : scores) {
            double weight = s.weight.value();
            events += s.target.event;
            found += s.target.event * weight;
            shifted += Math.max(0, weight-reference.get(s.target.issuer).value());
            double difference = s.target.event - s.probability.value();
            loss += difference * difference;
        }
        result.put("precision",100 * found / slots);
        result.put("recall",events == 0 ? null : 100 * found / events);
        result.put("replaced",100 * shifted / slots);
        result.put("loss",loss / scores.size());
        return result;
    }

    static Map<String,Object> forecast(Map<Integer,List<Case>> panels, int year, int gap) {
        require(year>=2021 && year<=2025 && (gap==0 || gap==1));
        var train = new ArrayList<Case>();
        for (int i=2018; i<year-gap; i++) {
            require(panels.containsKey(i) && !panels.get(i).isEmpty());
            train.addAll(panels.get(i));
        }
        List<Case> test = panels.get(year);
        int slots = test.size()/10;
        var predictions = new LinkedHashMap<String,List<Score>>();
        for (var model : MODELS) predictions.put(model, allocate(train, test, model, slots));
        var history = new HashMap<String,Rate>();
        for (var s : predictions.get("history")) history.put(s.target.issuer, s.weight);
        var models = new LinkedHashMap<String,Object>();
        var signatures = new LinkedHashMap<String,String>();
        for (var row : predictions.entrySet()) {
            models.put(row.getKey(),measure(row.getValue(),history,slots));
            signatures.put(row.getKey(),AuditValues.signature(row.getValue().stream().map(Score::row)));
        }
        return Map.of("models",models,"trained",train.size(),"signatures",signatures);
    }

    static List<Map<String,Object>> results(List<Filing> filings) {
        var archive = new HashMap<Integer,Map<String,Filing>>();
        var march = new HashMap<Integer,Integer>();
        for (Filing f : filings) {
            int year = f.end.getYear();
            if (year<2017 || year>2025 || !MonthDay.from(f.end).equals(MonthDay.of(3,31))) continue;
            march.merge(year,1,Integer::sum);
            if (!f.submitted.isAfter(LocalDate.of(year,6,30))) {
                require(archive.computeIfAbsent(year,k->new TreeMap<>()).putIfAbsent(f.issuer,f)==null);
            }
        }
        var records = new HashMap<Integer,List<Case>>();
        var annual = new ArrayList<Map<String,Object>>();
        for (int year=2018; year<=2025; year++) {
            var available = archive.getOrDefault(year,Map.of());
            var previous = archive.getOrDefault(year-1,Map.of());
            var cases = new ArrayList<Case>();
            int missing=0, already=0;
            for (Filing filing : available.values()) {
                if (!previous.containsKey(filing.issuer)) missing++;
                else if (filing.by(LocalDate.of(year,6,30))) already++;
                else cases.add(compare(filing,previous.get(filing.issuer)));
            }
            records.put(year,cases);
            var row = new LinkedHashMap<String,Object>();
            row.put("year",year);
            row.put("march",march.getOrDefault(year,0));
            row.put("late",march.getOrDefault(year,0)-available.size());
            row.put("no_prior",missing);
            row.put("already",already);
            row.put("eligible",cases.size());
            row.put("events",cases.stream().mapToInt(Case::event).sum());
            row.put("members",AuditValues.signature(cases.stream().map(Case::row)));
            var counts = new HashMap<String,Object>();
            for (String attr : List.of("history","shift","week")) {
                int group=0, corrected=0;
                for (Case c : cases) {
                    int present = "week".equals(attr) ? c.week : c.group(attr);
                    group+=present;
                    corrected+=present*c.event;
                }
                counts.put(attr,List.of(group,corrected));
            }
            row.put("counts",counts);
            row.put("forecasts",year<2021 ? List.of() : List.of(forecast(records,year,0),forecast(records,year,1)));
            annual.add(row);
        }
        return annual;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && "--help".equals(args[1])) { out.println(HELP); return 0; }
        if (args.length!=2) { err.println(HELP); return 2; }
        try {
            var inputs = AuditValues.sealed(Path.of(args[1]), INPUT,16_777_216);
            var report = results(read(inputs));
            try (var json = new JsonFactory().createGenerator(out)) {
                json.disable(JsonGenerator.Feature.AUTO_CLOSE_TARGET);
                AuditValues.write(json,report);
            }
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException e) {
            err.println("Check the sealed local annual windows and audit output.");
            return 2;
        }
    }
}
