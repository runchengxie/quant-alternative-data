package filings.cn;

import static filings.cn.Heading.*;

import java.math.BigDecimal;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/** Extract possible current-year amounts. No comparison data enter this reader. */
final class Layout {
    private Layout() {}

    enum Field {
        revenue(Statement.INCOME, "营业收入"),
        net_profit(Statement.INCOME, "净利润"),
        rd_expenses(Statement.INCOME, "研发费用"),
        total_assets(Statement.BALANCE, "资产总计"),
        total_liabilities(Statement.BALANCE, "负债合计"),
        ocf_net(Statement.CASHFLOW, "经营活动产生的现金流量净额"),
        total_revenue(Statement.INCOME, "营业总收入");

        final Statement table;
        final String label;

        Field(Statement table, String label) {
            this.table = table;
            this.label = label;
        }
    }

    record Fact(
            BigDecimal amount,
            BigDecimal step,
            int page,
            int line,
            int heading,
            int columns,
            int scale) {}

    record Result(String status, Fact fact, boolean repeated) {
        Result(String status, Fact fact) {
            this(status, fact, false);
        }
    }

    private static final Pattern PREFIX =
            Pattern.compile("^(?:\\(?[一二三四五六七八九十0-9]{1,3}[)、.])?(?:(?:其中|减|加)[:：])?");
    private static final Pattern NOTE =
            Pattern.compile(
                    "[一二三四五六七八九十]{1,4}\\(\\d{1,3}\\)\\([a-z]\\)|"
                        + "(?:(?:注释|附注)\\d{1,3}|(?:附注)?[一二三四五六七八九十]{1,4}[、.,·-]?\\(?(?:\\d{1,3}|[一二三四五六七八九十百]{1,5})\\)?"
                        + "|\\((?:\\d{1,3}|[一二三四五六七八九十百]{1,5})\\)|\\d{1,3})");
    private static final Pattern NESTED_NOTE =
            Pattern.compile(
                    "(?:[一二三四五六七八九十]{1,4}[、.]?)?\\d{1,3}\\(\\d{1,2}\\)"
                            + "|\\([一二三四五六七八九十]{1,4}\\)\\.?\\d{1,3}");
    private static final Pattern CASH_WORDS = Pattern.compile("^经营活动(?:产生/\\(使用\\)|\\(使用\\)/产生)的");
    private static final Pattern MONEY =
            Pattern.compile("(?:[1-9]\\d{0,2}(?:,\\d{3})+|0|[1-9]\\d{0,15})(?:\\.\\d{1,2})?");
    private static final Pattern MISSING = Pattern.compile("[-—–]+");
    private static final Pattern SPACE = Pattern.compile("\\s+");
    private static final Pattern LOSS =
            Pattern.compile("^\\((?:净)?亏损(?:总额)?以[^()\\d]{0,12}(?:填列|列示)\\)");

    static Field rowKind(String text) {
        String s = PREFIX.matcher(text).replaceFirst("");
        for (var field : Field.values()) if (s.startsWith(field.label)) return field;
        return null;
    }

    static BigDecimal value(String cell) {
        if (MISSING.matcher(cell).matches()) return null;
        boolean brackets = cell.startsWith("(") && cell.endsWith(")");
        boolean signed = cell.startsWith("-") || cell.startsWith("+");
        var digits =
                brackets ? cell.substring(1, cell.length() - 1) : signed ? cell.substring(1) : cell;
        if (!MONEY.matcher(digits).matches())
            throw new IllegalArgumentException("Not a monetary cell");
        var number = new BigDecimal(digits.replace(",", ""));
        return brackets || cell.startsWith("-") ? number.negate() : number;
    }

    private static boolean validNote(String token, boolean notes) {
        if (token.isEmpty()) return true;
        if (!notes && token.matches("\\d{1,3}")) return false;
        String[] items = token.split("/", -1);
        if (items.length > 2) return false;
        for (var note : items) {
            if (!NOTE.matcher(note).matches() && !NESTED_NOTE.matcher(note).matches()) return false;
        }
        return true;
    }

