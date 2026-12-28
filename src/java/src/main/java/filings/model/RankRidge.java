package filings.model;

import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.function.Function;
import java.util.function.ToDoubleFunction;
import java.util.stream.IntStream;

/** Common rank and ridge calculations for the R&D and cash flow studies. */
public final class RankRidge {
    private RankRidge() {}

    public static double[] midranks(double[] values) {
        Integer[] order = IntStream.range(0, values.length).boxed().toArray(Integer[]::new);
        Arrays.sort(order, Comparator.comparingDouble(i -> values[i]));
        double[] result = new double[values.length];
        for (int first = 0; first < order.length; ) {
            if (!Double.isFinite(values[order[first]])) throw new IllegalArgumentException("Non-finite rank");
            int next = first + 1;
            while (next < order.length && values[order[first]] == values[order[next]]) next++;
            for (int i = first; i < next; i++) result[order[i]] = (first + next + 1) / 2.0;
            first = next;
        }
        return result;
    }

    public static <T> double[] centered(List<T> rows, Function<T, String> industry, ToDoubleFunction<T> field) {
        double[] scaled = midranks(rows.stream().mapToDouble(field).toArray());
        var stats = new HashMap<String, java.util.DoubleSummaryStatistics>();
        for (int i = 0; i < scaled.length; i++) {
            stats.computeIfAbsent(industry.apply(rows.get(i)), k -> new java.util.DoubleSummaryStatistics())
                    .accept(scaled[i]);
        }
        for (int i = 0; i < scaled.length; i++) scaled[i] -= stats.get(industry.apply(rows.get(i))).getAverage();
        return scaled;
    }

    // Independent of Python's normal-equation solver. Append sqrt(n * penalty) times the
    // identity to the design, zeroes to the target, then solve by a thin QR factorisation.
    public static <T> double[] fit(List<T> train, List<ToDoubleFunction<T>> fields, ToDoubleFunction<T> target) {
        return solve(train, fields, target, .001);
    }

    /** Remove linear exposure to concurrent controls. The caller supplies the intercept column. */
    public static <T> double[] leastSquares(List<T> rows, List<ToDoubleFunction<T>> fields,
                                             ToDoubleFunction<T> target) {
        return solve(rows, fields, target, 0);
    }

    private static <T> double[] solve(List<T> train, List<ToDoubleFunction<T>> fields,
                                      ToDoubleFunction<T> target, double penalty) {
        int n = train.size(), k = fields.size();
        if (n == 0 || k == 0) throw new IllegalArgumentException("Missing training rows or predictors");
        double[][] columns = new double[k][n+k], upper = new double[k][k];
        double[] y = new double[n+k], beta = new double[k];
        for (int i = 0; i < n; i++) {
            y[i] = target.applyAsDouble(train.get(i));
            for (int j = 0; j < k; j++) columns[j][i] = fields.get(j).applyAsDouble(train.get(i));
        }
        for (int j = 0; j < k; j++) {
            double[] col = columns[j];
            col[n+j] = Math.sqrt(n*penalty);
            for (int i = 0; i < j; i++) {
                upper[i][j] = dot(columns[i], col);
                for (int r = 0; r < col.length; r++) col[r] -= upper[i][j]*columns[i][r];
            }
            upper[j][j] = Math.sqrt(dot(col, col));
            if (!(upper[j][j] > 1e-12 * Math.sqrt(n)) || !Double.isFinite(upper[j][j]))
                throw new IllegalArgumentException("Linearly dependent or invalid predictors");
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
