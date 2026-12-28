package filings.rd;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.io.StringReader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import org.apache.commons.csv.CSVFormat;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class SalesAuditTest {
    @TempDir Path dir;

    private List<LagForecast.Example> simple(double scale) {
        return List.of(new LagForecast.Example(-.5, -.5, 0, .5, -scale),
                       new LagForecast.Example(.5, .5, 0, -.5, scale));
    }

    @Test void ridgeAgainstAnalyticSolutionEvenForRedundantColumns() {
        var one = LagForecast.fit(simple(.5), List.of(LagForecast.Example::sales));
        var two = LagForecast.fit(simple(.5), List.of(LagForecast.Example::sales, LagForecast.Example::current));
        assertEquals(.25/.251, one[0], 1e-12);
        for (var weight : two) assertEquals(.25/.501, weight, 1e-12);
    }

    @Test void omitTheInterveningCohortAndRequireAllEarlierCohorts() {
        var data = Map.of(2020, simple(.25), 2021, simple(-.4));
        assertEquals(LagForecast.Errors.EMPTY, LagForecast.compare(2021, data, simple(.3)));
        assertEquals(LagForecast.Errors.EMPTY, LagForecast.compare(2024, data, simple(.3)));
        var result = LagForecast.compare(2022, data, simple(.3));
        assertEquals(2, result.trainN());
        assertEquals(2020, result.trainEnd());
        assertEquals(.3-.5*.125/.251, result.sales(), 1e-12);
        assertEquals(result, LagForecast.compare(2022, Map.of(2020, simple(.25)), simple(.3)));
        assertEquals(4, LagForecast.compare(2023, data, simple(.3)).trainN());
    }

    private String run(int expected, String body) throws Exception {
        var output = new ByteArrayOutputStream();
        var input = Files.writeString(dir.resolve("synthetic.csv"), body);
        int status = SalesAudit.run(new String[]{"rd-sales",input.toString()}, new PrintStream(output),
                new PrintStream(new ByteArrayOutputStream()));
        assertEquals(expected, status);
        if (expected!=0) assertEquals(0, output.size());
        return output.toString();
    }

    @Test void compareBothScoresWhenAllResearchCostsAreProportionalToSales() throws Exception {
        var source = new StringBuilder("market,year,symbol,industry,rd,rd1,rd2,sales,sales1,sales2,next_sales,ps\n");
        for (var market : List.of("CN","US")) {
            for (int year = 2020; year <= 2024; year++) {
                for (int i = 1; i <= 41; i++) {
                    int s = 80+i;
                    source.append(market).append(',').append(year).append(",private").append(i).append(',')
                        .append(i<=6 ? "small" : "other").append(',').append(s).append(",70,50,")
                        .append(100*s).append(",7000,5000,").append(i<=2||i==41 ? "" : "10000")
                        .append(',').append(market.equals("US") ? "" : "3").append('\n');
                }
            }
        }
        var result = run(0, source.toString());
        assertFalse(result.contains("private"));
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true).get();
        try (var reader = format.parse(new StringReader(result))) {
            var rows = reader.getRecords();
            assertEquals(10, rows.size());
            for (var row : rows) {
                assertEquals("41", row.get("formed"));
                assertEquals("34", row.get("n"));
                assertEquals("8", row.get("high_overlap"));
                assertEquals("8", row.get("low_overlap"));
                assertEquals(1., Double.parseDouble(row.get("alignment")), 1e-12);
                assertEquals("", row.get("controlled"));
                assertEquals("", row.get("ps_controlled"));
                int year = Integer.parseInt(row.get("year"));
                if (year >= 2022) {
                    assertEquals(Integer.toString(34 * (year-2021)), row.get("train_n"));
                    assertEquals(Integer.toString(year-2), row.get("train_end"));
                    assertTrue(Double.parseDouble(row.get("mae_stock"))>=0);
                } else assertEquals("", row.get("mae_history"));
            }
        }
        run(2, source.toString().replace("7000", "1e-320"));
        run(2, source.toString().replace("CN,2020","JP,2020"));
    }
}
