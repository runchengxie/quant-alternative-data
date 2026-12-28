package filings.cn;

import org.apache.commons.csv.CSVPrinter;

import java.io.IOException;
import java.math.BigDecimal;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

/**
 * Review one common consolidated statement layout, without changing the baseline extractor.
 * Use the two printed amounts on the total row to locate columns. Never infer revenue by
 * subtracting the other lines. Missing cells stay empty, even if the printed items add up.
 */
final class RevenueParts {
    private RevenueParts() {}

    static final List<String> HEADER = List.of(
            "sha256", "layout_sha256", "status", "page", "scale", "total_line", "total",
            "revenue_line", "revenue", "interest", "premium", "fees");

    record Cell(int line, BigDecimal value) {
        String display() {
            return value == null ? "" : value.toPlainString();
        }
    }

    record Result(String status, Cell revenue, Cell interest, Cell premium, Cell fees) {
        Result(String status) {
            this(status, null, null, null, null);
        }

        void print(CSVPrinter out, String id, String layout, Layout.Fact total) throws IOException {
            if (revenue == null) {
                out.printRecord(id, layout, status, "", "", "", "", "", "", "", "", "");
            } else {
                out.printRecord(id, layout, status, total.page(), total.scale(), total.line(),
                        total.amount().toPlainString(), revenue.line(), revenue.display(),
                        interest.display(), premium.display(), fees.display());
            }
        }
    }

    private static final List<String> LABELS =
            List.of("其中:营业收入", "利息收入", "已赚保费", "手续费及佣金收入");
    private static final Pattern NOTE = Pattern.compile(
            "(?:\\d{1,3}|\\([一二三四五六七八九十百0-9]{1,5}\\)|"
                    + "(?:[一二三四五六七八九十]{1,3}、){1,2}\\d{1,3})");
    private static final Pattern WORD = Pattern.compile("\\S+");
    private static final Pattern SPACE = Pattern.compile("\\s+");

    private static String compact(String s) {
        return SPACE.matcher(s).replaceAll("");
    }

    private record Token(String text, int start, int end) {}

    private static List<Token> words(String line) {
        var m = WORD.matcher(line);
        var tokens = new ArrayList<Token>();
        while (m.find()) tokens.add(new Token(m.group(), m.start(), m.end()));
        return tokens;
    }

    private record Columns(Token current, Token prior, int scale, boolean notes) {
        private BigDecimal amount(Token token) {
            // A small integer in a note column is not enough evidence.
            if (token.text().matches("\\(?\\d{1,3}\\)?")) throw new IllegalArgumentException();
            BigDecimal n = Layout.value(token.text());
            if (n == null || n.scale() != 2) throw new IllegalArgumentException();
            return n.scaleByPowerOfTen(scale);
        }

        Cell read(String line, int number, String label) {
            if (compact(line).equals(label)) return new Cell(number, null);
            var tokens = words(line);
            int k = tokens.size() - 1;
            if (k < 1) throw new IllegalArgumentException();
            Token last = tokens.get(k);
            if (Math.abs(last.end() - prior.end()) <= 1) {
                amount(last);
                k--;
            }
            Token value = tokens.get(k);
            if (Math.abs(value.end() - current.end()) > 1)
                throw new IllegalArgumentException();
            String prefix = compact(line.substring(0, value.start()));
            if (!prefix.startsWith(label)) throw new IllegalArgumentException();
            String note = prefix.substring(label.length());
            if (!note.isEmpty() && !(notes && NOTE.matcher(note).matches()))
                throw new IllegalArgumentException();
            return new Cell(number, amount(value));
        }
    }

    static Result check(String text, Layout.Fact total) {
        if (total == null) return new Result("no_total");
        if (total.columns() != 2 || total.heading() != total.page())
            return new Result("other_layout");
        String[] page = text.split("\f", -1)[total.page() - 1].split("\\r?\\n");
        int at = total.line() - 1;
        if (at < 0 || at >= page.length) return new Result("ambiguous");
        var block = new ArrayList<Integer>();
        for (int i = at + 1; i < page.length && i <= at + 12 && block.size() < 5; i++)
            if (!page[i].isBlank()) block.add(i);
        if (block.isEmpty()) return new Result("other_layout");
        String first = compact(Normalizer.normalize(page[block.getFirst()], Normalizer.Form.NFKC));
        if (!first.startsWith("其中:")) return new Result("other_layout");
        if (first.startsWith("其中:主营业务收入")) return new Result("main_business");
        if (block.size() != 5 || !compact(page[block.getLast()]).startsWith("二、营业总成本"))
            return new Result("other_layout");
        if (first.equals(LABELS.getFirst())) return new Result("empty_revenue");
        boolean notes = false;
        for (int i = at; i >= 0 && i >= at - 12; i--) {
            if (page[i].contains("\t")) return new Result("ambiguous");
            String s = compact(page[i]);
            if (s.contains("附注") || s.contains("注释号")) notes = true;
            if (s.contains("合并利润表") || s.contains("合并损益表")) break;
        }
        var pair = words(page[at]);
        if (pair.size() < 3) return new Result("ambiguous");
        var columns = new Columns(pair.get(pair.size() - 2), pair.getLast(), total.scale(), notes);
        if (columns.prior().end() - columns.current().end() < 6) return new Result("ambiguous");
        try {
            if (columns.amount(columns.current()).compareTo(total.amount()) != 0)
                return new Result("ambiguous");
            columns.amount(columns.prior());
            var cells = new ArrayList<Cell>();
            BigDecimal printed = BigDecimal.ZERO;
            for (int i = 0; i < LABELS.size(); i++) {
                int index = block.get(i);
                String raw = Normalizer.normalize(page[index], Normalizer.Form.NFKC)
                        .replace('−', '-');
                if (raw.contains("\t")) return new Result("ambiguous");
                Cell cell = columns.read(raw, index + 1, LABELS.get(i));
                cells.add(cell);
                if (cell.value() != null) printed = printed.add(cell.value());
            }
            if (printed.compareTo(total.amount()) != 0) return new Result("unbalanced");
            return new Result("balanced", cells.get(0), cells.get(1), cells.get(2), cells.get(3));
        } catch (IllegalArgumentException invalid) {
            return new Result("ambiguous");
        }
    }
}
