package filings.cn;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;

class StatementAuditTest {
    @TempDir Path folder;
    private static final String HEADER = "code,year,group,sha256,layout_sha256,pages\n";
    private static final String ID = "a".repeat(64);
    private static final String PAGE = "合并利润表\n单位：元\n项目 2024年度 2023年度\n营业收入  2,123.60  2,038.50\f";
    private final ByteArrayOutputStream bytes = new ByteArrayOutputStream();
    private final ByteArrayOutputStream errors = new ByteArrayOutputStream();

    private String fixture(byte[] payload) throws Exception {
        Files.write(folder.resolve(ID + ".txt"), payload);
        String hash =
                HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(payload));
        return "000123,2024,income," + ID + "," + hash + ",1\n";
    }

    private int run(String csv) throws IOException {
        Path manifest = Files.writeString(folder.resolve("source.csv"), csv);
        bytes.reset();
        errors.reset();
        return StatementAudit.run(
                new String[] {"cn-statements", manifest.toString(), folder.toString()},
                new PrintStream(bytes),
                new PrintStream(errors));
    }

    @Test
    void researchHeadingsNeedTheirOwnGroupAndVerifiedBytes() throws Exception {
        String pages = "研发费用 研发投入 主要研发项目名称 项目目的 项目进展 拟达到\f";
        String row = fixture(pages.getBytes(StandardCharsets.UTF_8));
        Path file = folder.resolve("study.csv");
        String[] args = {"cn-statements", file.toString(), folder.toString(), "--rd-headings"};
        Files.writeString(file, HEADER + row.replace(",income,", ",rd,"));
        assertEquals(0, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        String result = bytes.toString(StandardCharsets.UTF_8).strip();
        assertTrue(result.endsWith("," + pages.replaceAll("\\s", "").length() + ",1,1,1,1,1,0"), result);
        bytes.reset();
        Files.writeString(folder.resolve(ID + ".txt"), "研发投入\f");
        assertEquals(1, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        Files.writeString(file, HEADER + fixture(pages.getBytes(StandardCharsets.UTF_8)));
        assertEquals(1, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        assertEquals(1, run(HEADER + row.replace(",income,", ",rd,")));
    }

    @Test
    void businessRowsStayAlignedWithReceiptsAndNoFallbackNumbersLeak() throws Exception {
        var content = BusinessNoteTest.GROUP.replace("2024年度", "2023年度")
                .replace("2025年度", "2024年度") + "\f";
        String csv = HEADER + fixture(content.getBytes(StandardCharsets.UTF_8)).replace(",1\n", ",3\n");
        var path = Files.writeString(folder.resolve("note.csv"), csv);
        String[] args = {"cn-statements", path.toString(), folder.toString(), "--business-note"};
        assertEquals(0, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        var output = bytes.toString(StandardCharsets.UTF_8).lines().toList();
        assertEquals(2, output.size());
        assertEquals(28, output.get(0).split(",", -1).length);
        assertEquals("candidate", output.get(1).split(",", -1)[2]);
        assertTrue(output.get(1).endsWith(",1000.00,840.00,1400.00,1306.00"));
        bytes.reset();
        Files.writeString(path, HEADER + fixture(PAGE.getBytes(StandardCharsets.UTF_8)));
        assertEquals(0, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        var missing = bytes.toString(StandardCharsets.UTF_8).lines().toList().get(1).split(",", -1);
        assertEquals(28, missing.length);
        for (int i = 3; i < missing.length; i++) assertEquals("", missing[i]);
    }

    @Test
    void revenueReviewKeepsOneRowPerReceiptEvenWithoutATotal() throws Exception {
        var source = Files.writeString(folder.resolve("source.csv"),
                HEADER + fixture(PAGE.getBytes(StandardCharsets.UTF_8)));
        var args = new String[] {"cn-statements", source.toString(), folder.toString(),
                "--revenue-parts"};
        assertEquals(0, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        var csv = bytes.toString(StandardCharsets.UTF_8).lines().toList();
        assertEquals(2, csv.size());
        assertEquals(12, csv.get(1).split(",", -1).length);
        assertTrue(csv.get(1).endsWith(",no_total,,,,,,,,,"));
        Files.writeString(folder.resolve(ID + ".txt"), "changed");
        assertEquals(1, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        args[3] = "--unknown";
        assertEquals(2, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
    }

    @Test
    void continuationOptionLeavesTheFirstAuditAlone() throws Exception {
        var text = PAGE.replace("项目", "79\n\f例示公司2024年年度报告\n项目");
        var csv = HEADER + fixture(text.getBytes(StandardCharsets.UTF_8)).replace(",1\n", ",2\n");
        var manifest = Files.writeString(folder.resolve("adjacent.csv"), csv);
        String[] args = {"cn-statements", manifest.toString(), folder.toString(), "--revenue-columns"};
        assertEquals(0, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        var rows = bytes.toString(StandardCharsets.UTF_8).lines().toList();
        assertEquals("split_page", rows.get(1).split(",", -1)[2]);
        assertEquals(13, rows.get(0).split(",").length);
        bytes.reset();
        args[3] = "--revenue-continuations";
        assertEquals(0, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        rows = bytes.toString(StandardCharsets.UTF_8).lines().toList();
        assertTrue(rows.get(0).endsWith(",title_page,years_page"));
        assertEquals(15, rows.get(1).split(",", -1).length);
        assertTrue(rows.get(1).endsWith(",candidate,2,3,1,2,0,unit_only,2123.60,0.01,2038.50,0.01,1,2"));
    }

    @Test
    void revenueColumnsShowBothAmountsOrAnExplicitReason() throws Exception {
        var csv = HEADER + fixture(PAGE.getBytes(StandardCharsets.UTF_8));
        var manifest = Files.writeString(folder.resolve("pair.csv"), csv);
        String[] args = {"cn-statements", manifest.toString(), folder.toString(), "--revenue-columns"};
        assertEquals(0, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        var rows = bytes.toString(StandardCharsets.UTF_8).lines().toList();
        assertEquals(2, rows.size());
        assertTrue(rows.get(1).endsWith(",candidate,1,4,1,3,0,unit_only,2123.60,0.01,2038.50,0.01"));
        bytes.reset();
        Files.writeString(manifest, HEADER + fixture(PAGE.replace("2,038.50", "—").getBytes(StandardCharsets.UTF_8)));
        assertEquals(0, StatementAudit.run(args, new PrintStream(bytes), new PrintStream(errors)));
        rows = bytes.toString(StandardCharsets.UTF_8).lines().toList();
        assertEquals(2, rows.size());
        assertEquals("prior_missing", rows.get(1).split(",", -1)[2]);
        assertEquals(rows.get(0).split(",", -1).length, rows.get(1).split(",", -1).length);
    }

    @Test
    void returnsCompleteOrderedRowsWithSourceCoordinates() throws Exception {
        assertEquals(0, run(HEADER + fixture(PAGE.getBytes(StandardCharsets.UTF_8))));
        var rows = bytes.toString(StandardCharsets.UTF_8).lines().toList();
        assertEquals(8, rows.size());
        for (int i = 1; i < rows.size(); i++) {
            String[] row = rows.get(i).split(",", -1);
            assertEquals(11, row.length);
            assertEquals(ID, row[0]);
            assertEquals(Layout.Field.values()[i - 1].name(), row[2]);
            if (i > 1) for (int j = 4; j < row.length; j++) assertEquals("", row[j]);
        }
        assertTrue(rows.get(1).endsWith(",revenue,candidate,1,4,1,2,0,2123.60,0.01"));
        assertTrue(rows.get(2).endsWith(",net_profit,row,,,,,,,"));
        assertTrue(rows.get(4).endsWith(",total_assets,no_heading,,,,,,,"));
    }

    @Test
    void rejectsDuplicateReceiptsAndChangedSourceLayouts() throws Exception {
        String row = fixture(PAGE.getBytes(StandardCharsets.UTF_8));
        for (String bad :
                new String[] {
                    HEADER,
                    HEADER + row + row,
                    HEADER + row + row.replace(ID, "b".repeat(64)),
                    HEADER + row + row.replace("000123", "000124"),
                    HEADER + row.replace(ID, "../file"),
                    HEADER + row.replace("income", "invalid"),
                    HEADER + row.replace(",1\n", ",2\n"),
                    HEADER + row.replace(",1\n", ",+1\n"),
                    HEADER + row.replace("000123", "123"),
                    HEADER + row.replace("2024", "2024,2024"),
                    HEADER.replace("group", "code") + row
                }) {
            assertEquals(1, run(bad));
            assertTrue(errors.toString().contains("discard partial output"));
        }
        Files.writeString(folder.resolve(ID + ".txt"), "different\f");
        assertEquals(1, run(HEADER + row));
    }

    @Test
    void rejectsBadEncodingBadPageBoundariesAndLinks() throws Exception {
        assertEquals(1, run(HEADER + fixture(new byte[] {(byte) 0x80, 12})));
        assertEquals(1, run(HEADER + fixture("page".getBytes(StandardCharsets.UTF_8))));
        String valid = HEADER + fixture(PAGE.getBytes(StandardCharsets.UTF_8));
        Path source = folder.resolve(ID + ".txt");
        Files.createSymbolicLink(source, Files.move(source, folder.resolve("other.txt")));
        assertEquals(1, run(valid));
    }

    @Test
    void emptyPageRetainsAllAbsencesAndHelpDoesNotRequireInputs() throws Exception {
        assertEquals(0, run(HEADER + fixture(new byte[] {12})));
        assertEquals(7, bytes.toString().lines().filter(s -> s.contains(",empty_text,")).count());
        assertEquals(
                0,
                StatementAudit.run(
                        new String[] {"cn-statements", "--help"},
                        new PrintStream(bytes),
                        new PrintStream(errors)));
        assertEquals(
                2,
                StatementAudit.run(
                        new String[] {"cn-statements"},
                        new PrintStream(bytes),
                        new PrintStream(errors)));
    }
}
