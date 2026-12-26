package filings.cn;

import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.regex.Pattern;

/** Identify a consolidated annual table before looking at any amounts. */
record Heading(
        Statement statement, int page, int columns, int scale, boolean notes, String problem) {
    enum Statement {
        BALANCE,
        INCOME,
        CASHFLOW
    }

    record Line(int page, int number, int indent, String raw, String text) {}

    private static final String NAME = "(资产负债表|利润表|损益表|现金流量表)";
    private static final String PREFIX =
            "(?:[（(]?[一二三四五六七八九十0-9]{1,3}[）)、.]|.{2,23}有限公司)?"
                    + "(?:(?:19|20)[0-9]{2}年(?:12月31日(?:止年度)?|度)?)?";
    private static final Pattern GROUP =
            Pattern.compile(
                    "^"
                            + PREFIX
                            + "合并(?:[和及与](?:母公司|公司|银行|本行|本公司|本银行))?"
                            + NAME
                            + "(?:[和及与](?:母公司|公司|银行)?\\1)?(?:[（(]续[)）]|[-—]?续)?$");
    private static final Pattern STOP =
            Pattern.compile(
                    "^"
                            + PREFIX
                            + "(?:(?:母公司|公司|本行|银行|本公司)?"
                            + NAME
                            + "(?:[（(](?:续|未经审计)[)）])?"
                            + "|.{0,14}(?:财务报表附注|股东权益变动表|所有者权益变动表)|.{0,10}财务报表项目注释)$");
    private static final Pattern UNIT =
            Pattern.compile(
                    "(?:单位[:：]?(?:均?为)?(?:人民币)?|人民币|\\(人民币\\)|金额以)(百万元|万元|千元|元)|(百万元|万元|千元|元)人民币");
    private static final Pattern UNSUPPORTED =
            Pattern.compile(
                    "美元|港元|港币|欧元|日元|外币|美金|人民币亿元|亿元|USD|HKD|IFRS|国际财务报告准则"
                            + "|半年|中期|季度|截至.{0,8}[369]月|年1[-至—–~～](?:[1-9]|1[01])月"
                            + "|年(?:0?[1-9]|1[01])月|年12月(?:[12]?\\d|30)日");
    private static final Pattern YEAR = Pattern.compile("((?:19|20)\\d{2})年");
    private static final Pattern PERIOD =
            Pattern.compile(
                    "(?:本期|本年|本年度|本报告期)(?:金额|发生额|数)?(?:上期|上年|上年度|上年同期)|"
                            + "(?:期末余额|年末余额|期末数|年末数)(?:期初余额|年初余额|期初数|年初数|上年年末余额|上期期末余额)");
    private static final Pattern HEADER =
            Pattern.compile(
                    "^(?:项目|科目|[一二三四五六七八九十]{1,3}|附注|附注[一二三四五六七八九十、0-9]+|项目附注[一二三四五六七八九十、0-9]*|资产|负债|(?:资产|负债(?:[和及]股东权益)?)附注[一二三四五六七八九十、0-9]*)?"
                        + "(?:(?:19|20)\\d{2}年(?:度|12月31日|1[-至—–~～]12月)?){2,4}$");
    private static final Pattern SCOPE = Pattern.compile("本集团|集团|合并|母公司|本公司|本银行|本行|公司|银行");
    private static final Pattern NAMED_BANK = Pattern.compile("^([\\p{IsHan}]{1,12}银行)集团\\1$");
    private static final Pattern SCALES = Pattern.compile("^(百万元|万元|千元|元)\\1$");
    private static final Pattern NUMBER = Pattern.compile("\\d,\\d{3}|\\d\\.\\d{2}\\b");

    static Statement title(String s) {
        if (s.length() > 56 || !s.contains("表") || !s.contains("合并")) return null;
        var m = GROUP.matcher(s);
        if (!m.matches()) return null;
        return switch (m.group(1)) {
            case "资产负债表" -> Statement.BALANCE;
            case "利润表", "损益表" -> Statement.INCOME;
            default -> Statement.CASHFLOW;
        };
    }

    static boolean stops(String s) {
        return s.length() <= 58
                && s.contains("表")
                && (STOP.matcher(s).matches()
                        || s.matches(".*(?:母公司|单体|个别)(?:利润表|损益表|现金流量表|资产负债表).*")
                        || s.endsWith("财务报表附注")
                        || s.startsWith("母公司财务报表主要项目"));
    }

    private static int scale(String name) {
        return switch (name) {
            case "元" -> 0;
            case "千元" -> 3;
            case "万元" -> 4;
            case "百万元" -> 6;
            default -> throw new IllegalArgumentException("Unsupported reporting unit");
        };
    }

    static Integer unit(String text) {
        var units = UNIT.matcher(text);
        Integer scale = null;
        while (units.find()) {
            int found = scale(units.group(1) != null ? units.group(1) : units.group(2));
            if (scale != null && scale != found) return -1;
            scale = found;
        }
        return scale;
    }

    private static String scopes(String text) {
        if (text.length() > 60
                || text.contains("编制")
                || text.contains("有限公司")
                || text.contains("报表")) return "";
        if (NAMED_BANK.matcher(text).matches()) return "GP";
        var m = SCOPE.matcher(text);
        var pattern = new StringBuilder();
        while (m.find())
            pattern.append(m.group().equals("合并") || m.group().endsWith("集团") ? 'G' : 'P');
        return pattern.toString();
    }

    static boolean unsupported(String text) {
        return UNSUPPORTED.matcher(text).find();
    }

    // A restated comparator may be printed one line higher, at the far right.
    // Require the prior-year heading, current-year heading and restatement flag together.
    private static boolean staggered(List<Line> lines, int k, int year) {
        if (k + 2 >= lines.size()) return false;
        Line prior = lines.get(k), current = lines.get(k + 1), flag = lines.get(k + 2);
        if (prior.page() != flag.page()
                || !prior.text().equals((year - 1) + "年度")
                || !current.text().matches("项目(?:附注[一二三四五六七八九十]*)?" + year + "年度")
                || !flag.text().matches("\\([经已]重述\\)")) return false;
        int left = current.indent() + current.raw().indexOf(Integer.toString(year));
        return left + 10 <= prior.indent() && Math.abs(prior.indent() - flag.indent()) <= 3;
    }

    private enum Issue {
        PERIOD,
        UNIT,
        COLUMNS
    }

    static Heading read(List<Line> lines, int i, int year, Statement table) {
        Line title = lines.get(i);
        int page = title.page();
        var issues = EnumSet.noneOf(Issue.class);
        boolean dual = title.text().matches(".*合并.*[及和与].*");
        var titleYear = YEAR.matcher(title.text());
        if (titleYear.find() && Integer.parseInt(titleYear.group(1)) != year)
            issues.add(Issue.PERIOD);
        Integer scale = null;
        if (i > 0 && lines.get(i - 1).page() == page) {
            String previous = lines.get(i - 1).text();
            if (previous.length() < 70 && !NUMBER.matcher(previous).find()) {
                if (previous.contains("金额单位") || previous.matches(".*人民币[百千万]*元.*")) {
                    scale = unit(previous);
                    if (scale != null && scale < 0) issues.add(Issue.UNIT);
                }
                if (unsupported(previous)) issues.add(Issue.PERIOD);
            }
        }
        boolean notes = false;
        int width = 0;
        String scopes = "";
        boolean currentTitle = title.text().contains(year + "年");
        int relative = 0;
        for (int k = i + 1; k < Math.min(i + 13, lines.size()); k++) {
            var line = lines.get(k);
            String s = line.text();
            if (line.page() > page + 1
                    || stops(s)
                    || title(s) != null
                    || NUMBER.matcher(s).find()
                    || Layout.rowKind(s) != null) break;
            boolean opening =
                    table == Statement.BALANCE && s.endsWith(year + "年12月31日" + year + "年1月1日");
            if (opening) {
                if (width != 0 && width != 2) issues.add(Issue.COLUMNS);
                width = 2;
            } else if (unsupported(s)) issues.add(Issue.PERIOD);
            if (s.contains("附注")) notes = true;
            Integer here = unit(s);
            var repeatedScale = SCALES.matcher(s);
            if (repeatedScale.matches()
                    && lines.get(k - 1).text().equals("人民币人民币")
                    && lines.get(k - 1).page() == line.page()) here = scale(repeatedScale.group(1));
            if (here != null) {
                if (here < 0 || scale != null && !scale.equals(here)) issues.add(Issue.UNIT);
                scale = here;
            }
            if (staggered(lines, k, year)) {
                if (width != 0 || relative != 0) issues.add(Issue.COLUMNS);
                width = 2;
            } else if (HEADER.matcher(UNIT.matcher(s).replaceAll("")).matches()) {
                var numbers = new ArrayList<Integer>();
                var m = YEAR.matcher(s);
                while (m.find()) numbers.add(Integer.parseInt(m.group(1)));
                int old = width;
                if (numbers.equals(List.of(year, year - 1))) width = 2;
                else if (numbers.equals(List.of(year, year - 1, year, year - 1))) width = 4;
                else if (numbers.equals(List.of(year, year, year - 1, year - 1))) width = -4;
                else issues.add(Issue.PERIOD);
                if (old != 0 && old != width) issues.add(Issue.COLUMNS);
            } else if (s.contains(year + "年")) currentTitle = true;
            if (PERIOD.matcher(s).find()) {
                int count = (int) PERIOD.matcher(s).results().count();
                if (count > 2 || relative != 0 && relative != 2 * count) issues.add(Issue.COLUMNS);
                relative = 2 * count;
            }
            String scope = scopes(s);
            if (scope.equals("P") && s.matches("(?:附注[一二三四五六七八九十]*)?(?:母公司|公司|本公司|本行|本银行|银行)"))
                issues.add(Issue.COLUMNS);
            if (scope.length() >= 2) {
                if (!scopes.isEmpty() && !scopes.equals(scope)) issues.add(Issue.COLUMNS);
                scopes = scope;
            }
        }
        if (width == 0 && currentTitle) width = relative;
        if (relative != 0 && width != 0 && Math.abs(width) != relative) issues.add(Issue.COLUMNS);
        if (!dual && width == 2 && scopes.equals("GG")) scopes = "";
        if (width == 0) issues.add(Issue.PERIOD);
        if (dual || !scopes.isEmpty() || Math.abs(width) == 4) {
            // Group-first by year (GP GP) or year-first within scope (GG PP).
            boolean proven =
                    width == 4 && (scopes.equals("GP") || scopes.equals("GGPP"))
                            || (width == -4 || width == 2) && scopes.equals("GPGP");
            if (!proven) issues.add(Issue.COLUMNS);
            width = 4;
        }
        if (scale == null) issues.add(Issue.UNIT);
        String problem =
                issues.isEmpty()
                        ? ""
                        : switch (issues.iterator().next()) {
                            case PERIOD -> "period";
                            case UNIT -> "unit";
                            case COLUMNS -> "columns";
                        };
        return new Heading(table, page, Math.abs(width), scale == null ? 0 : scale, notes, problem);
    }
}
