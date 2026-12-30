package filings.cash;

import filings.model.RankRidge;
import java.io.IOException;
import java.io.PrintStream;
import java.io.Reader;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.TreeMap;
import java.util.function.Predicate;
import java.util.function.ToDoubleFunction;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.apache.commons.csv.DuplicateHeaderMode;

/** Compare three fixed forecasts of the next operating-cash-to-assets rank, one market at a time. */
public final class CashForecast {
    private CashForecast() {}
    public static final String HELP = "java -jar filing-audit.jar cash-forecast ACCOUNTS.csv [--us-only]";
    private static final String HEADER = "market,year,universe,dated,reported,inventory,receivables,payables,"
            + "all_three,complete,formed,observed,paired,train_end,train_years,train_n,base,total,split";

    record Example(CashEntry entry, double cash, double profit, double sum, double stock, double due,
                   double owed, Double outcome) {}

    enum Model {
        BASE(List.of(Example::cash, Example::profit)),
        SUM(List.of(Example::cash, Example::profit, Example::sum)),
        SEPARATE(List.of(Example::cash, Example::profit, Example::stock, Example::due, Example::owed));

        final List<ToDoubleFunction<Example>> fields;
        Model(List<ToDoubleFunction<Example>> fields) { this.fields = fields; }

        double[] coefficients(List<Example> history) {
            return RankRidge.fit(history, fields, Example::outcome);
        }

        double predict(double[] beta, Example row) {
            double y = 0;
            for (int i=0; i<beta.length; i++) y += beta[i]*fields.get(i).applyAsDouble(row);
            return y;
        }

        double error(List<Example> history, List<Example> test) {
            var beta = coefficients(history);
            return test.stream().mapToDouble(row -> Math.abs(predict(beta,row)-row.outcome()))
                    .average().orElseThrow();
        }
    }

    record Window(int year, List<CashEntry> entrants, List<Example> formed, List<Example> paired,
                  Integer last, int years, List<Example> history) {}

    private static List<CashEntry> screened(List<CashEntry> rows, Predicate<CashEntry> screen) {
        var candidates = rows.stream().filter(screen).toList();
        var sizes = new HashMap<String,Integer>();
        candidates.forEach(r -> sizes.merge(r.industry(),1,Integer::sum));
        return candidates.stream().filter(r -> sizes.get(r.industry())>=5).toList();
    }

    private static double[] ranks(List<CashEntry> rows, ToDoubleFunction<CashEntry> field) {
        double[] r = RankRidge.centered(rows, CashEntry::industry, field);
        Arrays.setAll(r, i -> r[i]/rows.size());
        return r;
    }

    private static List<Example> examples(List<CashEntry> formed, List<CashEntry> paired) {
        // Do not let an unobserved next year change how this year's statements are ranked.
        double[] cash = ranks(formed,CashEntry::cashRankInput);
        double[] profit = ranks(formed,CashEntry::profitRankInput);
        double[] sum = ranks(formed,CashEntry::totalRankInput);
        double[] stock = ranks(formed,CashEntry::inventoryRankInput);
        double[] due = ranks(formed,CashEntry::receivablesRankInput);
        double[] owed = ranks(formed,CashEntry::payablesRankInput);
        double[] target = ranks(paired,CashEntry::outcome);
        var outcomes = new HashMap<String,Double>();
        for (int j=0; j<paired.size(); j++) outcomes.put(paired.get(j).symbol(),target[j]);
        var result = new ArrayList<Example>();
        for (int i=0; i<formed.size(); i++) {
            CashEntry entry = formed.get(i);
            result.add(new Example(entry,cash[i],profit[i],sum[i],stock[i],due[i],owed[i],outcomes.get(entry.symbol())));
        }
        return result;
    }