    // In some PDFs the amount is vertically centered between two halves of a label.
    private static Line stitch(List<Line> lines, int i) {
        Line here = lines.get(i);
        if (i + 1 >= lines.size() || lines.get(i + 1).page() != here.page()) return here;
        Line after = lines.get(i + 1);
        String text = here.raw();
        if (i + 2 < lines.size()
                && lines.get(i + 2).page() == here.page()
                && rowKind(here.text()) == Field.net_profit
                && here.text().contains("(净亏损")
                && !here.text().endsWith(")")
                && lines.get(i + 2).text().matches("(?:填)?列\\)")) {
            text = here.raw() + lines.get(i + 2).text() + " " + after.raw();
        } else if (here.text().startsWith("经营活动")) {
            String first = here.text(), full = Field.ocf_net.label;
            first = CASH_WORDS.matcher(first).replaceFirst("经营活动产生的");
            if (full.startsWith(first) && first.length() >= 7 && first.length() < full.length()) {
                String end = full.substring(first.length());
                if (after.text().startsWith(end)) {
                    text = first + after.raw();
                } else if (i + 2 < lines.size() && lines.get(i + 2).page() == here.page()) {
                    Line third = lines.get(i + 2);
                    if (third.text().equals(end)) text = full + " " + after.raw();
                    else if (third.raw().startsWith(end) && validNote(after.text(), true))
                        text = full + " " + after.raw() + third.raw().substring(end.length());
                    else return here;
                } else return here;
            } else if (after.text().matches("量净额|净额|额")) {
                String start = full.substring(0, full.length() - after.text().length());
                if (!text.startsWith(start + " ")) return here;
                text = full + text.substring(start.length());
            } else return here;
        } else return here;
        return new Line(
                here.page(),
                here.number(),
                here.indent(),
                text,
                SPACE.matcher(text).replaceAll(""));
    }

    private static Fact fact(Heading table, Line line, Field field) {
        String[] parts = SPACE.split(line.raw());
        int first = parts.length - table.columns();
        if (first < 1) return null;
        var label = new StringBuilder();
        for (int i = 0; i < first; i++) label.append(parts[i]);
        String body = PREFIX.matcher(label).replaceFirst("");
        if (!body.startsWith(field.label)) return null;
        String rest = body.substring(field.label.length()).replaceFirst("^\\(续\\)", "");
        if (field == Field.net_profit) rest = LOSS.matcher(rest).replaceFirst("");
        if (field == Field.net_profit && rest.equals("/(亏损)")) rest = "";
        if ((field == Field.revenue || field == Field.total_revenue) && rest.startsWith("合计"))
            rest = rest.substring(2);
        if (!validNote(rest, table.notes())) return null;
        BigDecimal current;
        try {
            current = value(parts[first]);
            if (current == null) return null;
            for (int i = first + 1; i < parts.length; i++) value(parts[i]);
        } catch (IllegalArgumentException malformed) {
            return null;
        }
        if (rest.isEmpty()
                && parts[first].matches("\\(?[1-9]\\d{0,2}\\)?")
                && (table.notes() || parts[first + 1].contains(","))) {
            // A bare note number can slide into a blank current-year column.
            return null;
        }
        return new Fact(
                current.scaleByPowerOfTen(table.scale()),
                BigDecimal.ONE.scaleByPowerOfTen(table.scale() - current.scale()),
                line.page(),
                line.number(),
                table.page(),
                table.columns(),
                table.scale());
    }

    static List<Line> lines(String text) {
        var lines = new ArrayList<Line>();
        int page = 0;
        for (String content : text.split("\f", -1)) {
            page++;
            int number = 0;
            for (String line : content.split("\r?\n")) {
                number++;
                if (line.isBlank()) continue;
                String raw =
                        Normalizer.normalize(line, Normalizer.Form.NFKC).strip().replace('−', '-');
                if (raw.startsWith("经营活动")) raw = CASH_WORDS.matcher(raw).replaceFirst("经营活动产生的");
                if (raw.startsWith("资产总额")) raw = raw.replaceFirst("^资产总额", "资产总计");
                if (raw.startsWith("负债总额")) raw = raw.replaceFirst("^负债总额", "负债合计");
                lines.add(
                        new Line(
                                page,
                                number,
                                line.length() - line.stripLeading().length(),
                                raw,
                                SPACE.matcher(raw).replaceAll("")));
            }
        }
        return lines;
    }

