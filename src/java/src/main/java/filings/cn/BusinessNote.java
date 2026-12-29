package filings.cn;

import org.apache.commons.csv.CSVPrinter;

import java.io.IOException;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

/** A reported business split must add up and independently tie to the group statements. */
final class BusinessNote {
    private BusinessNote() {}

    static final List<String> HEADER = List.of("sha256", "layout_sha256", "status",
            "scope_page", "scope_line", "note_page", "title_line", "main_page", "main_line",
            "other_page", "other_line", "total_page", "total_line", "currency", "cost_page", "cost_line",
            "main_revenue", "main_cost", "main_prior_revenue",
            "main_prior_cost", "other_revenue", "other_cost", "other_prior_revenue", "other_prior_cost",
            "revenue", "cost", "prior_revenue", "prior_cost");

    record Table(Heading.Line scope, Heading.Line title, Heading.Line first, Heading.Line second,
                 Heading.Line sum, String currency, List<BigDecimal> main, List<BigDecimal> other,
                 List<BigDecimal> total) {}
    record Result(String status, Table note, Heading.Line cost) {
        Result(String status) {
            this(status, null, null);
        }

        void print(CSVPrinter csv, String sha, String layout) throws IOException {
            csv.print(sha);
            csv.print(layout);
            csv.print(status);
            if (note == null) {
                for (int i = 3; i < HEADER.size(); i++) csv.print("");
            } else {
                for (var x : List.of(note.scope.page(), note.scope.number(), note.title.page(),
                        note.title.number(), note.first.page(), note.first.number(), note.second.page(),
                        note.second.number(), note.sum.page(), note.sum.number(),
                        note.currency, cost.page(), cost.number())) csv.print(x);
                for (var values : List.of(note.main, note.other, note.total))
                    for (var value : values) csv.print(value.toPlainString());
            }
            csv.println();
        }
    }

    private static final String CHAPTER = "[一二三四五六七八九十]{1,3}[、.]";
    private static final Pattern GROUP = Pattern.compile(CHAPTER
            + "合并财务报表(?:主要)?项目(?:注释|附注|说明)(?:\\(续\\))?");
    private static final Pattern NUMBERED = Pattern.compile("^" + CHAPTER);
    private static final Pattern NEXT = Pattern.compile("^(?:第[一二三四五六七八九十]+节"
            + "|.{0,8}(?:母公司|本公司|单体|单独)(?:财务报表|报表|利润表|损益表|资产负债表|现金流量表)"
            + "|.{0,8}公司财务报表(?:主要)?项目)");
    private static final Pattern TITLE = Pattern.compile(
            "(?:[0-9]{1,3}[、.]?|\\([0-9]{1,3}\\)\\.?)营业收入[、和及与/]?营业成本(?:情况)?");
    private static final Pattern UNIT = Pattern.compile("(?:金额)?单位:?(?:人民币)?元(?:币种:?人民币)?");
    private static final Pattern COST = Pattern.compile(
            "(?:[一二三四五六七八九十0-9]{1,3}[、.])?(?:(?:其中|减):)?营业成本"
                    + "(?:注释[0-9]{1,3}|[一二三四五六七八九十、().0-9注附]{1,14})?");
    private static final Pattern EXPENSES = Pattern.compile("(?:二、)?营业总成本[-+(),0-9.]+");
    private static final List<String> FINANCIAL = List.of("利息收入", "已赚保费", "手续费及佣金收入");
    private static final Pattern YEARS = Pattern.compile("(?:项目)?(?:本期发生额上期发生额|本年发生额上年发生额)");

    private static final Pattern FOOTER = Pattern.compile("[0-9]{1,4}(?:/[0-9]{1,4})?|第[0-9]{1,4}页/?共[0-9]{1,4}页");
    private static final Pattern PAY = Pattern.compile("[七八九]、(?:短期利润分享计划|其他短期薪酬)[-+0-9.,()]*");

    /** Only remove an actual footer followed immediately by the same year's report banner. */
    private static List<Heading.Line> block(List<Heading.Line> lines, int start, int year) {
        var slice = new ArrayList<Heading.Line>();
        int page = lines.get(start).page();
        boolean crossed = false;
        for (int i = start; i < lines.size() && slice.size() < 11; i++) {
            var line = lines.get(i);
            if (line.page() != page) break;
            if (!crossed && i + 1 < lines.size() && lines.get(i + 1).page() == page + 1
                    && FOOTER.matcher(line.text()).matches()) {
                var banner = lines.get(i + 1).text();
                if (!banner.matches(".{1,60}" + year + "年年?度报告(?:全文)?")
                        || banner.matches(".*(?:母公司|更正|调整|重述|附注).*")) break;
                page++;
                crossed = true;
                i++;
            } else slice.add(line);
        }
        return slice;
    }

    private static boolean financeRows(List<Heading.Line> rows) {
        if (rows.size() <= FINANCIAL.size()) return false;
        for (int i = 0; i < FINANCIAL.size(); i++) {
            var line = rows.get(i + 1);
            String label = FINANCIAL.get(i);
            if (!line.text().equals(label) && !line.raw().matches(label + "\\s+0\\.00\\s+0\\.00"))
                return false;
        }
        return true;
    }

