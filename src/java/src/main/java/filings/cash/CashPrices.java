package filings.cash;

import static filings.cash.CashForecast.Model.BASE;
import static filings.cash.CashForecast.Model.SEPARATE;
import static filings.cash.CashForecast.Model.SUM;

import filings.model.RankRidge;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.channels.Channels;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.PosixFilePermissions;
import java.time.DateTimeException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.function.ToDoubleFunction;
import java.util.stream.Collectors;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;

/** A private retrospective comparison. Never emit company scores or identifiers. */
public final class CashPrices {
    private CashPrices() {}
    public static final String HELP = "java -jar filing-audit.jar cash-prices ACCOUNTS.csv COHORT_DIR NEW_PRIVATE.csv";
    private static final double FEES = 4*.0025;

    record Firm(CashForecast.Example row, double[] controls, double base, double total, double split) {
        String id() { return row.entry().symbol(); }
        String industry() { return row.entry().industry(); }
        Double surprise() { return row.outcome()==null ? null : row.outcome()-base; }
    }

    private static List<Firm> forecasts(CashForecast.Window window, double[][] ranks, double[] sum) {
        var base = BASE.coefficients(window.history());
        var separate = SEPARATE.coefficients(window.history());
        var sample = new ArrayList<Firm>();
        for (int i=0; i<window.formed().size(); i++) {
            var example = window.formed().get(i);
            double start = BASE.predict(base,example);
            sample.add(new Firm(example,ranks[i],start,SUM.predict(sum,example)-start,
                    SEPARATE.predict(separate,example)-start));
        }
        return sample;
    }

    static ToDoubleFunction<Firm> adjusted(List<Firm> sample) {
        var controls = new ArrayList<ToDoubleFunction<Firm>>();
        controls.add(r -> 1.0);
        controls.add(r -> r.row().cash());
        controls.add(r -> r.row().profit());
        for (int j=0; j<MarketControls.FIELDS.size(); j++) {
            int index = j;
            controls.add(r -> r.controls()[index]);
        }
        var beta = RankRidge.leastSquares(sample,controls,Firm::total);
        return r -> {
            double value = r.total();
            for (int j=0; j<beta.length; j++) value -= beta[j]*controls.get(j).applyAsDouble(r);
            return value;
        };
    }

    record Tails(List<Firm> low, List<Firm> high, int nearTies) {
        int width() { return low.size(); }

        double difference(ToDoubleFunction<Firm> metric) {
            return high.stream().mapToDouble(metric).average().orElseThrow()
                  - low.stream().mapToDouble(metric).average().orElseThrow();
        }
    }

    static Tails select(List<Firm> firms, ToDoubleFunction<Firm> score) {
        var ordered = firms.stream().sorted(Comparator.comparingDouble(score).thenComparing(Firm::id)).toList();
        int n = ordered.size(), k = n/5;
        if (k<6 || score.applyAsDouble(ordered.get(n-k))-score.applyAsDouble(ordered.get(k-1))<=1e-8)
            throw new IllegalArgumentException("Too few firms or indistinguishable tails");
        int ties = 0;
        for (int cut : new int[]{k,n-k}) {
            if (score.applyAsDouble(ordered.get(cut))-score.applyAsDouble(ordered.get(cut-1))<1e-12) ties++;
        }
        return new Tails(ordered.subList(0,k),ordered.subList(n-k,n),ties);
    }

    private static int overlap(List<Firm> a, List<Firm> b) {
        var ids = a.stream().map(Firm::id).collect(Collectors.toSet());
        return (int)b.stream().filter(r -> ids.contains(r.id())).count();
    }

    private static void overlap(Map<String,Object> row, String prefix, Tails tails, Tails other) {
        row.put(prefix+"_low",other==null ? null : overlap(tails.low(),other.low()));
        row.put(prefix+"_high",other==null ? null : overlap(tails.high(),other.high()));
    }

    record Values(int missing, double sum, Double mean) {}

    private static Values observed(List<Firm> firms, Function<Firm,Double> value) {
        var stats = firms.stream().map(value).filter(java.util.Objects::nonNull)
                .mapToDouble(Double::doubleValue).summaryStatistics();
        return new Values(firms.size()-(int)stats.getCount(),stats.getSum(),
                stats.getCount()==0 ? null : stats.getAverage());
    }

    private static Map<String,List<Double>> byIndustry(List<Firm> side, Function<Firm,Double> price) {
        var groups = new HashMap<String,List<Double>>();
        for (var firm : side) {
            var value = price.apply(firm);
            if (value!=null) groups.computeIfAbsent(firm.industry(),x -> new ArrayList<>()).add(value);
        }
        return groups;
    }

    private static double mean(List<Double> values) {
        return values.stream().mapToDouble(Double::doubleValue).average().orElseThrow();
    }

