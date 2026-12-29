package filings.model;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Comparator;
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
import org.apache.commons.csv.DuplicateHeaderMode;

/** Reconstruct current industry quotas and future rank errors from the private ratio panel. */
public final class ProfitRanks {
    private ProfitRanks() {}
    public static final String HELP = "java -jar filing-audit.jar profit-ranks PRIVATE.csv";
    static final List<String> MARKETS = List.of("CN","US","KR");
    static final List<String> HEADER = List.of("market","year","code","industry","profit","cash","gap","future");

    record Firm(String code, String industry, double profit, double cash, double gap, Double future) {
        Firm {
            if (!code.matches("[A-Z0-9.]{1,18}") || !industry.matches("[A-Za-z0-9_.-]{1,32}")
                    || !Double.isFinite(profit) || !Double.isFinite(cash) || !Double.isFinite(gap)
                    || future!=null && !Double.isFinite(future))
                throw new IllegalArgumentException("Malformed rank input");
        }
    }
    record Features(double profit, double cash, double gap) {}
    record Example(Features x, double label) {}
    record Outcome(double adjusted, double percentile) {}
    record Estimate(double prediction, Share weight) {}
    record Share(int num, int den) {
        Share {
            if (den<=0 || num<0 || num>den) throw new IllegalArgumentException();
        }
        double value() { return num/(double)den; }
        String text() {
            int x = num, y = den;
            while (y!=0) {
                int next=x%y;
                x=y;
                y=next;
            }
            return num/x+"/"+den/x;
        }
    }

