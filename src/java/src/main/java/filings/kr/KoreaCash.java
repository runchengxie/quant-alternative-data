package filings.kr;

import filings.model.RankAssociation;
import filings.model.RankRidge;
import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.DoubleSummaryStatistics;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.ToDoubleFunction;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;

/** Independent reconstruction from the private, typed DART panel. Never reads the Python scores. */
public final class KoreaCash {
    private KoreaCash() {}
    public static final String HELP = "java -jar filing-audit.jar kr-cash PANEL.csv";
    static final List<String> GROUPS = List.of("same","different","missing");

    record Input(double base, double spread, double flow) {}
    record Example(Input x, double target) {}

    static List<Statement> peers(List<Statement> firms) {
        var n = firms.stream().collect(Collectors.groupingBy(Statement::sector, Collectors.counting()));
        return firms.stream().filter(s -> n.get(s.sector())>=5).toList();
    }

    static String signature(Stream<String> codes) {
        try {
            var digest = MessageDigest.getInstance("SHA-256");
            codes.sorted().forEach(k -> digest.update((k+"\n").getBytes(StandardCharsets.US_ASCII)));
            return HexFormat.of().formatHex(digest.digest());
        } catch (NoSuchAlgorithmException ex) {
            throw new IllegalStateException(ex);
        }
    }

    static Map<String,Input> prepare(List<Statement> current) {
        var data = new LinkedHashMap<String,Input>();
        int n = current.size();
        double[] income = RankRidge.centered(current,Statement::sector,Statement::income);
        double[] signal = RankRidge.centered(current,Statement::sector,Statement::spread);
        double[] cash = RankRidge.centered(current,Statement::sector,Statement::flow);
        for (int i=0; i<n; i++)
            data.put(current.get(i).code(),new Input(income[i]/n,signal[i]/n,cash[i]/n));
        return data;
    }

    static Map<String,Double> targets(List<Statement> scored, Map<String,Statement> next, Map<String,Object> out) {
        var labels = new LinkedHashMap<String,Double>();
        if (scored.isEmpty()) return labels;
        ToDoubleFunction<Statement> future = s -> next.get(s.code()).income();
        var signals = RankRidge.midranks(scored.stream().mapToDouble(Statement::spread).toArray());
        var outcomes = RankRidge.midranks(scored.stream().mapToDouble(future).toArray());
        out.put("raw",RankAssociation.correlation(signals,outcomes));
        var y = RankRidge.centered(scored,Statement::sector,future);
        var x = RankRidge.centered(scored,Statement::sector,Statement::spread);
        var baseline = RankRidge.centered(scored,Statement::sector,Statement::income);
        out.put("partial",RankAssociation.partial(x,y,baseline));
        for (int i=0;i<scored.size();i++) labels.put(scored.get(i).code(),y[i]/scored.size());
        return labels;
    }

    static void forecast(TreeMap<Integer,List<Example>> batches, int year, boolean delay,
                         Map<String,Input> formed, Map<String,Double> labels, Map<String,String> strata,
                         Map<String,Object> out) {
        var previous = batches.headMap(year-(delay ? 1 : 0));
        if (previous.size()<3 || labels.isEmpty()) return;
        String prefix = delay ? "late_" : "";
        var train = previous.values().stream().flatMap(List::stream).toList();
        out.put(prefix+"years",previous.size());
        out.put(prefix+"last",previous.lastKey());
        out.put(prefix+"train",train.size());
        ToDoubleFunction<Example> profit = r -> r.x().base();
        double a = RankRidge.fit(train,List.of(profit),Example::target)[0];
        double[] b = RankRidge.fit(train,List.of(profit,r -> r.x().spread()),Example::target);
        double[] c = RankRidge.fit(train,List.of(profit,r -> r.x().flow()),Example::target);
        var base = new DoubleSummaryStatistics();
        var extra = new DoubleSummaryStatistics();
        var direct = new DoubleSummaryStatistics();
        var changes = new DoubleSummaryStatistics();
        var bounds = new DoubleSummaryStatistics();
        var flowBounds = new DoubleSummaryStatistics();
        var gapBounds = new DoubleSummaryStatistics();
        var by = new HashMap<String,DoubleSummaryStatistics>();
        for (var entry : formed.entrySet()) {
            String code = entry.getKey();
            Input x = entry.getValue();
            double p = a*x.base(), q = b[0]*x.base()+b[1]*x.spread();
            double r = c[0]*x.base()+c[1]*x.flow();
            if (!labels.containsKey(code)) {
                bounds.accept(Math.abs(p-q));
                flowBounds.accept(Math.abs(p-r));
                gapBounds.accept(Math.abs(q-r));
                continue;
            }
            double y = labels.get(code);
            base.accept(Math.abs(p-y));
            extra.accept(Math.abs(q-y));
            direct.accept(Math.abs(r-y));
            double gain = Math.abs(p-y)-Math.abs(q-y);
            changes.accept(gain);
            by.computeIfAbsent(strata.get(code), key -> new DoubleSummaryStatistics()).accept(gain);
        }
        out.put(prefix+"base",100*base.getAverage());
        out.put(prefix+"extra",100*extra.getAverage());
        out.put(prefix+"direct",100*direct.getAverage());
        out.put(prefix+"gain",100*changes.getAverage());
        if (!delay) {
            out.put("lower",100*(changes.getSum()-bounds.getSum())/formed.size());
            out.put("upper",100*(changes.getSum()+bounds.getSum())/formed.size());
            sensitivity(out,"flow",base,direct,flowBounds);
            sensitivity(out,"versus",extra,direct,gapBounds);
            for (String key : GROUPS)
                out.put(key+"_gain",by.containsKey(key) ? 100*by.get(key).getAverage() : null);
        }
    }

