package filings.cn;

import org.apache.commons.csv.CSVPrinter;

import java.io.IOException;
import java.math.BigDecimal;
import java.util.List;
import java.util.regex.Pattern;
import java.util.stream.Stream;

/** Retain the prior-year column without changing the original current-year scan. */
final class RevenueColumns {
    private RevenueColumns() {}

    static final List<String> HEADER = List.of(
            "sha256", "layout_sha256", "status", "page", "line", "title_line", "years_line",
            "scale", "currency", "amount", "step", "prior", "prior_step");
    static final List<String> WINDOW_HEADER =
            Stream.concat(HEADER.stream(), Stream.of("title_page", "years_page")).toList();

    record Result(String status, Layout.Fact fact, int title, int years, int yearPage, String currency,
                  BigDecimal prior, BigDecimal priorStep) {
        Result(String status) {
            this(status, null, 0, 0, 0, "", null, null);
        }

        void print(CSVPrinter out, String digest, String layout, boolean pages) throws IOException {
            out.print(digest);
            out.print(layout);
            out.print(status);
            if (fact == null) {
                for (int i = 3; i < HEADER.size(); i++) out.print("");
            } else {
                for (Object value : List.of(fact.page(), fact.line(), title, years,
                        fact.scale(), currency, fact.amount().toPlainString(),
                        fact.step().toPlainString(), prior.toPlainString(), priorStep.toPlainString()))
                    out.print(value);
            }
            if (pages) {
                out.print(fact == null ? "" : fact.heading());
                out.print(fact == null ? "" : yearPage);
            }
            out.println();
        }
    }

    private static final Pattern YEARS = Pattern.compile(
            "(?:项目|科目)?(?:附注)?[一二三四五六七八九十、0-9]{0,3}"
                    + "((?:19|20)\\d{2})年度?((?:19|20)\\d{2})年度?");
    private static final Pattern ADJUSTED = Pattern.compile("追溯|重述|重列|重新列报|调整|更正");
    private static final Pattern FOREIGN = Pattern.compile(
            "美元|美金|港元|港币|外币|欧元|日元|韩元|新加坡元|新台币|澳元|英镑|USD|HKD|JPY|EUR",
            Pattern.CASE_INSENSITIVE);

    static Result read(String text, int year) {
        return read(text, year, false);
    }

    static Result read(String text, int year, boolean allowContinuation) {
        return read(Layout.lines(text), year, allowContinuation);
    }

    static Result read(List<Heading.Line> lines, int year, boolean allowContinuation) {
        var base = Layout.extract(lines, year).get(Layout.Field.revenue);
        var fact = base.fact();
        if (fact == null) return new Result(base.status());
        if (base.repeated()) return new Result("repeated");
        if (fact.columns() != 2) return new Result("multi_scope");
        boolean split = fact.heading() != fact.page();
        if (split && (!allowContinuation || fact.heading() + 1 != fact.page()))
            return new Result("split_page");

        int title = 0, years = 0, yearPage = 0, span = 0;
        boolean cny = false, unit = false, total = false;
        for (var line : lines) {
            if (line.page() < fact.heading() || line.page() > fact.page()) continue;
            String s = line.text();
            if (line.page() == fact.page() && line.number() == fact.line()) {
                if (title == 0 || years == 0) return new Result("year_labels");
                if (!unit) return new Result("unit_outside_header");
                // A bank subtotal can stand in for the current amount in the broad scan.
                if (Layout.rowKind(s) != Layout.Field.revenue || s.contains("营业收入合计"))
                    return new Result("label");
                String[] cells = line.raw().split("\\s+");
                var prior = Layout.value(cells[cells.length - 1]);
                if (prior == null) return new Result("prior_missing");
                return new Result("candidate", fact, title, years, yearPage, cny ? "CNY" : "unit_only",
                        prior.scaleByPowerOfTen(fact.scale()),
                        BigDecimal.ONE.scaleByPowerOfTen(fact.scale() - prior.scale()));
            }
            if (Heading.title(s) == Heading.Statement.INCOME) {
                if (split && (title != 0 || line.page() != fact.heading()))
                    return new Result("discontinuity");
                title = line.number();
                years = 0;
                cny = unit = false;
                continue;
            }
            if (title == 0) continue;
            if (split && (++span > 12 || Heading.stops(s) || Heading.unsupported(s)))
                return new Result("discontinuity");
            if (ADJUSTED.matcher(s).find()) return new Result("adjusted");
            if (FOREIGN.matcher(s).find()) return new Result("currency");
            if (s.contains("人民币")) cny = true;
            Integer scale = Heading.unit(s);
            if (split && scale != null && scale != fact.scale()) return new Result("unit");
            if (scale != null && scale == fact.scale()) unit = true;
            var labels = YEARS.matcher(s);
            if (labels.matches()) {
                if (years != 0 || Integer.parseInt(labels.group(1)) != year
                        || Integer.parseInt(labels.group(2)) != year - 1)
                    return new Result("year_labels");
                years = line.number();
                yearPage = line.page();
            } else if (split) {
                // Do not cross arbitrary text to reach a number on the next page.
                if (Layout.rowKind(s) == Layout.Field.total_revenue) {
                    if (total || years == 0) return new Result("discontinuity");
                    total = true;
                } else if (!bridge(s, year, scale)) return new Result("discontinuity");
            }
        }
        throw new IllegalArgumentException("Cannot locate the reported revenue row");
    }

    private static boolean bridge(String s, int year, Integer scale) {
        if (s.length() > 80) return false;
        if (scale != null)
            return s.matches("(?:金额)?单位:?(?:均?为)?(?:人民币)?(?:百万元|万元|千元|元)(?:币种:?人民币)?");
        return s.matches("[0-9]{1,4}(?:/[0-9]{1,4})?|~[0-9]{1,4}~|第[0-9]{1,4}页/共[0-9]{1,4}页")
                || s.equals(year + "年度") || s.equals(year + "年")
                || s.matches(year + "年1[-—至]12月")
                || s.matches(".{0,64}" + year + "年年?度报告(?:全文)?");
    }
}
