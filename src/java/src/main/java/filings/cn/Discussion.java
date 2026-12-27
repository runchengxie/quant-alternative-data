package filings.cn;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

/** Locate conservative section candidates in physical PDF page order. No OCR fallback. */
final class Discussion {
    private Discussion() {}
    private static final Pattern WHITESPACE = Pattern.compile("[\\s\\p{Z}]+");
    private static final Pattern HEADING = Pattern.compile(
            "第([三四五345])([节章])[、.．]?(管理层讨论与分析|经营情况讨论与分析|公司治理(?:、环境和社会)?|重要事项)");
    private static final Pattern NUMBERS = Pattern.compile("[0-9０-９]+");

    record Section(String status, String kind, int start, int end, int characters,
                   int han, Set<Long> grams, Set<Long> masked) {
        static Section missing(String status) {
            return new Section(status, "", 0, 0, 0, 0, Set.of(), Set.of());
        }
    }

    private record Title(int page, int line, int number, String unit, String label) {
        boolean begins() {
            return (number == 3 || number == 4)
                    && (label.equals("管理层讨论与分析") || label.equals("经营情况讨论与分析"));
        }

        boolean ends(Title left) {
            return unit.equals(left.unit) && number == left.number + 1
                    && (left.label.equals("管理层讨论与分析") ? label.startsWith("公司治理") : label.equals("重要事项"));
        }
    }

    private static List<Title> headings(String[] pages) {
        var headings = new ArrayList<Title>();
        for (int i = 0; i < pages.length; i++) {
            int line = 0;
            for (String raw : pages[i].split("\n")) {
                if (raw.indexOf('第') >= 0) {
                    var m = HEADING.matcher(WHITESPACE.matcher(raw).replaceAll(""));
                    if (m.matches()) {
                        int n = 3 + "三四五345".indexOf(m.group(1)) % 3;
                        headings.add(new Title(i, line, n, m.group(2), m.group(3)));
                    }
                }
                line++;
            }
        }
        return headings;
    }

    static Section locate(String layout) {
        String[] pages = layout.split("\f", -1);
        var titles = headings(pages);
        Title start = null, end = null;
        // A same-page pair is commonly a contents entry. Repeated body headings are ambiguous.
        for (int i = 0; i < titles.size(); i++) {
            Title t = titles.get(i);
            if (!t.begins()) continue;
            Title next = i + 1 < titles.size() ? titles.get(i + 1) : null;
            if (next != null && next.ends(t) && next.page == t.page) {
                i++;
                continue;
            }
            if (start != null) return Section.missing("ambiguous");
            start = t;
            if (next != null && next.ends(t)) end = next;
        }
        if (start == null || end == null || end.page - start.page < 2) return Section.missing("boundary");
        for (var title : titles) {
            if (title != end && title.page >= end.page && title.ends(start)) return Section.missing("ambiguous");
        }
        var body = new StringBuilder();
        for (int p = start.page; p <= end.page; p++) {
            String[] lines = pages[p].split("\n", -1);
            int from = p == start.page ? start.line + 1 : 0;
            int to = p == end.page ? end.line : lines.length;
            for (int j = from; j < to; j++) body.append(WHITESPACE.matcher(lines[j]).replaceAll(""));
        }
        int chars = body.codePointCount(0, body.length());
        int han = (int)body.codePoints().filter(c -> Character.UnicodeScript.of(c) == Character.UnicodeScript.HAN).count();
        String status = chars < 2000 || chars > 500000 ? "length"
                : han < 500 || body.indexOf("\uFFFD") >= 0 ? "sparse" : "candidate";
        String kind = start.label.equals("管理层讨论与分析") ? "discussion" : "operations";
        boolean valid = status.equals("candidate");
        return new Section(status, kind, start.page + 1, end.page + 1, chars, han,
                valid ? grams(body.toString()) : Set.of(),
                valid ? grams(NUMBERS.matcher(body).replaceAll("#")) : Set.of());
    }

    /** Three Unicode scalars take 63 bits. No hash approximation or UTF-16 surrogate split. */
    static Set<Long> grams(String text) {
        Set<Long> result = new HashSet<>();
        long window = 0;
        int count = 0;
        for (int i = 0; i < text.length();) {
            int point = text.codePointAt(i);
            i += Character.charCount(point);
            window = ((window << 21) | point) & Long.MAX_VALUE;
            if (++count >= 3) result.add(window);
        }
        return result;
    }

    record Change(int shared, int union) {
        double distance() { return 1.0 - (double)shared / union; }
    }

    static Change diff(Set<Long> a, Set<Long> b) {
        if (a.isEmpty() || b.isEmpty()) throw new IllegalArgumentException("No comparable trigrams");
        int shared = 0;
        for (long key : a) if (b.contains(key)) shared++;
        return new Change(shared, a.size() + b.size() - shared);
    }
}
