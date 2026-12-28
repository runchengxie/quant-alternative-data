package filings.rd;

import static filings.rd.Ranks.*;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;

/** Cross-check the sales-only comparison on the same components as rd-window. */
public final class SalesAudit {
    public static final String HELP = "java -jar filing-audit.jar rd-sales COMPONENTS.csv";

    private SalesAudit() {}

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length != 2 || args[1].equals("--help")) {
            (args.length == 2 ? out : err).println(HELP);
            return args.length == 2 ? 0 : 2;
        }
        try {
            var samples = WindowAudit.read(Path.of(args[1]));
            var csv = new CSVPrinter(out, CSVFormat.RFC4180);
            csv.printRecord("market", "year", "formed", "n", "size", "low_overlap", "high_overlap",
                    "train_end", "train_n", "current", "history", "adjusted", "alignment", "controlled",
                    "own", "own_controlled", "ps_current", "ps_history", "ps_controlled",
                    "mae_history", "mae_current", "mae_stock", "mae_own");
            for (String market : List.of("CN", "US")) {
                var archive = new HashMap<Integer, List<LagForecast.Example>>();
                for (int year = 2020; year <= 2024; year++) {
                    var entrants = WindowAudit.eligible(samples.get(market+year));
                    var paired = WindowAudit.eligible(entrants.stream().filter(r -> r.next()!=null).toList());
                    var batch = LagForecast.examples(entrants, paired);
                    var errors = LagForecast.compare(year, archive, batch);
                    write(csv, market, year, entrants, paired, errors);
                    archive.put(year, batch);
                }
            }
            csv.flush();
            if (out.checkError()) throw new IOException();
            return 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException ex) {
            err.println("Cannot verify the sales comparison. Check the ten input cohorts and numeric fields.");
            return 2;
        }
    }

    private record Overlap(Integer size, Integer low, Integer high) {}

    private static Overlap overlap(List<Observation> sample, double[] x, double[] h) {
        var actual = WindowAudit.ordered(sample, x);
        var reference = WindowAudit.ordered(sample, h);
        if (actual.isEmpty() || reference.isEmpty()) return new Overlap(null, null, null);
        int n = sample.size()/5, last = sample.size()-n;
        var low = new HashSet<>(actual.subList(0, n));
        var high = new HashSet<>(actual.subList(last, last+n));
        low.retainAll(reference.subList(0, n));
        high.retainAll(reference.subList(last, last+n));
        return new Overlap(n, low.size(), high.size());
    }

    private static void write(CSVPrinter csv, String market, int year, List<Observation> entrants,
                              List<Observation> paired, LagForecast.Errors errors) throws IOException {
        var initial = new Ranks(entrants);
        double[] intensity = initial.centered(Observation::intensity);
        double[] total = initial.centered(Observation::stock), path = initial.centered(Observation::history);
        var common = overlap(entrants, residual(total, intensity), residual(path, intensity));
        double[] ps = market.equals("CN") ? initial.centered(Observation::priceSales) : null;

        var ranks = new Ranks(paired);
        double[] x = ranks.centered(Observation::stock), y = ranks.centered(Observation::next);
        double[] h = ranks.centered(Observation::history), i = ranks.centered(Observation::intensity);
        double[] own = ranks.centered(Observation::annual), outcome = residual(y, i, h);
        csv.printRecord(market, year, entrants.size(), paired.size(), common.size, common.low, common.high,
                errors.trainEnd(), errors.trainN(),
                partial(x, y, i), correlation(h, y), partial(h, y, i), partial(x, h, i),
                correlation(residual(x, i, h), outcome), partial(own, y, i),
                correlation(residual(own, i, h), outcome),
                ps == null ? null : partial(total, ps, intensity),
                ps == null ? null : partial(path, ps, intensity),
                ps == null ? null : correlation(residual(total, intensity, path), residual(ps, intensity, path)),
                errors.sales(), errors.current(), errors.stock(), errors.own());
    }
}