    static void prices(Map<String,Object> row, Tails tails, Function<Firm,Double> price) {
        var low = observed(tails.low(),price);
        var high = observed(tails.high(),price);
        row.put("missing_low",low.missing());
        row.put("missing_high",high.missing());
        Double gross = high.mean()==null || low.mean()==null ? null : high.mean()-low.mean();
        row.put("gross",gross);
        row.put("after_cost",gross==null ? null : gross-FEES);
        row.put("adverse",(high.sum()-high.missing()-low.sum()-low.missing())/tails.width()-FEES);

        // Compare only industries represented on both sides. Weight each by its smaller observed count.
        var a = byIndustry(tails.low(),price);
        var b = byIndustry(tails.high(),price);
        int groups = 0, support = 0;
        double weighted = 0;
        for (var sector : a.keySet()) {
            if (!b.containsKey(sector)) continue;
            groups++;
            int weight = Math.min(a.get(sector).size(),b.get(sector).size());
            support += weight;
            weighted += weight*(mean(b.get(sector))-mean(a.get(sector)));
        }
        row.put("industries",groups);
        row.put("support",support);
        row.put("within_gross",support==0 ? null : weighted/support);
    }

    private static Map<String,Object> describe(CashForecast.Window window, String model,
                                                ToDoubleFunction<Firm> score, double weight,
                                                Tails tails, Tails total, Tails previous) {
        var row = new LinkedHashMap<String,Object>();
        row.put("year",window.year());
        row.put("model",model);
        row.put("formed",window.formed().size());
        row.put("train_end",window.last());
        row.put("train_n",window.history().size());
        row.put("sum_beta",weight);
        row.put("width",tails.width());
        row.put("near_ties",tails.nearTies());
        row.put("prior_width",previous==null ? null : previous.width());
        overlap(row,"prior",tails,previous);
        overlap(row,"total",tails,total);
        row.put("selection_gap",tails.difference(score));
        row.put("forecast_gap",tails.difference(model.equals("split") ? Firm::split : Firm::total));
        var low = observed(tails.low(),Firm::surprise);
        var high = observed(tails.high(),Firm::surprise);
        row.put("no_outcome_low",low.missing());
        row.put("no_outcome_high",high.missing());
        row.put("surprise_gap",high.mean()==null || low.mean()==null ? null : high.mean()-low.mean());
        row.put("sum",tails.difference(r -> r.row().sum()));
        row.put("ocf",tails.difference(r -> r.row().cash()));
        row.put("profit",tails.difference(r -> r.row().profit()));
        for (int j=0; j<MarketControls.FIELDS.size(); j++) {
            int index = j;
            row.put(MarketControls.FIELDS.get(j),tails.difference(r -> r.controls()[index]));
        }
        return row;
    }

    static List<Map<String,Object>> calculate(Path accounts, Path directory) throws IOException {
        var results = new ArrayList<Map<String,Object>>();
        var previous = new HashMap<String,Tails>();
        for (var window : CashForecast.windows(CashForecast.read(accounts).cn())) {
            var controls = MarketControls.ranks(directory,window);
            if (window.year()<2019) continue;
            if (window.years()<2) throw new IllegalArgumentException("Insufficient training history");
            var beta = SUM.coefficients(window.history());
            var firms = forecasts(window,controls,beta);
            var models = new LinkedHashMap<String,ToDoubleFunction<Firm>>();
            models.put("total",Firm::total);
            models.put("split",Firm::split);
            models.put("adjusted",adjusted(firms));
            var total = select(firms,Firm::total);
            for (var choice : models.entrySet()) {
                var model = choice.getKey();
                var tails = model.equals("total") ? total : select(firms,choice.getValue());
                var stats = describe(window,model,choice.getValue(),beta[2],tails,total,previous.put(model,tails));
                for (var horizon : List.of("twelve_month","three_month")) {
                    var row = new LinkedHashMap<>(stats);
                    row.put("horizon",horizon);
                    prices(row,tails,horizon.equals("twelve_month") ? f -> f.row().entry().twelveMonth()
                            : f -> f.row().entry().threeMonth());
                    results.add(row);
                }
            }
        }
        return results;
    }

    private static void save(List<Map<String,Object>> rows, Path output) throws IOException {
        Path folder = output.toAbsolutePath().getParent().toRealPath();
        for (var p=folder; p!=null; p=p.getParent()) {
            if (Files.exists(p.resolve(".git"),LinkOption.NOFOLLOW_LINKS))
                throw new IllegalArgumentException("Use a private output directory outside Git");
        }
        var file = folder.resolve(output.getFileName());
        var options = Set.of(StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
        var permissions = PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------"));
        try (var channel = file.getFileSystem().supportedFileAttributeViews().contains("posix")
                     ? Files.newByteChannel(file,options,permissions) : Files.newByteChannel(file,options);
             var csv = new CSVPrinter(Channels.newWriter(channel,StandardCharsets.UTF_8),CSVFormat.RFC4180)) {
            csv.printRecord(rows.getFirst().keySet());
            for (var row : rows) csv.printRecord(row.values());
        }
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        if (args.length!=4) {
            err.println(HELP);
            return 2;
        }
        try {
            var rows = calculate(Path.of(args[1]),Path.of(args[2]));
            save(rows,Path.of(args[3]));
            out.println("Private comparisons written: "+rows.size());
            return 0;
        } catch (IOException | java.io.UncheckedIOException | IllegalArgumentException | ArithmeticException
                 | DateTimeException e) {
            // JSON parser and number-conversion errors can contain excerpts of private inputs.
            err.println("Cannot check cash prices. Verify the input cohorts and a new private destination.");
            return 1;
        }
    }
}
