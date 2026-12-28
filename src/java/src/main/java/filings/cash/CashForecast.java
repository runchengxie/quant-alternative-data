package filings.cash;

import filings.model.RankRidge;
import java.io.IOException;
import java.io.PrintStream;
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
    public static final String HELP = "java -jar filing-audit.jar cash-forecast ACCOUNTS.csv";
    private static final String HEADER = "market,year,universe,dated,reported,inventory,receivables,payables,"
            + "all_three,complete,formed,observed,paired,train_end,train_years,train_n,base,total,split";

    private record Example(double cash, double profit, double sum, double stock, double due, double owed,
                           double outcome) {}

    private enum Model {
        BASE(List.of(Example::cash, Example::profit)),
        SUM(List.of(Example::cash, Example::profit, Example::sum)),
        SEPARATE(List.of(Example::cash, Example::profit, Example::stock, Example::due, Example::owed));

        final List<ToDoubleFunction<Example>> fields;
        Model(List<ToDoubleFunction<Example>> fields) { this.fields = fields; }

        double error(List<Example> history, List<Example> test) {
            var beta = RankRidge.fit(history, fields, Example::outcome);
            return test.stream().mapToDouble(row -> {
                double y = 0;
                for (int i=0; i<beta.length; i++) y += beta[i]*fields.get(i).applyAsDouble(row);
                return Math.abs(y-row.outcome());
            }).average().orElseThrow();
        }
    }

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
        if (paired.size()<30) return List.of();
        // Do not let an unobserved next year change how this year's statements are ranked.
        double[] cash = ranks(formed,CashEntry::cashRankInput);
        double[] profit = ranks(formed,CashEntry::profitRankInput);
        double[] sum = ranks(formed,CashEntry::totalRankInput);
        double[] stock = ranks(formed,CashEntry::inventoryRankInput);
        double[] due = ranks(formed,CashEntry::receivablesRankInput);
        double[] owed = ranks(formed,CashEntry::payablesRankInput);
        double[] target = ranks(paired,CashEntry::outcome);
        var index = new HashMap<String,Integer>();
        for (int i=0; i<formed.size(); i++) index.put(formed.get(i).symbol(),i);
        var result = new ArrayList<Example>();
        for (int j=0; j<paired.size(); j++) {
            int i = index.get(paired.get(j).symbol());
            result.add(new Example(cash[i],profit[i],sum[i],stock[i],due[i],owed[i],target[j]));
        }
        return result;
    }

    private static List<List<Object>> series(String market, List<CashEntry> rows) {
        var result = new ArrayList<List<Object>>();
        var cohorts = new TreeMap<Integer,List<Example>>();
        for (int year = 2016; year<=2024; year++) {
            int y = year;
            var entrants = rows.stream().filter(r -> r.year()==y).toList();
            if (entrants.isEmpty()) throw new IllegalArgumentException("Missing annual input");
            var formed = screened(entrants,CashEntry::complete);
            var paired = screened(formed,CashEntry::hasNext);
            var test = examples(formed,paired);
            var eligible = cohorts.headMap(year-2,true);
            var history = eligible.values().stream().flatMap(List::stream).toList();
            var out = new ArrayList<Object>(List.of(market,year,entrants.size()));
            List<Predicate<CashEntry>> checks = List.of(CashEntry::dated, CashEntry::reported,
                    r -> r.inventory()!=null, r -> r.receivables()!=null, r -> r.payables()!=null,
                    CashEntry::allThree, CashEntry::complete);
            for (var filter : checks) out.add(entrants.stream().filter(filter).count());
            out.add(formed.size());
            out.add(formed.stream().filter(CashEntry::hasNext).count());
            out.add(paired.size());
            out.add(eligible.isEmpty() ? null : eligible.lastKey());
            out.add(eligible.size());
            out.add(history.size());
            for (var model : Model.values())
                out.add(eligible.size()>=2 && !test.isEmpty() ? model.error(history,test) : null);
            result.add(out);
            if (!test.isEmpty()) cohorts.put(year,test);
        }
        return result;
    }

    private static List<List<Object>> evaluate(Path path) throws IOException {
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        var keys = new HashSet<String>();
        var joint = new HashMap<String,Boolean>();
        var cn = new ArrayList<CashEntry>();
        var us = new ArrayList<CashEntry>();
        try (var reader = Files.newBufferedReader(path); var parsed = format.parse(reader)) {
            if (!parsed.getHeaderNames().equals(CashEntry.HEADER)) throw new IllegalArgumentException("Bad columns");
            for (var record : parsed) {
                var row = CashEntry.read(record);
                if (!keys.add(row.symbol()+"/"+row.year())) throw new IllegalArgumentException("Duplicate statement");
                if (joint.computeIfAbsent(row.symbol(),k -> row.shared()) != row.shared())
                    throw new IllegalArgumentException("Inconsistent joint issuer");
                (row.market().equals("CN") ? cn : us).add(row);
            }
        }
        var all = series("CN",cn);
        all.addAll(series("US",us));
        all.addAll(series("US_distinct",us.stream().filter(r -> !r.shared()).toList()));
        return all;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length != 2 || args[1].equals("--help")) {
            (args.length == 2 ? out : err).println(HELP);
            return args.length == 2 ? 0 : 2;
        }
        try {
            var results = evaluate(Path.of(args[1]));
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
