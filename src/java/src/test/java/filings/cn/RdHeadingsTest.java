package filings.cn;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;

class RdHeadingsTest {
    @Test
    void physicalPageNumbersAndPilotWhitespace() {
        var r = RdHeadings.read("\f 研发\u00a0费用 主要研发项目名\u3000称\f项\u0085目目的项目进展 拟达到\f");
        assertEquals(2, r.headingPage());
        assertEquals(0, r.nearbyPage());
        assertTrue(r.progress());
        assertTrue(r.expense());
        assertFalse(r.investment());
        assertEquals(0, RdHeadings.read("\n\f\u001c\f").characters());
    }

    @Test
    void exactRadiusInCodePointsOnEitherSide() {
        String prefix = "主要研发" + "𠮷".repeat(36);
        String suffix = "字".repeat(37) + "拟达到";
        assertEquals(2, RdHeadings.read("\f" + prefix + "研发目的" + suffix + "\f").nearbyPage());
        assertEquals(0, RdHeadings.read(prefix + "多项目目的" + suffix + "\f").nearbyPage());
        assertEquals(0, RdHeadings.read(prefix + "项目目的多" + suffix + "\f").nearbyPage());
        assertEquals(0, RdHeadings.read("投资项目进展和拟达到的目标").nearbyPage());
    }

    @Test
    void outlookNeedsAllComponentsWithinTheSameWindow() {
        String name = "项 目 名 称", fields = "阶段性成果技术水平具体应用前景";
        String prefix = name + "𠮷".repeat(120 - fields.length());
        assertEquals(1, RdHeadings.read(prefix + fields).outlookPage());
        assertEquals(0, RdHeadings.read(prefix + "余" + fields).outlookPage());
        assertEquals(0, RdHeadings.read(name + "技术水平 具体应用前景").outlookPage());
        assertEquals(0, RdHeadings.read(name + "\f" + fields).outlookPage());
        String line = name + "技术水平 进展 具体应用前景";
        assertEquals(2, RdHeadings.read(name + "\f" + line + "\f" + line).outlookPage());
    }
}
