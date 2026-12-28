package filings.rd;

import filings.model.RankRidge;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.ToDoubleFunction;

/** Forecast an industry-adjusted, fractional growth rank using only cohorts through t-2. */
final class LagForecast {
    private LagForecast() {}

    record Example(double sales, double current, double stock, double own, double target) {}

    record Errors(Integer trainEnd, Integer trainN, Double sales, Double current, Double stock, Double own) {
        static final Errors EMPTY = new Errors(null, null, null, null, null, null);
    }

    static List<Example> examples(List<Observation> entrants, List<Observation> paired) {
        if (paired.size() < 30) return List.of();
        // Score all entrants, including those we cannot eventually evaluate.
        var ranks = new Ranks(entrants);
        double[] history = ranks.centered(Observation::history);
        double[] current = ranks.centered(Observation::intensity);
        double[] stock = ranks.centered(Observation::stock);
        double[] own = ranks.centered(Observation::annual);
        double[] target = new Ranks(paired).centered(Observation::next);
        var index = new HashMap<String, Integer>();
        for (int i = 0; i < entrants.size(); i++) index.put(entrants.get(i).id(), i);
        int n = entrants.size();
        var batch = new ArrayList<Example>();
        for (int j = 0; j < paired.size(); j++) {
            int i = index.get(paired.get(j).id());
            batch.add(new Example(history[i]/n, current[i]/n, stock[i]/n, own[i]/n, target[j]/paired.size()));
        }
        return batch;
    }

    static Errors compare(int year, Map<Integer, List<Example>> completed, List<Example> test) {
        var training = new ArrayList<Example>();
        if (test.isEmpty() || year < 2022) return Errors.EMPTY;
        for (int y = 2020; y <= year-2; y++) {
            var sample = completed.get(y);
            if (sample == null || sample.isEmpty()) return Errors.EMPTY;
            training.addAll(sample);
        }
        return new Errors(year-2, training.size(),
                error(training, test, List.of(Example::sales)),
                error(training, test, List.of(Example::sales, Example::current)),
                error(training, test, List.of(Example::sales, Example::current, Example::stock)),
                error(training, test, List.of(Example::sales, Example::current, Example::own)));
    }

    private static double error(List<Example> train, List<Example> test, List<ToDoubleFunction<Example>> fields) {
        double[] weights = fit(train, fields);
        return test.stream().mapToDouble(row -> {
            double prediction = 0;
            for (int i = 0; i < fields.size(); i++) prediction += weights[i]*fields.get(i).applyAsDouble(row);
            return Math.abs(row.target - prediction);
        }).average().orElseThrow();
    }

    static double[] fit(List<Example> train, List<ToDoubleFunction<Example>> fields) {
        return RankRidge.fit(train, fields, Example::target);
    }
}
