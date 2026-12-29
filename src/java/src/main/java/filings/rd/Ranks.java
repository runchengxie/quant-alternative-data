package filings.rd;

import filings.model.RankRidge;
import filings.model.RankAssociation;
import static filings.model.RankAssociation.dot;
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

    static double[] residual(double[] y, double[] x) {
        return RankAssociation.residual(y, x);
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
        return RankAssociation.correlation(x,y);
    }

    static Double partial(double[] x, double[] y, double[] control) {
        return RankAssociation.partial(x,y,control);
    }
}
