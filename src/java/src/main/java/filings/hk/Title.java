package filings.hk;

import java.text.Normalizer;
import java.util.Arrays;
import java.util.Locale;
import java.util.regex.Pattern;

/** Screen the document label separately from issuer identifiers and the exchange category. */
final class Title {
    private static final Pattern CODE = Pattern.compile("\\(([0-9]{5}(?:[,、/][0-9]{5}){0,15})\\)");
    private static final Pattern SIZE = Pattern.compile(
        "\\([0-9,.]+[kmg]?b(?:,pdf)?\\)|[0-9][0-9,.]*[kmg]b\\b");
    private static final Pattern EXCLUDE = Pattern.compile(
        "修改|更改|更正|勘[誤误]|[補补]充|澄清|延[遲迟]|通函|通知|通告|公告|取消|修[訂订正]|重列|中期|半年|季度|摘要|年[報报]表"
        + "|addendum|notice|supplement|interim|halfyear|letter|quarter|deferr|correction|clarif|dispatch|revise|amend|cancel|summary");
    private static final Pattern ANNUAL = Pattern.compile("annualreport|年度[報报]告|年[報报]");
    private static final Pattern PART = Pattern.compile(
        "第.+[冊册卷部]|分[册冊]|part[0-9ivx]|(?:年度[報报]告|年[報报])\\(?(?:[0-9]{1,2}(?![0-9])|[一二三四五上中下]\\))");
    private static final Pattern CHINESE = Pattern.compile("二[零〇○o][一二][零〇○o一二三四五六七八九]");
    private static final Pattern YEAR = Pattern.compile(
        "(?<![0-9])((?:19|20)[0-9]{2})(?:[/╱–—至-]((?:19|20)?[0-9]{2}))?(?![0-9])");

    private Title() {}

    private static String digits(String input) {
        var result = new StringBuilder();
        for (char c : input.toCharArray()) {
            int index = "零一二三四五六七八九".indexOf(c);
            result.append(Math.max(0, index)); // 〇, ○ and O are also zero inside a four-digit year.
        }
        return result.toString();
    }

    static String status(String code, int closingYear, String raw) {
        String label = Normalizer.normalize(raw, Normalizer.Form.NFKC)
                .toLowerCase(Locale.ROOT).replaceAll("[\\p{Z}\\s]+", "");
        int category = label.indexOf('[');
        var codes = CODE.matcher(category < 0 ? label : label.substring(0, category));
        if (!codes.find() || !Arrays.asList(codes.group(1).split("[,、/]")).contains(code)
                || codes.find()) return "ticker";
        if (EXCLUDE.matcher(label).find()) return "warning";
        String caption = SIZE.matcher(label.substring(label.lastIndexOf(']') + 1)).replaceAll("");
        if (!ANNUAL.matcher(caption).find() || PART.matcher(caption).find()) return "title";
        caption = CHINESE.matcher(caption).replaceAll(m -> digits(m.group()));
        var years = YEAR.matcher(caption);
        int selected = 0;
        while (years.find()) {
            int year = Integer.parseInt(years.group(1));
            String second = years.group(2);
            if (second != null) {
                int expected = year + 1;
                if (Integer.parseInt(second) != (second.length() == 2 ? expected % 100 : expected)) return "year";
                year = expected;
            }
            if (selected != 0 && selected != year) return "year";
            selected = year;
        }
        if (selected == 0) return "year";
        return selected == closingYear ? "candidate" : "other_year";
    }
}