    static List<Window> windows(List<CashEntry> rows) {
        var result = new ArrayList<Window>();
        var cohorts = new TreeMap<Integer,List<Example>>();
        for (int year = 2016; year<=2024; year++) {
            int y = year;
            var entrants = rows.stream().filter(r -> r.year()==y).toList();
            if (entrants.isEmpty()) throw new IllegalArgumentException("Missing annual input");
            var complete = screened(entrants,CashEntry::complete);
            var formed = examples(complete,screened(complete,CashEntry::hasNext));
            var paired = formed.stream().filter(r -> r.outcome()!=null).toList();
            var eligible = cohorts.headMap(year-2,true);
            var history = eligible.values().stream().flatMap(List::stream).toList();
            result.add(new Window(year,entrants,formed,paired,eligible.isEmpty() ? null : eligible.lastKey(),
                    eligible.size(),history));
            if (paired.size()>=30) cohorts.put(year,paired);
        }
        return result;
    }

    private static List<List<Object>> series(String market, List<CashEntry> rows) {
        var result = new ArrayList<List<Object>>();
        for (var window : windows(rows)) {
            var entrants = window.entrants();
            var out = new ArrayList<Object>(List.of(market,window.year(),entrants.size()));
            List<Predicate<CashEntry>> checks = List.of(CashEntry::dated, CashEntry::reported,
                    r -> r.inventory()!=null, r -> r.receivables()!=null, r -> r.payables()!=null,
                    CashEntry::allThree, CashEntry::complete);
            for (var filter : checks) out.add(entrants.stream().filter(filter).count());
            out.add(window.formed().size());
            out.add(window.formed().stream().filter(r -> r.entry().hasNext()).count());
            out.add(window.paired().size());
            out.add(window.last());
            out.add(window.years());
            out.add(window.history().size());
            for (var model : Model.values())
                out.add(window.years()>=2 && window.paired().size()>=30
                        ? model.error(window.history(),window.paired()) : null);
            result.add(out);
        }
        return result;
    }

    record Samples(List<CashEntry> cn, List<CashEntry> us) {}

    static Samples read(Path path) throws IOException {
        try (var reader = Files.newBufferedReader(path)) {
            return read(reader);
        }
    }

    static Samples read(Reader reader) throws IOException {
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        var keys = new HashSet<String>();
        var joint = new HashMap<String,Boolean>();
        var cn = new ArrayList<CashEntry>();
        var us = new ArrayList<CashEntry>();
        try (var parsed = format.parse(reader)) {
            if (!parsed.getHeaderNames().equals(CashEntry.HEADER)) throw new IllegalArgumentException("Bad columns");
            for (var record : parsed) {
                var row = CashEntry.read(record);
                if (!keys.add(row.symbol()+"/"+row.year())) throw new IllegalArgumentException("Duplicate statement");
                if (joint.computeIfAbsent(row.symbol(),k -> row.shared()) != row.shared())
                    throw new IllegalArgumentException("Inconsistent joint issuer");
                (row.market().equals("CN") ? cn : us).add(row);
            }
        }
        return new Samples(cn,us);
    }

    private static List<List<Object>> evaluate(Path path, boolean usOnly) throws IOException {
        var samples = read(path);
        if (usOnly && !samples.cn().isEmpty())
            throw new IllegalArgumentException("Expected US inputs only");
        var all = usOnly ? new ArrayList<List<Object>>() : series("CN",samples.cn());
        all.addAll(series("US",samples.us()));
        all.addAll(series("US_distinct",samples.us().stream().filter(r -> !r.shared()).toList()));
        return all;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        boolean usOnly = args.length == 3 && args[2].equals("--us-only");
        if ((!usOnly && args.length != 2) || args[1].equals("--help")) {
            (args.length == 2 ? out : err).println(HELP);
            return args.length == 2 ? 0 : 2;
        }
        try {
            var results = evaluate(Path.of(args[1]),usOnly);
            var csv = new CSVPrinter(out,CSVFormat.RFC4180);
            csv.printRecord((Object[])HEADER.split(","));
            for (var record : results) csv.printRecord(record);
            csv.flush();
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | ArithmeticException
                 | DateTimeException e) {
            err.println("Invalid cash forecast input: "+e.getMessage());
            return 1;
        }
    }
}
