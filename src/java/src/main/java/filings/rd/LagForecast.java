package filings.rd;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.ToDoubleFunction;
import java.util.stream.IntStream;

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

    // Independent of Python's normal-equation solver. Append sqrt(n * penalty) times the
    // identity to the design, zeroes to the target, then solve by a thin QR factorisation.
    static double[] fit(List<Example> train, List<ToDoubleFunction<Example>> fields) {
        int n = train.size(), k = fields.size();
        if (n == 0 || k == 0) throw new IllegalArgumentException("Missing training rows or predictors");
        double[][] columns = new double[k][n+k], upper = new double[k][k];
        double[] y = new double[n+k], beta = new double[k];
        for (int i = 0; i < n; i++) {
            y[i] = train.get(i).target;
            for (int j = 0; j < k; j++) columns[j][i] = fields.get(j).applyAsDouble(train.get(i));
        }
        for (int j = 0; j < k; j++) {
            double[] col = columns[j];
            col[n+j] = Math.sqrt(n*.001);
            for (int i = 0; i < j; i++) {
                upper[i][j] = dot(columns[i], col);
                for (int r = 0; r < col.length; r++) col[r] -= upper[i][j]*columns[i][r];
            }
            upper[j][j] = Math.sqrt(dot(col, col));
            for (int r = 0; r < col.length; r++) col[r] /= upper[j][j];
            beta[j] = dot(col, y);
        }
        for (int i = k-1; i >= 0; i--) {
            for (int j = i+1; j < k; j++) beta[i] -= upper[i][j]*beta[j];
            beta[i] /= upper[i][i];
        }
        return beta;
    }

    private static double dot(double[] a, double[] b) {
        return IntStream.range(0, a.length).mapToDouble(i -> a[i]*b[i]).sum();
    }
}
