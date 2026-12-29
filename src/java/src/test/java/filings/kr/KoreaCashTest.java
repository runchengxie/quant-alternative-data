package filings.kr;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.TreeMap;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

final class KoreaCashTest {
    @TempDir Path tmp;

    static Statement firm(int year, int i) {
        // Constant earnings except in 2025. The outcome then follows the 2024 cash rank exactly.
        return new Statement("%06d".formatted(i),year,"%064x".formatted(i),"251",100,
                year==2025 ? i : 0,(long)i,100L,0L,(long)i);
    }

    static Map<Integer,Map<String,Statement>> panel() {
        Map<Integer,Map<String,Statement>> p = new TreeMap<>();
        for (int y=2016;y<=2025;y++) {
            Map<String,Statement> firms = new TreeMap<>();
            for (int i=0;i<40;i++) {
                var row = firm(y,i);
                firms.put(row.code(),row);
            }
            p.put(y,firms);
        }
        return p;
    }

    @Test void fixedInitialRanksAndNoFutureTraining() {
        var p = panel();
        var rows = KoreaCash.series(p,true);
        assertEquals(9,rows.size());
        assertFalse(rows.get(2).containsKey("gain"));
        assertFalse(rows.get(3).containsKey("late_gain"));
        assertNull(rows.get(3).get("partial"));
        var last = rows.getLast();
        assertEquals(2023,last.get("last"));
        assertEquals(2022,last.get("late_last"));
        assertEquals(320,last.get("train"));
        assertEquals(280,last.get("late_train"));
        assertEquals(1.0,(double)last.get("partial"),1e-12);
        assertEquals(1.0,(double)last.get("raw"),1e-12);
        assertEquals(0.0,(double)last.get("gain"),1e-12);
        assertEquals(25.0,(double)last.get("extra"),1e-12);
        assertEquals(last.get("upper"),last.get("lower"));
        assertEquals(0.0,(double)last.get("flow_lower"),1e-12);
        assertEquals(0.0,(double)last.get("versus_upper"),1e-12);
        assertNull(last.get("different_gain"));
        p.get(2025).remove("000010");
        var after = KoreaCash.series(p,true).getLast();
        assertEquals(last.get("formed_hash"),after.get("formed_hash"));
        assertNotEquals(last.get("scored_hash"),after.get("scored_hash"));
        assertEquals(39,after.get("scored"));
        assertEquals(1,after.get("missing_outcome"));
    }

    @Test void missingComparativesAreNeitherMatchesNorReplacements() {
        var p = panel();
        var later = p.get(2025);
        later.put("000000",new Statement("000000",2025,"f".repeat(64),"261",100,0,1L,100L,0L,0L));
        later.put("000001",new Statement("000001",2025,firm(2025,1).name(),"242",100,1,null,100L,0L,null));
        later.put("000002",new Statement("000002",2025,firm(2025,2).name(),"251",100,2,2L,101L,0L,2L));
        var name = KoreaCash.series(p,true).getLast();
        var code = KoreaCash.series(p,false).getLast();
        assertEquals(39,name.get("scored"));
        assertEquals(40,code.get("scored"));
        assertEquals(1,name.get("renamed"));
        assertEquals(1L,name.get("different"));
        assertEquals(1L,name.get("missing"));
        assertEquals(37L,name.get("same"));
        assertEquals(1.0,(double)name.get("partial"),1e-12);
        assertEquals(name.get("formed_hash"),code.get("formed_hash"));
    }

    @Test void invalidOrDuplicateAnnualKeysFailClosed() throws Exception {
        String header = String.join(",",Statement.HEADER)+"\n";
        String row = "00000A,2016,"+"b".repeat(64)+",201,100,-7,5,,,\n";
        var file = tmp.resolve("panel.csv");
        var all = new StringBuilder(header);
        for (int year=2016;year<=2025;year++) all.append(row.replace("2016",""+year));
        Files.writeString(file,all);
        assertEquals(-7,Statement.read(file).get(2016).get("00000A").profit());
        var bytes = new ByteArrayOutputStream();
        var stream = new PrintStream(bytes);
        assertEquals(0,KoreaCash.run(new String[]{"kr-cash",file.toString()},stream,stream));
        assertEquals(19,bytes.toString().lines().count());
        assertFalse(bytes.toString().contains("00000A"));
        for (String bad : new String[]{all+row,header+row,all.toString().replace("100,","0,"),
                all.toString().replace("-7,","1e8,"),all.toString().replace(",201,",",642,"),
                all.toString().replace("prior_cash","prior_profit")}) {
            Files.writeString(file,bad);
            assertThrows(IllegalArgumentException.class, () -> Statement.read(file));
        }
    }
}