    // A bank may print the revenue heading by itself. Accept a subtotal only when
    // the next row begins expenses and the preceding section is unambiguous.
    private static Line bankSubtotal(List<Line> lines, int i, Heading table) {
        Line row = lines.get(i);
        if (table.statement() != Statement.INCOME
                || table.columns() != 4
                || !row.text().startsWith("小计")
                || i + 1 >= lines.size()
                || lines.get(i + 1).page() != row.page()
                || !lines.get(i + 1).text().equals("二、营业支出")) return row;
        boolean interest = false, commission = false;
        for (int k = i - 1; k >= 0 && k >= i - 36; k--) {
            Line previous = lines.get(k);
            String t = previous.text();
            if (previous.page() != row.page() || title(t) != null || stops(t) || t.startsWith("小计"))
                break;
            if (interest && commission && t.equals("一、营业收入"))
                return new Line(
                        row.page(),
                        row.number(),
                        row.indent(),
                        row.raw().replaceFirst("^小计", "营业收入"),
                        t);
            if (t.startsWith("利息净收入")) interest = true;
            if (t.startsWith("手续费及佣金净收入")) commission = true;
            if (t.matches("^[一二三四五六七八九十]+、.*")) break;
        }
        return row;
    }

    static Map<Field, Result> extract(String text, int year) {
        return extract(lines(text), year);
    }

    static Map<Field, Result> extract(List<Line> lines, int year) {
        var result = new EnumMap<Field, Result>(Field.class);
        for (var field : Field.values())
            result.put(field, new Result(lines.isEmpty() ? "empty_text" : "no_heading", null));
        Heading table = null;
        for (int i = 0; i < lines.size(); i++) {
            var line = lines.get(i);
            String s = line.text();
            Statement kind = title(s);
            if (kind != null) {
                table = Heading.read(lines, i, year, kind);
                for (var field : Field.values()) {
                    if (field.table != kind) continue;
                    var before = result.get(field);
                    if (before.fact() == null
                            && !before.status().equals("conflict")
                            && !before.status().equals("row"))
                        result.put(
                                field,
                                new Result(
                                        table.problem().isEmpty() ? "row" : table.problem(), null));
                }
                continue;
            }
            if (table == null) continue;
            if (line.page() > table.page() + 3 || Heading.stops(s)) {
                table = null;
                continue;
            }
            if (!table.problem().isEmpty()) continue;
            Integer unit = Heading.unit(s);
            if ((unit != null && unit != table.scale())
                    || line.page() > table.page() && unsupported(s)) {
                table = null;
                continue;
            }
            line = s.startsWith("小计") ? bankSubtotal(lines, i, table) : stitch(lines, i);
            Field field = rowKind(line.text());
            if (field == null || field.table != table.statement()) continue;
            if (field == Field.net_profit
                    && i > 0
                    && lines.get(i - 1).text().matches(".*(?:归属|少数股东|母公司股东|持续经营|终止经营).{0,25}的?"))
                continue;
            Fact found = fact(table, line, field);
            if (found == null) continue;
            var before = result.get(field);
            if (before.status().equals("conflict")) continue;
            if (before.fact() != null
                    && (before.fact().amount().compareTo(found.amount()) != 0
                            || before.fact().step().compareTo(found.step()) != 0)) {
                result.put(field, new Result("conflict", null));
            } else if (before.fact() == null) {
                result.put(field, new Result("candidate", found));
            } else {
                // Equal current amounts do not prove equal comparative amounts.
                result.put(field, new Result(before.status(), before.fact(), true));
            }
        }
        return result;
    }
}
