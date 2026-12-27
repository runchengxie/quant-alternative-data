package filings.cn;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;

class DiscussionTest {
    private static final String START = "第三节 管理层讨论与分析";
    private static final String END = "第四节 公司治理";
    private static final String BODY = "业务发展趋势和收入结构。".repeat(200);

    @Test void realPagesStartAfterContentsAndStopAtNextHeading() {
        String text = START + "\n" + END + "\f" + START + "\n" + BODY + "\f更多\f末段\n" + END
                + "、环境和社会\n后文\f";
        var section = Discussion.locate(text);
        assertEquals("candidate", section.status());
        assertEquals(2, section.start());
        assertEquals(4, section.end());
        assertEquals(BODY.length() + 4, section.characters());
        assertEquals(Discussion.grams(BODY + "更多末段"), section.grams());
    }

    @Test void rejectsMissingAmbiguousOrMixedBoundaries() {
        for (String text : new String[] {
                START + "\n" + BODY + "\f\f",
                START + "\n" + BODY + "\f\f第五节 公司治理\f",
                START + "\n" + BODY + "\f\f第四章 公司治理\f",
                START + "\n" + BODY + "\f" + START + "\n" + BODY + "\f\f" + END + "\f",
                START + "\f" + END + "\f",
                "管理层讨论与分析\n" + BODY + "\f\f公司治理\f",
                START + "\n" + BODY + "\f\f第四节 重要事项\f"
        }) assertNotEquals("candidate", Discussion.locate(text).status());
        assertEquals("length", Discussion.locate(START + "\n太短\f\f" + END + "\f").status());
        assertEquals("sparse", Discussion.locate(START + "\n" + "1".repeat(5000) + "\f\f" + END + "\f").status());
    }

    @Test void reportsAlternativeTemplatesWithoutMixingSections() {
        for (String a : new String[]{"第四节", "第四章", "第4节"}) {
            String b = a.replace("四", "五").replace("4", "5");
            var s = Discussion.locate(a + " 管理层讨论与分析\n" + BODY + "\f\f" + b + "公司治理\f");
            assertEquals("candidate", s.status());
            assertEquals("discussion", s.kind());
        }
        assertEquals("operations", Discussion.locate("第四节 经营情况讨论与分析\n" + BODY
                + "\f\f第五节 重要事项\f").kind());
    }

    @Test void treatsTrigramsAsSetsOfUnicodeCodePoints() {
        var a = Discussion.grams("甲乙丙甲乙丙");
        assertEquals(3, a.size());
        assertEquals(1, Discussion.grams("甲𠮷乙").size());
        var change = Discussion.diff(a, Discussion.grams("甲乙丙二"));
        assertEquals(1, change.shared());
        assertEquals(4, change.union());
        assertEquals(0.75, change.distance());
        assertEquals(0, Discussion.diff(a, a).distance());
    }
}
