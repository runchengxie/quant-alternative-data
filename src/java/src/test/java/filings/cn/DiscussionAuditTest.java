package filings.cn;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.HashMap;
import java.util.Map;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVRecord;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class DiscussionAuditTest {
    @TempDir Path folder;
    String header = "code,year,id,sha256,status,layout_sha256,pages,processed_at\n";
    StringBuilder rows = new StringBuilder(header);
    String date = "2026-12-27T15:00:00+00:00";
    String fixture = "第三节管理层讨论与分析\n" + "甲乙丙丁戊己庚辛人民币".repeat(202) + "%s\f\f第四节公司治理\f";

    String add(String code, int year, int id, String text) throws Exception {
        String file = "%064x".formatted(id);
        if (text == null) rows.append("%s,%s,%s,%s,timeout,,0,%s\n".formatted(code,year,id,file,date));
        else {
            Files.writeString(folder.resolve(file + ".txt"), text);
            String hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8)));
            rows.append("%s,%s,%s,%s,ok,%s,3,%s\n".formatted(code, year, id, file, hash, date));
        }
        return file;
    }

    Map<String, CSVRecord> read() throws IOException {
        var bytes = new ByteArrayOutputStream();
        var input = Files.writeString(folder.resolve("input.csv"), rows);
        DiscussionAudit.verify(input, folder, new PrintStream(bytes));
        var result = new HashMap<String, CSVRecord>();
        try (var csv = CSVFormat.RFC4180.builder().setHeader().get().parse(new java.io.StringReader(bytes.toString()))) {
            for (var r : csv) result.put(r.get("id"), r);
        }
        return result;
    }

    @Test void preservesFailuresGapsAndVersions() throws Exception {
        add("000001", 2023, 3, fixture.formatted("2023"));
        add("000001", 2022, 1, fixture.formatted("2022"));
        add("000001", 2022, 2, fixture.formatted("2023"));
        add("000001", 2024, 4, fixture.formatted("2024"));
        add("000002", 2025, 5, fixture.formatted("2024"));
        add("000003", 2020, 6, fixture.formatted("2020"));
        add("000003", 2022, 7, fixture.formatted("2022"));
        add("000003", 2023, 8, null);
        add("000003", 2024, 9, fixture.formatted("2024"));
        var result = read();
        assertEquals(9, result.size());
        assertEquals("multiple_current", result.get("1").get("pair_status"));
        assertEquals("multiple_prior", result.get("3").get("pair_status"));
        assertTrue(result.get("3").get("prior_id").isEmpty());
        assertEquals("3", result.get("4").get("prior_id"));
        assertEquals("0.0", result.get("4").get("masked_distance"));
        assertTrue(Double.parseDouble(result.get("4").get("distance")) > 0);
        for (var key : new String[]{"5","7"}) assertEquals("no_prior_year", result.get(key).get("pair_status"));
        assertEquals("timeout", result.get("8").get("status"));
        assertEquals("prior_missing", result.get("9").get("pair_status"));
        assertEquals("", result.get("9").get("distance"));
    }

    @Test void doesNotBridgeDifferentTemplates() throws Exception {
        add("000002", 2020, 1, "第四节经营情况讨论与分析\n" + "研发活动".repeat(600) + "\f\f第五节重要事项\f");
        add("000002", 2021, 2, fixture.formatted("2021"));
        assertEquals("different_section", read().get("2").get("pair_status"));
    }

    @Test void detectsAlteredInputs() throws Exception {
        String file = add("000001", 2023, 1, fixture.formatted("2023"));
        Files.writeString(folder.resolve(file + ".txt"), "changed");
        assertThrows(IllegalArgumentException.class, this::read);
        Files.writeString(folder.resolve(file + ".txt"), fixture.formatted("2023"));
        rows.append(rows.substring(header.length()));
        assertThrows(IllegalArgumentException.class, this::read);
    }
}
