package filings.rd;

import filings.model.RankRidge;
import java.util.Arrays;
import java.util.List;
import java.util.function.ToDoubleFunction;
import java.util.stream.IntStream;

/** Ranks are global within a sample, then centred by sector. OLS uses at most two controls. */
final class Ranks {
    private final List<Observation> rows;

    Ranks(List<Observation> rows) {
        this.rows = rows;
    }

    double[] rank(ToDoubleFunction<Observation> field) {
        return midranks(rows.stream().mapToDouble(field).toArray());
    }

    static double[] midranks(double[] values) {
        return RankRidge.midranks(values);
    }

    double[] centered(ToDoubleFunction<Observation> field) {
        return RankRidge.centered(rows, Observation::sector, field);
    }

    private static double dot(double[] a, double[] b) {
        return IntStream.range(0, a.length).mapToDouble(i -> a[i]*b[i]).sum();
    }

    static double[] residual(double[] y, double[] x) {
        double xx = dot(x, x);
        if (xx < 1e-16) return y;
        double slope = dot(x, y) / xx;
        return IntStream.range(0, y.length).mapToDouble(i -> y[i] - slope*x[i]).toArray();
    }

    // Solve the two-by-two normal equations separately from the Python projection code.
    static double[] residual(double[] y, double[] x, double[] z) {
        double xx = dot(x, x), zz = dot(z, z), xz = dot(x, z);
        if (xx < 1e-16) return residual(y, z);
        double determinant = xx*zz - xz*xz;
        if (determinant <= Math.ulp(xx*zz)*8) return residual(y, x);
        double xy = dot(x, y), zy = dot(z, y);
        double a = (xy*zz - zy*xz)/determinant;
        double b = (zy*xx - xy*xz)/determinant;
        return IntStream.range(0, y.length).mapToDouble(i -> y[i] - a*x[i] - b*z[i]).toArray();
    }

    static Double correlation(double[] x, double[] y) {
        if (x.length < 30) return null;
        double u = Arrays.stream(x).average().orElseThrow();
        double v = Arrays.stream(y).average().orElseThrow();
        double[] a = Arrays.stream(x).map(t -> t-u).toArray(), b = Arrays.stream(y).map(t -> t-v).toArray();
        if (Arrays.stream(a).allMatch(t -> Math.abs(t) < 1e-8)
                || Arrays.stream(b).allMatch(t -> Math.abs(t) < 1e-8)) return null;
        double norm = Math.sqrt(dot(a, a)*dot(b, b));
        return norm <= 1e-8 ? null : dot(a, b)/norm;
    }

    static Double partial(double[] x, double[] y, double[] control) {
        return correlation(residual(x, control), residual(y, control));
    }
}
