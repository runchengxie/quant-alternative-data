package filings.us;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

class SnapshotTest {
    @TempDir Path folder;
    private static final String COMMON = "\ufeffSimFinId;Fiscal Period;Report Date;Fiscal Year;Currency;Publish Date;Restated Date;";
    private static final String NOW = "1;FY;2020-12-31;2020;USD;2021-03-01;2021-03-04;";
    private static final String NEXT = "1;FY;2021-12-31;2021;USD;2022-04-01;2022-05-31;";

    void stage() throws Exception {
        Files.writeString(folder.resolve("us-companies.csv"), "SimFinId;IndustryId\n1;30\n");
        Files.writeString(folder.resolve("us-balance-annual-full.csv"), COMMON + "Total Assets\n"
                + NOW.replace("FY", "Q4") + "12\n" + NEXT.replace("FY", "Q4") + "11\n");
        Files.writeString(folder.resolve("us-cashflow-annual-full.csv"), COMMON
                + "Net Cash from Operating Activities\n" + NOW + "0\n" + NOW.replace("FY", "Q4") + "3\n");
        Files.writeString(folder.resolve("us-income-annual-full.csv"), COMMON + "Revenue;Net Income\n"
                + NOW + "10;-2\n" + NEXT.replace("2022-05-31","2022-06-01") + "8;0\n");
    }

    @Test void distinguishesLateOutcomeFromMissingInput() throws Exception {
        stage();
        var body = new ByteArrayOutputStream();
        Snapshot.run(folder, new PrintStream(body));
        String csv = body.toString();
        assertEquals(31, csv.lines().count());
        assertTrue(csv.contains("LATEST,2020,1,1,1,1,1,1,0,false"));
        assertTrue(csv.contains("PUBLISHED,2020,1,1,1,1,1,1,0,false"));
        assertTrue(csv.contains("BOUNDED,2020,1,1,1,1,0,0,0,false"));
    }

    @Test void duplicateHeaderOrShortRowFailsBeforeAnyCounts() throws Exception {
        stage();
        for (String data : new String[]{"SimFinId;IndustryId;IndustryId\n1;30;31\n","SimFinId;IndustryId\n1\n"}) {
            Files.writeString(folder.resolve("us-companies.csv"), data);
            var body = new ByteArrayOutputStream();
            assertEquals(2, Vintages.run(new String[]{"us-snapshot", folder.toString()},
                    new PrintStream(body), new PrintStream(new ByteArrayOutputStream())));
            assertEquals(0, body.size());
        }
    }
}
