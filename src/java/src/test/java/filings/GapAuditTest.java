package filings;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class GapAuditTest {
    @TempDir Path dir;
    private final ByteArrayOutputStream bytes = new ByteArrayOutputStream();

    int check(String rows) throws Exception {
        StringBuilder registry = new StringBuilder("code,year,url,sha256\n");
        for (int year = 2021; year <= 2024; year++) {
            registry.append("000001,").append(year)
                .append(",https://static.cninfo.com.cn/finalpage/2025-01-01/")
                .append(year).append(".PDF,").append("a".repeat(64)).append("\n");
        }
        var file = Files.writeString(dir.resolve("held.csv"), registry);
        var plan = Files.writeString(dir.resolve("plan.csv"), "code,year,id\n" + rows);
        bytes.reset();
        return Audit.run(new String[]{"cn-gaps", file.toString(), plan.toString()},
                new PrintStream(bytes), System.err);
    }

    @Test void keepsVersionsSeparateAndIgnoresFutureYears() throws Exception {
        assertEquals(0, check("000002,2025,6\n000001,2025,5\n000001,2023,2023\n000001,2023,7\n"));
        var lines = bytes.toString().lines().toList();
        assertEquals("000001,2025,5,missing,4", lines.get(1));
        assertTrue(lines.contains("000001,2023,2023,held,2"));
        assertTrue(lines.contains("000001,2023,7,other_version,2"));
        assertTrue(lines.contains("000002,2025,6,missing,0"));
    }

    @Test void rejectsConflictsAndPartialOutput() throws Exception {
        for (String bad : new String[]{"000003,2025,2023", "000001,2025,5", "000001,2025,=1",
                "1,2025,3", "000001,2025,6,outcome", "000001,year,6"}) {
            assertNotEquals(0, check("000001,2025,5\n" + bad + "\n"));
            assertEquals(0, bytes.size());
        }
    }
}