    private static boolean endsSection(String text, Heading.Line start) {
        if (NEXT.matcher(text).find()) return true;
        if (!NUMBERED.matcher(text).find() || PAY.matcher(text).matches()) return false;
        // Rows in a note (e.g. 一、合营企业) often restart the numbering from one.
        // A parent heading always wins, independent of its ordinal.
        if (text.contains("十、") || text.charAt(1) != '、' && text.charAt(1) != '.') return true;
        String digits = "一二三四五六七八九十";
        return digits.indexOf(text.charAt(0)) >= digits.indexOf(start.text().charAt(0));
    }

    private static List<BigDecimal> values(Heading.Line line, String label) {
        var cells = line.raw().split("\\s+");
        if (cells.length < 5) return null;
        int start = cells.length - 4;
        if (!String.join("", List.of(cells).subList(0, start)).equals(label)) return null;
        var result = new ArrayList<BigDecimal>();
        for (int i = start; i < cells.length; i++) {
            var value = Layout.value(cells[i]);
            if (value == null) return null;
            result.add(value);
        }
        return List.copyOf(result);
    }

    private static Result table(Heading.Line scope, List<Heading.Line> lines, int year) {
        var title = lines.getFirst();
        String currency = null;
        boolean years = false, labels = false, project = false;
        for (int i = 1; i < Math.min(9, lines.size()); i++) {
            var item = lines.get(i);
            String token = item.text();
            if (i == 1 && token.equals("√适用□不适用")) continue;
            if (UNIT.matcher(token).matches() && currency == null && !labels) {
                currency = token.contains("人民币") ? "CNY" : "unit_only";
            } else if (token.equals("项目") && !project) {
                project = true;
            } else if (!years && (YEARS.matcher(token).matches()
                    || token.equals(year + "年" + (year - 1) + "年")
                    || token.equals(year + "年度" + (year - 1) + "年度"))) {
                years = true;
            } else if (token.equals("收入成本收入成本") && years && !labels) {
                labels = true;
            } else if (token.startsWith("主营业务") && labels && currency != null && i + 2 < lines.size()) {
                var next = lines.get(i + 1);
                var last = lines.get(i + 2);
                var main = values(item, "主营业务");
                var other = values(next, "其他业务");
                var total = values(last, "合计");
                if (main == null || other == null || total == null) return new Result("missing_row");
                for (int col = 0; col < 4; col++) {
                    if (main.get(col).add(other.get(col)).compareTo(total.get(col)) != 0)
                        return new Result("sum");
                }
                return new Result("table", new Table(scope, title, item, next, last, currency,
                        main, other, total), null);
            } else {
                return new Result("header");
            }
        }
        return new Result("header");
    }

    private static Result check(Table table, List<Heading.Line> lines, int year) {
        var sales = RevenueColumns.read(lines, year, true);
        var fact = sales.fact();
        if (fact == null || fact.scale() != 0) return new Result("statement");
        if (fact.amount().compareTo(table.total.get(0)) != 0 || sales.prior().compareTo(table.total.get(2)) != 0)
            return new Result("revenue");
        for (int i = 0; i < lines.size(); i++) {
            var row = lines.get(i);
            if (row.page() != fact.page() || row.number() != fact.line()) continue;
            var nearby = block(lines, i, year);
            int first = financeRows(nearby) ? 4 : 1;
            for (int j = first; j < Math.min(first + 2, nearby.size()); j++) {
                var cost = nearby.get(j);
                if (cost.page() - fact.heading() > 1) break;
                if (j == first && EXPENSES.matcher(cost.text()).matches()) continue;
                var fields = cost.raw().split("\\s+");
                if (fields.length < 3) break;
                int a = fields.length - 2;
                var name = String.join("", List.of(fields).subList(0, a));
                if (!COST.matcher(name).matches()) break;
                BigDecimal current = Layout.value(fields[a]), prior = Layout.value(fields[a + 1]);
                if (current == null || prior == null) break;
                if (current.compareTo(table.total.get(1)) != 0 || prior.compareTo(table.total.get(3)) != 0)
                    return new Result("cost");
                return new Result("candidate", table, cost);
            }
            break;
        }
        return new Result("cost_row");
    }

    static Result read(String text, int year) {
        var lines = Layout.lines(text);
        Heading.Line scope = null;
        int start = -1;
        Heading.Line section = null;
        for (int i = 0; i < lines.size(); i++) {
            var row = lines.get(i);
            String s = row.text();
            if (s.length() > 85) continue;
            if (GROUP.matcher(s).matches()) {
                scope = row;
            } else if (scope != null && endsSection(s, scope)) {
                scope = null;
            } else if (scope != null && TITLE.matcher(s).matches()) {
                // A numbered subheading may repeat a general title immediately above it.
                if (start >= 0 && (i != start + 1 || !s.startsWith("(1)")
                        || lines.get(start).text().startsWith("("))) return new Result("multiple");
                start = i;
                section = scope;
            }
        }
        if (start == -1) return new Result("scope_or_title");
        try {
            var result = table(section, block(lines, start, year), year);
            return result.note() == null ? result : check(result.note(), lines, year);
        } catch (IllegalArgumentException malformed) {
            return new Result("format");
        }
    }
}
