package filings.cn;

import java.io.IOException;
import java.math.BigDecimal;
import java.util.List;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import org.apache.commons.csv.CSVPrinter;

/** Separate replay for missed annual columns. Do not relax the other statement scans. */
final class RevenuePeriods {
    static final List<String> HEADER = Stream.concat(
            Stream.of("basis"), RevenueColumns.WINDOW_HEADER.stream()).toList();

    record Reading(String basis, RevenueColumns.Result result) {
        void print(CSVPrinter csv, String id, String layout) throws IOException {
            csv.print(basis);
            result.print(csv, id, layout, true);
        }
    }

    private static final String CN = "[一二三四五六七八九十百]{1,5}";
    private static final String HEADING = "(?:项目|科目)?(?:(?:附注|注释号?)(?:" + CN + ")?)?";
    private static final Pattern TITLE = Pattern.compile(
            "(?:[一二三四五六七八九十0-9(]{1,4}[、.)])?合并(?:利润|损益)表");
    private static final Pattern STOP = Pattern.compile(
            "外币|美金|美元|美圆|欧元|日元|韩元|港元|港币|英镑|新加坡元|新台币|澳元|亿元|USD|HKD|JPY|EUR|"
            + "调整|重述|重列|追溯|更正|重新列报|未经审计|母公司|本公司|单体|个别|中期|半年|季度|IFRS",
            Pattern.CASE_INSENSITIVE);
    private static final Pattern UNIT = Pattern.compile(
            "(?:金额)?单位:?(?:均?为)?(?:人民币)?(?:百万元|万元|千元|元)(?:币种:人民币)?");
    private static final Pattern ANNUAL = Pattern.compile(
            "(20[0-9]{2})年(?:度|1[-至—–]12月|1月1日[-至—–](?:\\1年)?12月31日(?:止)?|12月31日止年度)");
    private static final Pattern ABSOLUTE = Pattern.compile(
            HEADING + "(20[0-9]{2})年度?(20[0-9]{2})年度?");
    private static final Pattern RELATIVE = Pattern.compile(
            HEADING + "(?:本期(金额|发生额|数)上(?:期|年同期)\\1|本年(金额|发生额|数)上年\\2)(?:附注编号)?");
    private static final Pattern ROW = Pattern.compile(
            "(?:一、|1[.]|其中:)?营业收入(.*)");
    private static final Pattern NOTE = Pattern.compile(
            "(?:附注)?(?:(?:" + CN + "[、.,]?)?\\(" + CN + "\\)[0-9]{0,3}|"
                    + CN + "[、.,](?:" + CN + "|[0-9]{1,3}[.]?)|"
                    + CN + "[、.,]?\\([0-9]{1,3}\\)|[0-9]{1,3})");
    private static final Pattern TOTAL = Pattern.compile("(?:一、)?营业总收入.*");
    private static final Pattern COVER = Pattern.compile(".{0,42}(20[0-9]{2})年?年度报告(?:全文)?");
    private static final Pattern PAGE = Pattern.compile("(?:第)?\\d{1,4}(?:页(?:/共\\d{1,4}页)?|/\\d{1,4})?");

    private RevenuePeriods() {}

    static Reading read(String text, int fiscal) {
        List<Heading.Line> lines = Layout.lines(text);
        Reading match = null;
        for (int i = 0; i < lines.size(); i++) {
            if (!TITLE.matcher(lines.get(i).text()).matches()) continue;
            var candidate = table(lines, i, fiscal);
            if (candidate == null) continue;
            if (match != null) return new Reading("multiple", new RevenueColumns.Result("repeated"));
            match = candidate;
        }
        return match != null ? match : new Reading("unresolved", new RevenueColumns.Result("row"));
    }

    private static Reading table(List<Heading.Line> lines, int start, int fiscal) {
        var title = lines.get(start);
        Heading.Line labels = null;
        boolean annual = false, relative = false, repeated = false, yuan = false, total = false;
        Integer scale = null;
        for (int i = start+1; i < Math.min(lines.size(), start+13); i++) {
            var line = lines.get(i);
            String s = line.text();
            if (line.page() > title.page()+1 || STOP.matcher(s).find() || s.length()>136) return null;
            if (ROW.matcher(s).matches()) {
                if (labels == null || scale == null || total != s.startsWith("其中:")
                        || relative && (!annual || line.page() != title.page())) return null;
                String[] cells = line.raw().split("\\s+");
                if (cells.length < 3 || cells.length > 7) return null;
                String prefix = String.join("", List.of(cells).subList(0, cells.length-2));
                var name = ROW.matcher(prefix);
                if (!name.matches()) return null;
                String note = name.group(1);
                if (!note.isEmpty() && (!labels.text().contains("注") || !NOTE.matcher(note).matches()))
                    return null;
                BigDecimal current, prior;
                try {
                    current = Layout.value(cells[cells.length-2]);
                    prior = Layout.value(cells[cells.length-1]);
                } catch (IllegalArgumentException badCell) {
                    return null;
                }
                if (current == null || prior == null) return null;
                var fact = new Layout.Fact(current.scaleByPowerOfTen(scale),
                        BigDecimal.ONE.scaleByPowerOfTen(scale-current.scale()),
                        line.page(), line.number(), title.page(), 2, scale);
                return new Reading(relative ? "relative" : repeated ? "repeated" : "years",
                        new RevenueColumns.Result("candidate", fact, title.number(), labels.number(),
                                labels.page(), yuan ? "CNY" : "unit_only", prior.scaleByPowerOfTen(scale),
                                BigDecimal.ONE.scaleByPowerOfTen(scale-prior.scale())));
            }
            if (TOTAL.matcher(s).matches()) {
                if (total || labels == null || s.contains("合计")) return null;
                total = true;
                continue;
            }
            var explicit = ABSOLUTE.matcher(s);
            if (explicit.matches()) {
                if (Integer.parseInt(explicit.group(1))!=fiscal || Integer.parseInt(explicit.group(2))!=fiscal-1)
                    return null;
                if (labels != null) {
                    if (relative || repeated || line.page()!=labels.page()+1 || !labels.text().equals(s))
                        return null;
                    repeated = true;
                }
                labels = line;
                continue;
            }
            if (RELATIVE.matcher(s).matches()) {
                if (labels!=null || !annual) return null;
                relative = true;
                labels = line;
                continue;
            }
            if (PAGE.matcher(s).matches() && (line.page()>title.page()
                    || i+1<lines.size() && line.page()!=lines.get(i+1).page())) continue;
            var running = COVER.matcher(s);
            if (line.page()>title.page() && running.matches() && Integer.parseInt(running.group(1))==fiscal)
                continue;
            if (labels != null) return null;
            var date = ANNUAL.matcher(s);
            if (date.find()) {
                if (annual || Integer.parseInt(date.group(1))!=fiscal) return null;
                annual = true;
                s = date.replaceFirst("");
                if (s.isEmpty()) continue;
            }
            s = s.replaceFirst("^(?:编制单位:)?[\\p{IsHan}A-Za-z()]{2,52}公司(?=(?:金额)?单位:|$)", "");
            if (s.isEmpty()) continue;
            if (s.startsWith("(") && s.endsWith(")"))
                s = s.substring(1,s.length()-1).replaceFirst("^除特别注明外,", "");
            if (!UNIT.matcher(s).matches()) return null;
            Integer unit = Heading.unit(s);
            if (unit == null || unit<0 || scale != null && !scale.equals(unit)) return null;
            scale = unit;
            yuan |= s.contains("人民币");
        }
        return null;
    }
}
