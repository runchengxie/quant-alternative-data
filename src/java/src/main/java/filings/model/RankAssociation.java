package filings.model;

import java.util.Arrays;
import java.util.stream.IntStream;

/** Correlations with the shared thirty-row floor. Inputs are ranked by the caller. */
public final class RankAssociation {
    private RankAssociation() {}

    public static double dot(double[] a, double[] b) {
        return IntStream.range(0, a.length).mapToDouble(i -> a[i]*b[i]).sum();
    }

    public static double[] residual(double[] y, double[] x) {
        double xx = dot(x, x);
        if (xx < 1e-16) return y;
        double slope = dot(x, y) / xx;
        return IntStream.range(0, y.length).mapToDouble(i -> y[i] - slope*x[i]).toArray();
    }

    public static Double correlation(double[] x, double[] y) {
        if (x.length < 30) return null;
        double u = Arrays.stream(x).average().orElseThrow();
        double v = Arrays.stream(y).average().orElseThrow();
        double[] a = Arrays.stream(x).map(t -> t-u).toArray(), b = Arrays.stream(y).map(t -> t-v).toArray();
        if (Arrays.stream(a).allMatch(t -> Math.abs(t) < 1e-8)
                || Arrays.stream(b).allMatch(t -> Math.abs(t) < 1e-8)) return null;
        double norm = Math.sqrt(dot(a, a)*dot(b, b));
        return norm <= 1e-8 ? null : dot(a, b)/norm;
    }

    public static Double partial(double[] x, double[] y, double[] control) {
        return correlation(residual(x, control), residual(y, control));
    }
}
