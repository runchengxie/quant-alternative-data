package filings.rd;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

final class AnnualAuditTest {
    private static final String HEADER = "id,end,published,unit,sales,rd,admin,sales_page,rd_page,document\n";
    private static final String A = "one,2021-03-31,2021-06-29,JPY_m,100,10,,1,2,a.pdf\n";
    private static final String B = "one,2022-03-31,2022-06-30,JPY_m,80,12,4,1,2,b.pdf\n";
    private static final String C = "one,2023-03-31,2023-08-31,JPY_m,50,11,,1,2,c.pdf\n";
    @TempDir Path dir;

    private String run(int expected, String body) throws Exception {
        var path = Files.writeString(dir.resolve("annual.csv"), HEADER + body);
        var out = new ByteArrayOutputStream();
        var err = new ByteArrayOutputStream();
        assertEquals(expected, AnnualAudit.run(new String[]{"rd-annual", path.toString()},
                new PrintStream(out), new PrintStream(err)), err::toString);
        if (expected != 0) assertEquals(0, out.size());
        return out.toString();
    }

    @Test void isolatesIssuersAndOrderSensitiveChanges() throws Exception {
        var lines = run(0, A+B+C+A.replace("one,", "other,")).lines().toList();
        assertEquals(5, lines.size());
        assertEquals("one,2021-03-31,0.1,,,,,,,,", lines.get(1));
        assertTrue(lines.get(2).endsWith(",sensitive")); // the intermediate ratio is exactly halfway
        String[] v = lines.get(3).split(",");
        assertEquals("sales", v[10]);
        assertEquals((11+.8*12+.64*10)/50, Double.parseDouble(v[3]), 1e-12);
        assertEquals(.22+.8*.15+.64*.10, Double.parseDouble(v[4]), 1e-12);
        for (int i = 6; i <= 8; i+=2)
            assertEquals(7, Double.parseDouble(v[i]) + Double.parseDouble(v[i+1]), 1e-12);
        assertEquals("other,2021-03-31,0.1,,,,,,,,", lines.get(4));
        assertFalse(String.join("", lines).contains(".pdf"));
        assertTrue(run(0, A+B.replace("80,12", "90,11")).contains(",sensitive"));
    }

    @Test void useUnroundedChangesWithProductsLargerThanLong() throws Exception {
        var a = A.replace(",100,10,", ",100000000000,10000000000,");
        var b = B.replace(",80,12,", ",80000000000,12000000000,");
        assertTrue(run(0,a+b).contains(",sensitive"));
        assertTrue(run(0,a+b.replace("12000000000","11999999999")).contains(",sales"));
        assertTrue(run(0,a+b.replace("12000000000","13333333334")).contains(",budget"));
        assertTrue(run(0,a+b.replace("12000000000","8000000000")).contains(",flatOrLower"));
    }

    @Test void rejectsInteriorGapsAndBadUnitsBeforeOutput() throws Exception {
        for (String bad : new String[]{"", A+A, A+C, B+A, A+B.replace("JPY_m", "USD_k"),
                A + B.replace("80,12","0,12"), A + B.replace("80,12","80,-1"),
                A + B.replace("80,12","80,NaN"), A + B.replace("80,12","80,9007199254740992"),
                A + B.replace("03-31","03-30"), A + B.replace("03-31","04-30"),
                A + B.replace("06-30","09-01"), A + B.replace("06-30","03-31"),
                A + B.replace("one,","two,") + C, A + B.replace("one,","=cmd,"),
                A + B.replace("b.pdf",""), A + B.replace("b.pdf","b.pdf,more")}) run(2, bad);
    }
}
