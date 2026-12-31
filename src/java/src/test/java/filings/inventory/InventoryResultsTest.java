package filings.inventory;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

final class InventoryResultsTest {
    private static final Path STUDIES = Path.of(System.getProperty("basedir", "."), "../../artifacts/studies");
    @TempDir Path temp;

    private static String table(String name) throws Exception {
        return Files.readString(STUDIES.resolve(name + ".csv"));
    }

    private String run(int status, String annual, String release) throws Exception {
        var out = new ByteArrayOutputStream();
        var err = new ByteArrayOutputStream();
        String[] args = {"inventory-results", STUDIES.resolve("inventory.csv").toString(),
                STUDIES.resolve("inventory-changes.csv").toString(),
                Files.writeString(temp.resolve("register.csv"), annual).toString(),
                Files.writeString(temp.resolve("results.csv"), release).toString()};
        assertEquals(status, InventoryResults.run(args, new PrintStream(out), new PrintStream(err)), err::toString);
        if (status != 0) assertEquals(0, out.size());
        return out.toString();
    }

    @Test void assignsBeforeFilteringAndDoesNotScoreEndpointsOrPolicyBreaks() throws Exception {
        var rows = run(0, table("rd-annual"), table("inventory-results")).lines().skip(1)
                .map(line -> line.split(",", -1)).toList();
        assertEquals(40, rows.size());
        assertTrue(rows.stream().allMatch(r -> r[11].equals("true") && r[12].equals(r[13])));
        assertEquals(30, rows.stream().filter(r -> !r[12].isEmpty()).count());
        assertEquals(15, rows.stream().filter(r -> r[12].equals("both")).count());
        assertEquals(8, rows.stream().filter(r -> r[12].equals("both") && r[15].equals("both")).count());
        assertEquals(3, rows.stream().filter(r -> r[14].equals("policy")
                && !r[12].equals("both") && r[15].isEmpty()).count());
        assertEquals(27, rows.stream().filter(r -> !r[15].isEmpty()).count());
        assertTrue(rows.stream().allMatch(r -> r[14].equals("paired") == !r[15].isEmpty()));
        assertTrue(rows.stream().allMatch(r -> r[15].equals(r[16])));
        var lead = rows.stream().mapToInt(r -> Integer.parseInt(r[4])).sorted().toArray();
        assertArrayEquals(new int[]{8,95,64}, new int[]{lead[0],lead[19]+lead[20],lead[39]});
    }

    @Test void releasesDriveAssignmentsEvenWhenAmountsDifferFromTheAnnualReport() throws Exception {
        String data = table("inventory-results").replace("135470", "80000")
                .replace("220497,75504", "220498,75503");
        var rows = run(0, table("rd-annual"), data).lines().skip(1).map(s -> s.split(",", -1)).toList();
        assertEquals("false", rows.get(1)[11]);
        assertEquals("true", rows.get(2)[11]);
        assertEquals("both", rows.get(2)[12]);
        assertEquals("neither", rows.get(2)[13]);
        assertEquals("false", rows.get(8)[11]);
        assertEquals("344070", rows.get(8)[7]);
        var revised = run(0, table("rd-annual"), table("inventory-results").replace("1308519", "1100000"))
                .lines().skip(2).findFirst().orElseThrow().split(",", -1);
        assertEquals(revised[12], revised[13]);
        assertEquals("both", revised[15]);
        assertEquals("neither", revised[16]);
    }

    @Test void rejectsMissingColumnsDoubleCountingAndChangedSourcesBeforeWriting() throws Exception {
        String annual = table("rd-annual"), data = table("inventory-results");
        for (var bad : new String[]{data.replace("220497,75504", "220497,"),
                data.replace(",,220497,", ",344070,220497,"), data.replace("141795", ""),
                data.replace(",,,9,7,1,", ",,,9,8,1,"), data.replace("JPY_m", "USD_k"),
                data.replace("2018-04-26", "2018-04-27"), data.replace("2018-04-26", "2018-03-31"),
                data.replace("180426.pdf", "190425.pdf"), data.replace("https://", "http://"),
                data.substring(0, data.lastIndexOf("xiaomi,")), data + data}) {
            assertNotEquals(data, bad);
            run(1, annual, bad);
        }
        run(1, annual.replace("2018-06-29", "2018-06-28"), data);
        run(1, annual + annual, data);
        run(1, annual.replace("1055682", "1055681"), data);
    }
}