    // Report these retrospective comparisons separately from the primary missing-label test.
    static void sensitivity(Map<String,Object> out, String label, DoubleSummaryStatistics other,
                            DoubleSummaryStatistics flow, DoubleSummaryStatistics widths) {
        double improvement = other.getSum()-flow.getSum();
        long n = flow.getCount()+widths.getCount();
        out.put(label+"_gain",100*improvement/flow.getCount());
        out.put(label+"_lower",100*(improvement-widths.getSum())/n);
        out.put(label+"_upper",100*(improvement+widths.getSum())/n);
    }

    static List<Map<String,Object>> series(Map<Integer,Map<String,Statement>> panel, boolean name) {
        var batches = new TreeMap<Integer,List<Example>>();
        var series = new ArrayList<Map<String,Object>>();
        for (int year=2016;year<2025;year++) {
            var out = new LinkedHashMap<String,Object>();
            out.put("rule",name ? "name" : "code");
            out.put("year",year);
            var current = peers(panel.get(year).values().stream().filter(r -> r.cash()!=null).toList());
            var formed = prepare(current);
            out.put("formed",formed.size());
            out.put("formed_hash",signature(formed.keySet().stream()));
            var next = panel.get(year+1);
            int missing = 0, renamed = 0;
            var matched = new ArrayList<Statement>();
            for (Statement s : current) {
                Statement later = next.get(s.code());
                if (later==null) {
                    missing++;
                    continue;
                }
                if (!later.name().equals(s.name())) {
                    renamed++;
                    if (name) continue;
                }
                matched.add(s);
            }
            var comparable = peers(matched);
            List<Statement> scored = comparable.size()>=30 ? comparable : List.of();
            out.put("missing_outcome",missing);
            out.put("renamed",renamed);
            out.put("available",matched.size());
            out.put("comparable",comparable.size());
            out.put("scored",scored.size());
            var labels = targets(scored,next,out);
            var strata = new TreeMap<String,String>();
            for (Statement r : scored) strata.put(r.code(), r.comparison(next.get(r.code())));
            for (String key : GROUPS) out.put(key,strata.values().stream().filter(key::equals).count());
            out.put("scored_hash",signature(labels.keySet().stream()));
            out.put("strata_hash",signature(strata.entrySet().stream().map(e -> e.getKey()+"="+e.getValue())));
            forecast(batches,year,false,formed,labels,strata,out);
            forecast(batches,year,true,formed,labels,strata,out);
            if (!labels.isEmpty()) {
                batches.put(year, labels.entrySet().stream()
                        .map(e -> new Example(formed.get(e.getKey()),e.getValue())).toList());
            }
            series.add(out);
        }
        return series;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length!=2 || args[1].equals("--help")) {
            (args.length==2 ? out : err).println(HELP);
            return args.length==2 ? 0 : 2;
        }
        try {
            var panel = Statement.read(Path.of(args[1]));
            var rows = series(panel,true);
            rows.addAll(series(panel,false));
            var fields = rows.stream().flatMap(r -> r.keySet().stream()).distinct().toList();
            var csv = new CSVPrinter(out,CSVFormat.RFC4180);
            csv.printRecord(fields);
            for (var row : rows) csv.printRecord(fields.stream().map(row::get).toList());
            csv.flush();
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException e) {
            err.println("Korean cash audit failed. Check the ten-year consolidated panel.");
            return 1;
        }
    }
}
