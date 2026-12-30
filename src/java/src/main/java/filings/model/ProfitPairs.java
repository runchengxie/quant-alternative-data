package filings.model;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonGenerator;
import filings.AuditValues;
import filings.model.ProfitRanks.Firm;
import java.io.IOException;
import java.io.PrintStream;
import java.io.StringReader;
import java.io.UncheckedIOException;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Collectors;

/** Independent, offline pairing and outcome ledger. The audit contains private group counts. */
public final class ProfitPairs {
    private ProfitPairs() {}
    public static final String HELP = "java -jar filing-audit.jar profit-pairs PRIVATE.csv";
    static final String INPUT = "72d5c4890d93e8f8da546cc92a1ca381d8c3d5bacc217cd1264c380627a5c641";
    static final int PP = 10_000;
    static final List<Integer> CAPS = List.of(PP/2, PP, PP*2);
    static final List<String> RULES = List.of("main","narrow","wide","any","large","agree","positive","other");

    record Point(String code, long profit) {}
    record Edge(Point lower, Point higher) {}
    record PathNode(Edge edge, PathNode next) {}
    record Solution(int count, long cost, PathNode first) {}

    public static long units(double value) {
        // Deliberately use the exact binary input, not a decimal round trip.
        long x = new BigDecimal(value).movePointRight(6).setScale(0, RoundingMode.HALF_EVEN).longValueExact();
        if (x < -1_000_000_000_000_000L || x > 1_000_000_000_000_000L)
            throw new IllegalArgumentException("Invalid ratio");
        return x;
    }

    /** Keep the last two optimal suffixes. Equal objectives favor the earliest link. */
    static List<Edge> select(List<Point> points, int cap) {
        var order = points.stream().sorted(Comparator.comparingLong(Point::profit)
                .thenComparing(Point::code).reversed()).toList();
        Solution previous = new Solution(0,0,null);
        Solution current = previous;
        for (int i=1; i<order.size(); i++) {
            var edge = new Edge(order.get(i), order.get(i-1));
            long distance = edge.higher().profit()-edge.lower().profit();
            Solution skip = current;
            if (distance<=cap && (1+previous.count()>skip.count() ||
                    (1+previous.count()==skip.count() && previous.cost()+distance<=skip.cost()))) {
                current = new Solution(1+previous.count(), previous.cost()+distance,
                        new PathNode(edge,previous.first()));
            }
            previous = skip;
        }
        var edges = new ArrayList<Edge>();
        for (var node=current.first(); node!=null; node=node.next()) edges.add(node.edge());
        return edges;
    }

    static int outcome(Double highCash, Double other) {
        if (other==null) return highCash==null ? 5 : 4;
        if (highCash==null) return 3;
        return switch (Long.compare(units(highCash),units(other))) {
            case 1 -> 0;
            case -1 -> 1;
            default -> 2;
        };
    }

    static List<Integer> empty() {
        return new ArrayList<>(Collections.nCopies(6, 0));
    }

    static void bump(List<Integer> vector, int index) {
        vector.set(index, vector.get(index)+1);
    }

    static Map<String,List<Point>> groups(List<Firm> eligible) {
        return eligible.stream().collect(Collectors.groupingBy(Firm::industry,
                Collectors.mapping(f -> new Point(f.code(),units(f.profit())),Collectors.toList())));
    }

    /** Primary comparison only. Current inputs determine both members and their order. */
    public record Side(String cik, Long expected) {}
    public record Pair(int year, Side cash, Side peer) {}

    private static Side side(Firm f) {
        return new Side(f.code(),f.future()==null ? null : units(f.future()));
    }

    /** The floor only filters existing matches. It never enters the optimization. */
    static List<Edge> contests(Map<String,Firm> firms, int floor) {
        var result = new ArrayList<Edge>();
        var eligible = ProfitRanks.peers(List.copyOf(firms.values()));
        for (var group:groups(eligible).values()) {
            for (var edge:select(group,PP)) {
                if (edge.lower().profit()==edge.higher().profit()) continue;
                var a=firms.get(edge.lower().code());
                var b=firms.get(edge.higher().code());
                if (units(a.cash())-units(b.cash())>=floor) result.add(edge);
            }
        }
        return List.copyOf(result);
    }

