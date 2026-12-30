package filings.rd;

import java.io.IOException;
import java.io.PrintStream;
import java.io.Reader;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.TreeMap;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.DuplicateHeaderMode;
import static filings.rd.Ranks.*;

/** Recompute formation, group medians and correlations. Only aggregate values leave this process. */
public final class WindowAudit {
    public static final String HELP = "java -jar filing-audit.jar rd-window COMPONENTS.csv";
    private static final List<String> INPUT = List.of("market", "year", "symbol", "industry", "rd", "rd1",
            "rd2", "sales", "sales1", "sales2", "next_sales", "ps");

    private WindowAudit() {}

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length != 2 || args[1].equals("--help")) {
            (args.length == 2 ? out : err).println(HELP);
            return args.length == 2 ? 0 : 2;
        }
        try {
            var samples = read(Path.of(args[1]));
            var csv = new CSVPrinter(out, CSVFormat.RFC4180);
            csv.printRecord("market", "year", "formed", "n", "single", "raw", "industry", "current",
                    "own", "trend", "ps_single", "ps_industry", "ps_current",
                    "size", "low", "high", "low_missing", "high_missing");
            for (var entry : samples.entrySet()) {
                String key = entry.getKey();
                write(csv, key.substring(0, 2), key.substring(2), entry.getValue());
            }
            csv.flush();
            if (out.checkError()) throw new IOException("Cannot write independent audit");
            return 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException ex) {
            err.println("R&D audit failed: " + ex.getMessage());
            return 2;
        }
    }

    static TreeMap<String, List<Observation>> read(Path path) throws IOException {
        try (var reader = Files.newBufferedReader(path)) {
            return readComponents(reader);
        }
    }

    static TreeMap<String, List<Observation>> readComponents(Reader reader) throws IOException {
        var samples = new TreeMap<String, List<Observation>>();
        var seen = new HashSet<List<String>>();
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        try (var csv = format.parse(reader)) {
            if (!INPUT.equals(csv.getHeaderNames())) throw new IllegalArgumentException("Bad header");
            for (var row : csv) {
                if (!row.isConsistent()) throw new IllegalArgumentException("Missing or extra column");
                String market = row.get("market"), year = row.get("year");
                if (!market.matches("CN|US") || !year.matches("202[0-4]") ||
                        !seen.add(List.of(market, year, row.get("symbol")))) {
                    throw new IllegalArgumentException("Out of scope or duplicate row");
                }
                samples.computeIfAbsent(market+year, k -> new ArrayList<>()).add(Observation.from(row));
            }
        }
        if (samples.size() != 10) throw new IllegalArgumentException("Expected both markets and five years");
        return samples;
    }

    static List<Observation> eligible(List<Observation> sample) {
        var counts = sample.stream().collect(Collectors.groupingBy(Observation::sector, Collectors.counting()));
        return sample.stream().filter(r -> counts.get(r.sector()) >= 5).toList();
    }

    private static void write(CSVPrinter csv, String market, String year, List<Observation> rows)
            throws IOException {
        var entrants = eligible(rows);
        var formation = new Ranks(entrants);
        double[] base = formation.centered(Observation::intensity);
        double[] score = formation.centered(Observation::stock);
        var split = split(entrants, residual(score, base));

        var paired = eligible(entrants.stream().filter(r -> r.next() != null).toList());
        var study = new Ranks(paired);
        double[] sales = study.rank(Observation::next);
        double[] y = study.centered(Observation::next), x = study.centered(Observation::stock);
        double[] own = study.centered(Observation::annual), growth = study.centered(Observation::growth);
        double[] current = study.centered(Observation::intensity);
        double[] ps = market.equals("CN") ? formation.centered(Observation::priceSales) : null;
        csv.printRecord(market, year, entrants.size(), paired.size(),
                correlation(study.rank(Observation::intensity), sales),
                correlation(study.rank(Observation::stock), sales), correlation(x, y),
                partial(x, y, current), partial(own, y, current),
                correlation(residual(own, current, growth), residual(y, current, growth)),
                ps == null ? null : correlation(base, ps), ps == null ? null : correlation(score, ps),
                ps == null ? null : partial(score, ps, base),
                split.size(), split.low(), split.high(), split.lostLow(), split.lostHigh());
    }

    record Split(Integer size, Double low, Double high, Integer lostLow, Integer lostHigh) {}

    static List<Integer> ordered(List<Observation> sample, double[] score) {
        int n = sample.size()/5;
        var order = IntStream.range(0, sample.size()).boxed()
                .sorted(Comparator.<Integer>comparingDouble(i -> score[i]).thenComparing(i -> sample.get(i).id()))
                .toList();
        if (n < 6 || score[order.get(order.size()-n)]-score[order.get(n-1)] <= 1e-8) {
            return List.of();
        }
        return order;
    }

    static Split split(List<Observation> sample, double[] score) {
        int n = sample.size()/5;
        var order = ordered(sample, score);
        if (order.isEmpty()) {
            return new Split(null, null, null, null, null);
        }
        // No looking ahead when selecting extremes. Do not fill missing outcomes with the next issuer.
        List<Double> low = outcomes(sample, order.subList(0, n));
        List<Double> high = outcomes(sample, order.subList(order.size()-n, order.size()));
        return new Split(n, median(low), median(high), n-low.size(), n-high.size());
    }

    private static List<Double> outcomes(List<Observation> sample, List<Integer> selected) {
        return selected.stream().map(i -> sample.get(i).next()).filter(Objects::nonNull).sorted().toList();
    }

    private static Double median(List<Double> x) {
        if (x.isEmpty()) return null;
        return (x.get((x.size()-1)/2) + x.get(x.size()/2))/2;
    }
}
