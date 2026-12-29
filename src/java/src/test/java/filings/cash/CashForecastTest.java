package filings.cash;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.stream.Collectors;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVRecord;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class CashForecastTest {
    @TempDir Path folder;
    static final String HEADER = "market,year,symbol,industry,shared,stage,published,ocf,profit,assets,inventory,receivables,payables,next_date,next_ocf,next_assets,three_month,twelve_month\n";
    private final ByteArrayOutputStream output = new ByteArrayOutputStream();

    // One incomplete sector, one with too few outcomes, one forecastable sector.
    private StringBuilder inputs() {
        var result = new StringBuilder(HEADER);
        for (int year = 2016; year <= 2024; year++) {
            for (int i = 1; i <= 41; i++) {
                int group = i < 5 ? 1 : i < 10 ? 2 : 3;
                String prefix = "US,"+year+",%010d,0%d,%d,reported,%d-03-31,".formatted(i,group,i==11?1:0,year+1);
                result.append(prefix).append(i%2).append(",0,100,").append(i).append(',').append(-i)
                        .append(",0,");
                if (i==5 || i==10 || (year==2017 && i>=40)) result.append(",,");
                else result.append(year+2).append("-04-30,").append(i).append(",100");
                result.append(",,\n");
            }
            result.append("CN,").append(year).append(",600000.SH,sector,0,undated,,,,,,,,,,,,"+"\n");
        }
        return result;
    }

    private int run(String input) throws Exception {
        output.reset();
        var file = Files.writeString(folder.resolve("inputs.csv"),input);
        return CashForecast.run(new String[]{"cash-forecast",file.toString()},new PrintStream(output),
                new PrintStream(new ByteArrayOutputStream()));
    }

    private Map<String,String> result(String key) throws Exception {
        var format=CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true).get();
        try (var p = format.parse(new java.io.StringReader(output.toString()))) {
            var records = p.stream().collect(Collectors.toMap(r -> r.get("market")+r.get("year"),CSVRecord::toMap));
            assertEquals(27,records.size());
            return records.get(key);
        }
    }

    @Test void laggedTrainingKeepsSectorMembershipSeparateFromEvaluation() throws Exception {
        var input = inputs().toString();
        assertEquals(0,run(input));
        var test = result("US2020");
        assertEquals("41",test.get("universe"));
        assertEquals("37",test.get("formed"));
        assertEquals("35",test.get("observed"));
        assertEquals("31",test.get("paired"));
        assertEquals("29",result("US2017").get("paired"));
        assertEquals("",result("US2019").get("base"));
        assertEquals("2018",test.get("train_end"));
        assertEquals("2",test.get("train_years"));
        assertEquals("62",test.get("train_n"));
        assertEquals("30",result("US_distinct2020").get("paired"));
        assertEquals("",result("CN2024").get("split"));
        // Total is identically zero. Its parts predict an ordered response.
        assertEquals(Double.parseDouble(test.get("base")),Double.parseDouble(test.get("total")),1e-12);
        assertTrue(Double.parseDouble(test.get("split")) < Double.parseDouble(test.get("base")));
        assertEquals(0,run(input.replaceAll("(2021-04-30,)([0-9]+),100","$1-$2,100")));
        assertEquals(test,result("US2020"));
        assertEquals(0,run(input.replaceAll("(2019-04-30,)([0-9]+),100","$1-$2,100")));
        assertEquals(test,result("US2020"));
    }

    @Test void explicitUsOnlyRetainsBothUsSeriesAndRejectsMixedFiles() throws Exception {
        var mixed = inputs().toString();
        var us = mixed.replaceAll("(?m)^CN,.*\\R", "");
        assertEquals(1,run(us));
        assertEquals(0,run(mixed));
        var expected = output.toString().lines().filter(line -> !line.startsWith("CN,")).toList();
        for (var input : new String[]{us, mixed}) {
            output.reset();
            var path = Files.writeString(folder.resolve("us.csv"),input);
            int code = CashForecast.run(new String[]{"cash-forecast",path.toString(),"--us-only"},
                    new PrintStream(output),new PrintStream(new ByteArrayOutputStream()));
            assertEquals(input.equals(us) ? 0 : 1,code);
            if (code == 0) assertEquals(expected,output.toString().lines().toList());
            else assertEquals(0,output.size());
        }
    }

    @Test void malformedDatesAmountsAndRepeatedRowsFailBeforeOutput() throws Exception {
        var input = inputs().toString();
        for (var wrong : new String[]{input.replaceFirst("2017-03-31","2017-06-01"),
                input.replaceFirst("2018-04-30","2017-04-30"),input.replaceFirst("2016","2025"),
                input.replaceFirst("reported","incomplete"), input.replaceFirst(",100,",",0,"),
                input.replaceFirst(",100,",",NaN,"),input+input.lines().skip(1).findFirst().orElseThrow(),
                input.replaceFirst(",sector,",",,"),input.replaceFirst("reported","undated"),
                input.replaceFirst("2026-04-30","2026-06-01"),HEADER}) {
            assertEquals(1,run(wrong));
            assertEquals(0,output.size());
        }
    }
}
