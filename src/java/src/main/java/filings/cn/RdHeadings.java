package filings.cn;

import java.io.IOException;
import java.util.List;
import java.util.regex.Pattern;
import org.apache.commons.csv.CSVPrinter;

/** Reproduce the development rules on verified layouts. No source text leaves this reader. */
record RdHeadings(int characters, boolean investment, boolean expense, boolean progress,
                  int headingPage, int nearbyPage, int outlookPage) {
    static final List<String> HEADER = List.of("sha256", "layout_sha256", "characters",
            "investment", "expense", "progress", "heading_page", "nearby_page", "outlook_page");
    private static final String EXACT = "主要研发项目名称项目目的项目进展";
    private static final String NAME = "项目名称";
    private static final Pattern PURPOSE = Pattern.compile("项目目的|研发目的");

    // Python str.split() also treats control separators U+001C to U+001F as spaces.
    private static boolean space(int cp) {
        return Character.isWhitespace(cp) || Character.isSpaceChar(cp) || cp == 0x85;
    }

    private static boolean nearby(String page) {
        var matcher = PURPOSE.matcher(page);
        while (matcher.find()) {
            int start = matcher.start(), stop = matcher.end();
            for (int i = 0; i < 40 && start > 0; i++) start = page.offsetByCodePoints(start, -1);
            for (int i = 0; i < 40 && stop < page.length(); i++) stop = page.offsetByCodePoints(stop, 1);
            String window = page.substring(start, stop);
            if (window.contains("主要研发") && window.contains("拟达到")) return true;
        }
        return false;
    }

    private static boolean outlook(String page) {
        for (int pos = page.indexOf(NAME); pos >= 0; pos = page.indexOf(NAME, pos + NAME.length())) {
            int start = pos + NAME.length(), stop = start;
            for (int i = 0; i < 120 && stop < page.length(); i++) stop = page.offsetByCodePoints(stop, 1);
            String window = page.substring(start, stop);
            if (window.contains("技术水平") && window.contains("具体应用前景")
                    && (window.contains("进展") || window.contains("阶段性成果"))) return true;
        }
        return false;
    }

    static RdHeadings read(String text) {
        StringBuilder compact = new StringBuilder();
        int nearby = 0, outlook = 0, number = 0;
        // The original literal test removes page breaks. Both local rules keep them.
        String[] pages = text.split("\f", -1);
        int[] ends = new int[pages.length];
        for (String page : pages) {
            int begin = compact.length();
            page.codePoints().filter(cp -> !space(cp)).forEach(compact::appendCodePoint);
            ends[number++] = compact.length();
            String block = compact.substring(begin);
            if (nearby == 0 && nearby(block)) nearby = number;
            if (outlook == 0 && outlook(block)) outlook = number;
        }
        int start = compact.indexOf(EXACT), heading = 0;
        if (start >= 0) {
            while (ends[heading] <= start) heading++;
            heading++;
        }
        return new RdHeadings(compact.codePointCount(0, compact.length()),
                compact.indexOf("研发投入") >= 0, compact.indexOf("研发费用") >= 0,
                compact.indexOf("项目进展") >= 0, heading, nearby, outlook);
    }

    void print(CSVPrinter csv, String pdf, String layout) throws IOException {
        csv.printRecord(pdf, layout, characters, investment ? 1 : 0, expense ? 1 : 0, progress ? 1 : 0,
                headingPage, nearbyPage, outlookPage);
    }
}
