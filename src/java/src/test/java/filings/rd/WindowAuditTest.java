package filings.rd;

import static org.junit.jupiter.api.Assertions.*;
import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.stream.IntStream;
import org.apache.commons.csv.CSVFormat;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class WindowAuditTest {
    @TempDir Path folder;

    @Test void averageRanksHandleTiesAndNegativeZero() {
        assertArrayEquals(new double[]{3.5, 1.5, 3.5, 1.5, 5},
                Ranks.midranks(new double[]{1, -0., 1, 0., 8}));
        assertThrows(IllegalArgumentException.class, () -> Ranks.midranks(new double[]{Double.NaN}));
    }

    @Test void projectionWithTwoControlsAndWithOneRedundantControl() {
        double[] x = {-1, -1, 1, 1}, z = {0, 2, -2, 0}, y = {-2, 0, -2, 4};
        assertArrayEquals(new double[]{1, -1, -1, 1}, Ranks.residual(y, x, z), 1e-12);
        assertArrayEquals(Ranks.residual(y, x), Ranks.residual(y, x, x), 1e-12);
        assertArrayEquals(Ranks.residual(y, z), Ranks.residual(y, new double[4], z), 1e-12);
    }

    @Test void membershipIsFixedBeforeRemovingMissingOutcomes() {
        var sample = IntStream.range(0, 30)
            .mapToObj(i -> new Observation("x"+i, i<4?"small":"others", 0, i, i, 0,
                    i==29?null:(double)i, null, 1)).toList();
        assertEquals(26, WindowAudit.eligible(sample).size());
        var split = WindowAudit.split(sample, IntStream.range(0, 30).asDoubleStream().toArray());
        assertEquals(new WindowAudit.Split(6, 2.5, 26., 0, 1), split);
        assertNull(WindowAudit.split(sample, new double[30]).size());
    }

    private String input() {
        var text = new StringBuilder("market,year,symbol,industry,rd,rd1,rd2,sales,sales1,sales2,next_sales,ps\n");
        for (var m : List.of("CN", "US")) {
            for (int year = 2020; year <= 2024; year++) {
                for (int i = 0; i < 31; i++) {
                    text.append(m).append(',').append(year).append(",firm").append(i)
                        .append(",peer,0,").append(i).append(",0,100,100,100,")
                        .append(i == 30 ? "" : Integer.toString(100+i)).append(',')
                        .append(m.equals("CN") ? Integer.toString(i+1) : "").append('\n');
                }
            }
        }
        return text.toString();
    }

    private int run(String text, ByteArrayOutputStream output) throws Exception {
        var file = Files.writeString(folder.resolve("sample.csv"), text);
        return WindowAudit.run(new String[]{"rd-window", file.toString()},
                new PrintStream(output), new PrintStream(new ByteArrayOutputStream()));
    }

    @Test void publishesOnlyTheTenDiagnostics() throws Exception {
        var output = new ByteArrayOutputStream();
        assertEquals(0, run(input(), output));
        assertFalse(output.toString().contains("firm"));
        var csv = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true).get();
        try (var reader = csv.parse(new java.io.StringReader(output.toString()))) {
            var reports = reader.getRecords();
            assertEquals(10, reports.size());
            for (var report : reports) {
                assertEquals("31", report.get("formed"));
                assertEquals("30", report.get("n"));
                assertEquals("", report.get("single"));
                assertEquals("1", report.get("high_missing"));
                assertEquals(.27, Double.parseDouble(report.get("high")), 1e-12);
                for (var field : List.of("raw","industry","current","own","trend")) {
                    assertEquals(1., Double.parseDouble(report.get(field)), 1e-12);
                }
                if (report.get("market").equals("US")) assertEquals("", report.get("ps_current"));
                else assertEquals(1., Double.parseDouble(report.get("ps_current")), 1e-12);
            }
        }
    }

    @Test void rejectsMissingYearsDuplicateKeysAndInconsistentFinancialInputs() throws Exception {
        String input = input();
        for (String bad : List.of(input.replaceAll("(?m)^US,2024,.*\\n", ""),
                input.replaceFirst("firm0", "firm1"), input.replaceFirst("2020", "2027"),
                input.replaceFirst(",100,100,100,", ",0,100,100,"),
                input.replaceFirst(",peer,0,", ",peer,-1,"),
                input.replaceFirst(",peer,0,", ",peer,Infinity,"),
                input.replaceFirst(",100,1\\n", ",100,\n"),
                input.replaceFirst("market,year", "market,market"))) {
            assertEquals(2, run(bad, new ByteArrayOutputStream()));
        }
    }
}