    public static List<Pair> usPairs(Path input) throws IOException {
        var data = AuditValues.sealed(input,INPUT,20_000_000);
        var book = ProfitRanks.read(new StringReader(new String(data,StandardCharsets.UTF_8))).get("US");
        var result = new ArrayList<Pair>();
        for (int year=2019; year<=2024; year++) {
            var firms = book.get(year);
            for (var edge:contests(firms,5*PP)) {
                result.add(new Pair(year,side(firms.get(edge.lower().code())),side(firms.get(edge.higher().code()))));
            }
        }
        return List.copyOf(result);
    }

    static Map<String,Object> annual(int year, Map<String,Firm> firms) {
        var eligible = ProfitRanks.peers(List.copyOf(firms.values()));
        var groups = groups(eligible);
        var fixed = new LinkedHashMap<Integer,List<Edge>>();
        for (int cap:CAPS) {
            var matches = new ArrayList<Edge>();
            for (var points:groups.values()) matches.addAll(select(points,cap));
            fixed.put(cap,matches);
        }

        var counts = new LinkedHashMap<String,List<Integer>>();
        RULES.forEach(k -> counts.put(k,empty()));
        var sectors = new TreeMap<String,List<Integer>>();
        var keys = new ArrayList<String>();
        var labels = new ArrayList<String>();
        int equal = 0;
        for (int cap:CAPS) {
            for (var edge:fixed.get(cap)) {
                var a = firms.get(edge.lower().code());
                var b = firms.get(edge.higher().code());
                String key = cap+"|"+a.industry()+"|"+a.code()+"|"+b.code();
                keys.add(key);
                if (edge.lower().profit()==edge.higher().profit()) {
                    if (cap==PP) equal++;
                    continue;
                }
                long advantage = units(a.cash())-units(b.cash());
                if (advantage==0) continue;
                int result = advantage>0 ? outcome(a.future(),b.future()) : outcome(b.future(),a.future());
                for (String rule:RULES) {
                    boolean include = switch (rule) {
                        case "main" -> cap==PP && advantage>=5*PP;
                        case "agree" -> cap==PP && advantage<=-5*PP;
                        case "any" -> cap==PP && advantage>0;
                        case "large" -> cap==PP && advantage>=10*PP;
                        case "narrow" -> cap==PP/2 && advantage>=5*PP;
                        case "wide" -> cap==2*PP && advantage>=5*PP;
                        case "positive" -> cap==PP && advantage>=5*PP && edge.lower().profit()>0;
                        case "other" -> cap==PP && advantage>=5*PP && edge.lower().profit()<=0;
                        default -> throw new IllegalStateException();
                    };
                    if (include) {
                        bump(counts.get(rule),result);
                        labels.add(key+"|"+rule+"|"+result);
                        if ("main".equals(rule)) bump(sectors.computeIfAbsent(a.industry(),k -> empty()),result);
                    }
                }
            }
        }
        var row = new LinkedHashMap<String,Object>();
        row.put("year", year);
        row.put("eligible",eligible.size());
        row.put("paired",CAPS.stream().map(k -> fixed.get(k).size()).toList());
        row.put("equal",equal);
        row.putAll(counts);
        var audit = new LinkedHashMap<String,Object>();
        audit.put("pairs",AuditValues.signature(keys.stream()));
        audit.put("states",AuditValues.signature(labels.stream()));
        audit.put("sectors",sectors);
        var entry = new LinkedHashMap<String,Object>();
        entry.put("row",row);
        entry.put("audit",audit);
        return entry;
    }

    static Map<String,Object> audit(byte[] data) throws IOException {
        var panels = ProfitRanks.read(new StringReader(new String(data,StandardCharsets.UTF_8)));
        var results = new LinkedHashMap<String,Object>();
        for (String market:ProfitRanks.MARKETS) {
            var series = new ArrayList<Map<String,Object>>();
            var book = panels.get(market);
            for (int year=2019; year<=2024; year++) series.add(annual(year,book.get(year)));
            results.put(market,series);
        }
        return results;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && "--help".equals(args[1])) { out.println(HELP); return 0; }
        if (args.length!=2) { err.println(HELP); return 2; }
        try {
            var data = AuditValues.sealed(Path.of(args[1]), INPUT, 20_000_000);
            var result = audit(data);
            try (var json = new JsonFactory().createGenerator(out)) {
                json.disable(JsonGenerator.Feature.AUTO_CLOSE_TARGET);
                AuditValues.write(json,result);
            }
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | ArithmeticException e) {
            err.println("Check the frozen comparison file and private audit output.");
            return 2;
        }
    }
}