    static String signature(Stream<String> rows) {
        try {
            MessageDigest sha = MessageDigest.getInstance("SHA-256");
            rows.sorted().forEach(r -> sha.update((r+"\n").getBytes(StandardCharsets.UTF_8)));
            return HexFormat.of().formatHex(sha.digest());
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    static Map<String,TreeMap<Integer,TreeMap<String,Firm>>> read(Path input) throws IOException {
        var panels = new HashMap<String,TreeMap<Integer,TreeMap<String,Firm>>>();
        var format = CSVFormat.DEFAULT.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        try (var reader = Files.newBufferedReader(input); var rows = format.parse(reader)) {
            if (!rows.getHeaderNames().equals(HEADER)) throw new IllegalArgumentException();
            for (var r : rows) {
                if (!r.isConsistent() || !MARKETS.contains(r.get("market"))) throw new IllegalArgumentException();
                int year = Integer.parseInt(r.get("year"));
                if (year<2016 || year>2024) throw new IllegalArgumentException();
                String target = r.get("future");
                var f = new Firm(r.get("code"),r.get("industry"),Double.parseDouble(r.get("profit")),
                        Double.parseDouble(r.get("cash")),Double.parseDouble(r.get("gap")),
                        target.isEmpty()?null:Double.valueOf(target));
                var firms = panels.computeIfAbsent(r.get("market"),k -> new TreeMap<>())
                        .computeIfAbsent(year,k -> new TreeMap<>());
                if (firms.putIfAbsent(f.code(),f)!=null) throw new IllegalArgumentException();
            }
        }
        if (panels.size()!=MARKETS.size() || panels.values().stream().anyMatch(m -> m.size()!=9))
            throw new IllegalArgumentException("Expected nine years per market");
        return panels;
    }

    static List<Firm> peers(List<Firm> firms) {
        var counts = firms.stream().collect(Collectors.groupingBy(Firm::industry,Collectors.counting()));
        return firms.stream().filter(f -> counts.get(f.industry())>=5).toList();
    }

    static Map<String,Features> form(List<Firm> firms) {
        double[] profit = RankRidge.centered(firms,Firm::industry,Firm::profit);
        double[] cash = RankRidge.centered(firms,Firm::industry,Firm::cash);
        double[] gap = RankRidge.centered(firms,Firm::industry,Firm::gap);
        var result = new LinkedHashMap<String,Features>();
        int n = firms.size();
        for (int i=0;i<n;i++)
            result.put(firms.get(i).code(), new Features(profit[i]/n,cash[i]/n,gap[i]/n));
        return result;
    }

    static Map<String,Outcome> outcomes(List<Firm> firms) {
        var scored = peers(firms.stream().filter(f -> f.future()!=null).toList());
        int n = scored.size();
        if (n<30) throw new IllegalArgumentException("Too few observations");
        double[] ranks = RankRidge.midranks(scored.stream().mapToDouble(Firm::future).toArray());
        double[] centered = RankRidge.centered(scored,Firm::industry,Firm::future);
        var targets = new LinkedHashMap<String,Outcome>();
        for (int i=0;i<n;i++)
            targets.put(scored.get(i).code(),new Outcome(centered[i]/n,ranks[i]/n));
        return targets;
    }

    // Sort entire tied blocks, assigning each its fractional share of any remaining slots.
    static Map<String,Estimate> choose(List<Firm> firms, Map<String,Double> scores) {
        var result = new HashMap<String,Estimate>();
        var sectors = firms.stream().collect(Collectors.groupingBy(Firm::industry));
        var grades = new HashMap<String,Long>();
        scores.forEach((k,v) -> grades.put(k,(long)Math.floor(v*1e9+0.5)));
        for (var sector : sectors.values()) {
            int seats = sector.size()/5;
            if (seats==0) throw new IllegalArgumentException();
            sector.sort(Comparator.comparingLong((Firm r) -> grades.get(r.code())).reversed());
            for (int begin=0;begin<sector.size();) {
                int end=begin+1;
                long grade = grades.get(sector.get(begin).code());
                while (end<sector.size() && grades.get(sector.get(end).code())==grade) end++;
                var weight = new Share(Math.max(0,Math.min(end,seats)-begin),end-begin);
                for (int j=begin;j<end;j++) {
                    String k = sector.get(j).code();
                    result.put(k,new Estimate(scores.get(k),weight));
                }
                begin=end;
            }
        }
        return result;
    }

    static Map<String,Estimate> fit(String model, List<Firm> firms, Map<String,Features> features, List<Example> train) {
        var columns = new ArrayList<ToDoubleFunction<Example>>();
        columns.add(s -> s.x().profit());
        if (model.equals("cash")) columns.add(s -> s.x().cash());
        if (model.equals("gap")) columns.add(s -> s.x().gap());
        var beta = RankRidge.fit(train,columns,Example::label);
        var predictions = new HashMap<String,Double>();
        features.forEach((id,x) -> predictions.put(id,beta[0]*x.profit()
                + (beta.length==1 ? 0 : beta[1]*(model.equals("cash")? x.cash():x.gap()))));
        return choose(firms,predictions);
    }

    record Block(int size,double weight) {}

    // Merge the observed order with a sorted list of unknowns. Swapping any two
    // unknowns into increasing weight order cannot reduce the maximum, regardless
    // of the observed firms between them. A known midrank block stays together.
    static double extreme(List<Block> fixed, List<Double> missing, boolean maximum) {
        var sorted = new ArrayList<>(missing);
        sorted.sort(maximum ? Comparator.naturalOrder() : Comparator.reverseOrder());
        double[] best = new double[sorted.size()+1];
        for (int j=1;j<best.length;j++) best[j] = best[j-1]+sorted.get(j-1)*j;
        int done = 0;
        for (Block block : fixed) {
            double rank = done+(block.size()+1)/2.0;
            best[0] += block.weight()*rank;
            for (int j=1;j<best.length;j++) {
                // Either finish this prefix with a known block or an unobserved firm.
                double known = best[j]+block.weight()*(rank+j);
                double unknown = best[j-1]+sorted.get(j-1)*(done+block.size()+j);
                best[j] = maximum ? Math.max(known,unknown):Math.min(known,unknown);
            }
            done += block.size();
        }
        return best[sorted.size()];
    }

    static void rerank(Map<String,Estimate> base, Map<String,Estimate> test,
                       Map<String,Outcome> labels, long count, Map<String,Object> out) {
        var groups = new TreeMap<Double,DoubleSummaryStatistics>();
        var missing = new ArrayList<Double>();
        for (var row : base.entrySet()) {
            String k = row.getKey();
            double change = test.get(k).weight().value()-row.getValue().weight().value();
            var y = labels.get(k);
            if (y==null) missing.add(change);
            else groups.computeIfAbsent(y.percentile(),p -> new DoubleSummaryStatistics()).accept(change);
        }
        var fixed = groups.values().stream().map(s -> new Block((int)s.getCount(),s.getSum())).toList();
        double scale = 100.0/count/base.size();
        out.put("rerank_low",scale*extreme(fixed,missing,false));
        out.put("rerank_high",scale*extreme(fixed,missing,true));
    }

    static void compare(Map<String,Estimate> base, Map<String,Estimate> other,
                        Map<String,Outcome> observed, Map<String,Object> out) {
        var original = new DoubleSummaryStatistics();
        var test = new DoubleSummaryStatistics();
        var uncertainty = new DoubleSummaryStatistics();
        double seats=0, changed=0, added=0, dropped=0, known=0;
        for (String code : base.keySet()) {
            var first = base.get(code);
            var second = other.get(code);
            double delta = second.weight().value()-first.weight().value();
            seats += first.weight().value();
            changed += Math.max(0,delta);
            var label = observed.get(code);
            if (label==null) {
                uncertainty.accept(Math.abs(first.prediction()-second.prediction()));
                added += Math.max(0,delta);
                dropped += Math.max(0,-delta);
            } else {
                original.accept(Math.abs(first.prediction()-label.adjusted()));
                test.accept(Math.abs(second.prediction()-label.adjusted()));
                known += label.percentile()*delta;
            }
        }
        long count = Math.round(seats);
        if (count==0 || Math.abs(count-seats)>1e-8) throw new IllegalArgumentException();
        double gain = original.getSum()-test.getSum();
        out.put("base",100*original.getAverage());
        out.put("error",100*test.getAverage());
        out.put("gain",100*gain/observed.size());
        out.put("error_low",100*(gain-uncertainty.getSum())/base.size());
        out.put("error_high",100*(gain+uncertainty.getSum())/base.size());
        out.put("slots",count);
        out.put("changed",100*changed/count);
        out.put("missing_in",100*added/count);
        out.put("missing_out",100*dropped/count);
        out.put("pick_low",100*(known-dropped)/count);
        out.put("pick_high",100*(known+added)/count);
        out.put("middle",100*(known+0.5*(added-dropped))/count);
        rerank(base,other,observed,count,out);
    }

    static List<Map<String,Object>> series(String market, TreeMap<Integer,TreeMap<String,Firm>> panel) {
        var batches = new TreeMap<Integer,List<Example>>();
        var result = new ArrayList<Map<String,Object>>();
        for (var period : panel.entrySet()) {
            int year = period.getKey();
            var current = peers(List.copyOf(period.getValue().values()));
            var features = form(current);
            var labels = outcomes(current);
            for (int lag=0;lag<=1;lag++) {
                var previous = batches.headMap(year-lag);
                if (previous.size()<3) continue;
                var train = previous.values().stream().flatMap(List::stream).toList();
                var base = fit("profit",current,features,train);
                for (String model : List.of("cash","gap")) {
                    var test = fit(model,current,features,train);
                    var out = new LinkedHashMap<String,Object>();
                    out.put("market",market);
                    out.put("year",year);
                    out.put("lag",lag);
                    out.put("model",model);
                    out.put("train",train.size());
                    out.put("last",previous.lastKey());
                    out.put("formed",current.size());
                    out.put("scored",labels.size());
                    out.put("groups",current.stream().map(Firm::industry).distinct().count());
                    out.put("members",signature(current.stream().map(f -> f.code()+"="+f.industry())));
                    out.put("observations",signature(labels.keySet().stream()));
                    out.put("picks",signature(base.keySet().stream().map(k -> k+"="+base.get(k).weight().text()
                            +","+test.get(k).weight().text())));
                    compare(base,test,labels,out);
                    result.add(out);
                }
            }
            batches.put(year,labels.entrySet().stream().map(e -> new Example(
                    features.get(e.getKey()),e.getValue().adjusted())).toList());
        }
        return result;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length!=2 || args[1].equals("--help")) {
            (args.length==2 ? out:err).println(HELP);
            return args.length==2 ? 0:2;
        }
        try {
            var panels = read(Path.of(args[1]));
            var csv = new CSVPrinter(out,CSVFormat.RFC4180);
            boolean header = false;
            for (String market : MARKETS) {
                for (var row : series(market,panels.get(market))) {
                    if (!header) {
                        csv.printRecord(row.keySet());
                        header=true;
                    }
                    csv.printRecord(row.values());
                }
            }
            csv.flush();
            return out.checkError()?1:0;
        } catch (IllegalArgumentException | IOException | UncheckedIOException e) {
            err.println("Invalid annual profit comparison panel");
            return 1;
        }
    }
}
