package filings.inventory;

import static org.junit.jupiter.api.Assertions.*;

import filings.inventory.InventoryAudit.Figures;
import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

final class InventoryAuditTest {
    @TempDir Path dir;
    private static final String CHANGES = """
        id,end,page,transition,inventory,finished,work,sales,cost
        nintendo,2022-03-31,52,minor,,,,,
        electron,2022-03-31,85,break,,-20,10,40,20
        advantest,2019-03-31,64,break,-5,,,,
        lenovo,2019-03-31,191,minor,,,,,
        """;

    private static String sample() {
        var facts = new StringBuilder("id,end,sales,cost,gross,inventory,finished,work,materials,"
                + "income_page,inventory_page,report\n");
        for (var id : new String[]{"nintendo","electron","advantest","lenovo","xiaomi"})
            for (int y=2018; y<=2025; y++) {
                facts.append(id).append(",").append(y).append(id.equals("xiaomi") ? "-12-31" : "-03-31");
                facts.append(",200,100,100,").append(id.equals("electron") ? ",20,10,10" : "40,,,");
                facts.append(",8,7,").append(id.equals("lenovo") || id.equals("xiaomi") ? "issuer.pdf" : "");
                facts.append("\n");
            }
        return facts.toString();
    }

    private String run(int status, String input, String changes) throws Exception {
        var f = Files.writeString(dir.resolve("facts.csv"), input);
        var c = Files.writeString(dir.resolve("notes.csv"), changes);
        var out = new ByteArrayOutputStream();
        var err = new ByteArrayOutputStream();
        assertEquals(status, InventoryAudit.run(new String[]{"inventory",f.toString(),c.toString()},
                new PrintStream(out),new PrintStream(err)),err::toString);
        if (status!=0) assertEquals(0,out.size());
        return out.toString();
    }

    @Test void strictDaysAndSalesButAFlatMarginQualifies() {
        var base = new Figures(100,200,250);
        assertEquals("neither",base.group(base));
        assertEquals("margin",base.outcome(base));
        assertEquals("days",new Figures(100,199,250).group(base));
        assertEquals("amount",new Figures(200,400,500).group(base));
        assertEquals("both",new Figures(201,400,500).group(base));
        assertEquals("both",base.outcome(new Figures(100,400,500)));
        assertEquals("sales",base.outcome(new Figures(100,401,500)));
        assertEquals("neither",base.outcome(new Figures(100,201,250)));
        long n = 900_000_000_000_000L;
        var a = new Figures(n-2,n-1,n);
        var b = new Figures(n-1,n,n+1);
        assertEquals("both",b.group(a)); // Cross products differ by one.
        assertEquals("sales",a.outcome(b));
    }

    @Test void keepSeparateBreaksAndOriginalYearEndpoints() throws Exception {
        var rows = run(0,sample(),CHANGES).lines().map(s->s.split(",",-1)).toList();
        assertEquals(41,rows.size());
        assertEquals(27,rows.stream().filter(r->"paired".equals(r[6])).count());
        for (int i : new int[]{12,13,18}) assertEquals("policy",rows.get(i)[6]);
        for (int i=1; i<41; i+=8) {
            assertEquals("first",rows.get(i)[6]);
            assertEquals("",rows.get(i)[4]);
            assertEquals("pending",rows.get(i+7)[6]);
            assertEquals("",rows.get(i+7)[9]);
        }
        assertEquals("",rows.get(12)[10]);
        assertEquals("",rows.get(13)[7]);
        assertEquals("",rows.get(13)[4]);
        assertEquals("",rows.get(14)[8]);
        assertEquals("false",rows.get(15)[8]);
        assertEquals(365.0*50/80,Double.parseDouble(rows.get(13)[13]));
        assertEquals(50,Double.parseDouble(rows.get(13)[14]));
        assertEquals("",rows.get(18)[13]);
    }

    @Test void rejectAmbiguousChangesOrIncompleteReportsBeforeWriting() throws Exception {
        for (var bad : new String[]{"",CHANGES.replace("40,20",","),CHANGES.replace("-5,,,,","-5,,,80,10"),
                CHANGES.replace("nintendo","xiaomi"),CHANGES.replace("break","minor"),
                CHANGES.replace("-20","20"),CHANGES.replace("52,","0,"),CHANGES+CHANGES})
            run(1,sample(),bad);
        for (var bad : new String[]{"",sample().replace("xiaomi","other"),sample().replace("2019","2027"),
                sample().replace(",20,10,10",",20,10,"),sample().replace(",20,10,10","40,20,10,10"),
                sample().replace("200,100,100","200,100,99"),sample().replace("40,,,","-1,,,")})
            run(1,bad,CHANGES);
        run(0,sample().replaceFirst("200,100,100","200,100,99"),CHANGES);
    }
}
