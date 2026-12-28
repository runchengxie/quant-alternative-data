package filings.inventory;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/** Exercise the published examples, including damaged copies made entirely in the test directory. */
final class InventoryMixTest {
    private static final Path STUDIES = Path.of(System.getProperty("basedir", "."), "../../artifacts/studies");
    @TempDir Path dir;

    private static String notes() throws Exception {
        return Files.readString(STUDIES.resolve("inventory-notes.csv"));
    }
    private static String orders() throws Exception {
        return Files.readString(STUDIES.resolve("advantest-orders.csv"));
    }
    private String run(int expected, String notes, String orders) throws Exception {
        var out = new ByteArrayOutputStream();
        var err = new ByteArrayOutputStream();
        var files = new String[]{"inventory-mix", STUDIES.resolve("inventory.csv").toString(),
                STUDIES.resolve("inventory-changes.csv").toString(),
                Files.writeString(dir.resolve("notes.csv"),notes).toString(),
                Files.writeString(dir.resolve("orders.csv"),orders).toString()};
        assertEquals(expected,InventoryMix.run(files,new PrintStream(out),new PrintStream(err)),err::toString);
        if (expected!=0) assertEquals(0,out.size());
        return out.toString();
    }

    @Test void reconcileOriginalsLeaveUndisclosedOrdersBlankAndStopAt2025() throws Exception {
        var rows = run(0,notes(),orders()).lines().map(s->s.split(",",-1)).toList();
        assertEquals(41,rows.size());
        assertEquals(11,rows.stream().filter(r->"true".equals(r[20])).count());
        assertEquals(13,rows.stream().filter(r->"both".equals(r[18]) && !r[20].isEmpty()).count());
        assertEquals(27,rows.stream().skip(1).filter(r->!r[18].isEmpty()).count());
        assertEquals(4,rows.stream().filter(r->"both".equals(r[18]) && "finished".equals(r[17])).count());
        assertEquals("700316",rows.get(21)[9]);
        assertEquals("394660",rows.get(21)[10]);
        assertEquals("",rows.get(22)[9]);
        assertEquals("",rows.get(22)[10]);
        assertEquals("-3081",rows.get(23)[13]);
        assertEquals("38388",rows.get(23)[14]);
        assertEquals("",rows.get(24)[17]);
        assertEquals("5318",rows.get(24)[12]);
        assertEquals("",rows.get(13)[13]);
        assertEquals("",rows.get(12)[19]);
        assertEquals("1331147",rows.get(36)[6]);
        assertEquals("",rows.get(36)[8]);
    }

    @Test void rejectShiftedSourcesDoubleCountingAndAnUnbalancedAllowance() throws Exception {
        String n = notes();
        for (var bad : new String[]{n.replace("129483","129490"),n.replace("129483","129480"),
                n.replace("668142",""),n.replace("668142","668143"),
                n.replace("results","note"),n.replace("3857581","3857582"),
                n.replace("5655257","5655258"),n.replace("17712","-17712"),
                n.replace("face,,","face,74,"),n.replace("129483,63,12248,,","129483,63,12248,12311,"),
                n.replaceFirst("2019-03-31","2018-03-31"),n+n}) {
            assertNotEquals(n,bad);
            run(1,bad,orders());
        }
    }

    @Test void refuseToInferOrderOrEliminationFiguresFromRevenue() throws Exception {
        String o = orders();
        for (var bad : new String[]{o.replace("700316",""),o.replace(",,,39,",",1,1,39,"),
                o.replace("-39","39"),o.replace("102270,,","102270,0,"),o.replace("598128","598127"),
                o.replace("2021-03-31","2020-03-31"),o+o}) {
            assertNotEquals(o,bad);
            run(1,notes(),bad);
        }
    }
}
