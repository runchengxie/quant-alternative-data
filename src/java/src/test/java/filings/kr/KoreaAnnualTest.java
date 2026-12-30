package filings.kr;

import static org.junit.jupiter.api.Assertions.*;

import filings.kr.DartRows.Item;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.Charset;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.LocalDate;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class KoreaAnnualTest {
    private static final String MEMBER = "2024_Annual Report_03_PL_Consolidated_01.txt";
    private static final DartArchive.Period PERIOD = new DartArchive.Period(2024,"PL");
    private static final String HEADER = "Table\tItem code\tCompany name\tMarket category\t Industry\tName"
            +"\tSettlement month\tSettlement date\tReport type\tCurrency\tElement id\tItem"
            +"\t\tCurrent term\t\t\tPrevious term\t\t\r\n";
    private static final String LINE = "PL\t[103A21]\t회사\tKOSPI-listed\t262\tName\t12\t2024-12-31"
            +"\tAnnual Report\tKRW\tifrs-full_ProfitLoss\tProfit\t901\t-123\t55\t\t1,234\t0\r\n";

    private static byte[] zip(String name,String content) throws IOException {
        var bytes=new ByteArrayOutputStream();
        try (var zip=new ZipOutputStream(bytes)) {
            zip.putNextEntry(new ZipEntry(name));
            zip.write(content.getBytes(Charset.forName("x-windows-949")));
            zip.closeEntry();
        }
        return bytes.toByteArray();
    }

    @Test void headersAndLabelsAreNotInferredFromThePositionOfNumbers() throws IOException {
        var rows=new DartRows();
        var content=new StringBuilder(HEADER);
        for (String label : List.of("Annual Report","사업보고서","null","","Quarterly"))
            content.append(LINE.replace("Annual Report",label));
        content.append(LINE.replace("KRW","USD")).append(LINE.replace("ProfitLoss","ProfitLossOther"));
        DartArchive.scan(zip(MEMBER,content.toString()),PERIOD,rows);
        assertEquals(3,rows.items.size());
        assertTrue(rows.labels.values().stream().allMatch(n -> n==1));
        for (var row:rows.items) {
            assertEquals("103A21",row.code());
            assertEquals(-123L,row.current());
            assertEquals(1234L,row.prior());
        }
        assertEquals(1,rows.items.stream().filter(Item::implicit).count());
        for (String value:List.of("12,34","N/A","1.2","2e6","1,000,0","", "-"))
            assertNull(DartRows.money(value));
    }

    @Test void missingConsolidationWrongPeriodAndDuplicateHeadersAbortTheCheck() {
        for (String name:List.of(MEMBER.replace("Consolidated","Separate"),
                MEMBER.replace("Annual","Quarterly"),MEMBER.replace("2024","2023"),MEMBER.replace("03","04")))
            assertThrows(IOException.class,()->DartArchive.scan(zip(name,HEADER+LINE),PERIOD,new DartRows()));
        for (String content:List.of(HEADER.replace("Item\t","Current term\t")+LINE,
                    HEADER.replace("Previous term","Previous year")+LINE, HEADER+LINE.replace("-123","1\t2")))
            assertThrows(IOException.class,()->DartArchive.scan(zip(MEMBER,content),PERIOD,new DartRows()));
    }

    private static Item entry(int y,String field,long amount,boolean missing) {
        return new Item("111111", LocalDate.of(y,12,31),"a".repeat(64),"KOSPI-listed",
                "262","12",field,amount,null,missing);
    }

    @Test void lineEvidencePrecedesAggregationAndTheTimeRuleAppliesToOutcomesToo() {
        for (int year : List.of(2022,2023)) {
            var rows=new DartRows();
            rows.items.addAll(List.of(entry(year,"assets",100,true),entry(year,"profit",5,true),
                    entry(year,"cash",7,false)));
            var v=DartYear.build(year,rows);
            assertEquals(year<2023?0:1,v.archive().size());
            assertEquals(1,v.uniform().size());
            assertTrue(v.strict().isEmpty());
            assertEquals(year<2023?2:0,v.proof().get("early"));
            if (year==2023) assertEquals(List.of(0,0,0,1,0,0,0,0),v.proof().get("patterns"));
        }
    }

    @Test void theSameExplicitAmountCountsButADifferentValueDoesNot() {
        var data=new DartRows();
        data.items.addAll(List.of(entry(2024,"assets",100,false),entry(2024,"profit",6,false),
                entry(2024,"cash",3,false),entry(2024,"cash",3,true)));
        var v=DartYear.build(2024,data);
        assertEquals(v.archive(),v.strict());
        assertEquals(1,v.proof().get("mixed"));
        data.items.add(entry(2024,"cash",-3,true));
        v=DartYear.build(2024,data);
        assertNull(v.archive().get("111111").cash());
        assertEquals(3L,v.strict().get("111111").cash());
        assertEquals(0,v.proof().get("broad"));
    }

    @Test void trainingAndEvaluationDisappearWithoutAMeasurableOutcome() {
        var panel=new TreeMap<Integer,Map<String,Statement>>();
        for (int y=2016;y<=2025;y++) panel.put(y,Map.of());
        var scores=KoreaAnnual.scores(panel);
        assertEquals(9,scores.size());
        for (var row:scores) {
            assertEquals(0,row.get("scored"));
            assertFalse(row.containsKey("direct"));
        }
    }

    @Test void onlyVerifiedAnnualArchivesProduceAnAudit(@TempDir Path root) {
        for (String json:List.of("{}","{\"a\":\"b\",\"a\":\"c\"}","{\"../a\":\"b\"}"))
            assertThrows(IOException.class,()->DartArchive.inventory(json.getBytes(java.nio.charset.StandardCharsets.UTF_8)));
        var out=new ByteArrayOutputStream();
        var err=new ByteArrayOutputStream();
        String name=root.resolve("confidential").toString();
        assertEquals(1,KoreaAnnual.run(new String[]{"kr-annual",root.toString(),name,name},
                new PrintStream(out),new PrintStream(err)));
        assertEquals(0,out.size());
        assertFalse(err.toString().contains("confidential"));
    }

    private static String sha(byte[] data) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));
    }

    @Test void requireBothReceiptAndZipEvenIfTheNewFileHasEqualLength(@TempDir Path dir) throws Exception {
        Path root=dir.toRealPath();
        String name="2024_4Q_PL_20261218111111_ENG.zip";
        byte[] blob=zip(MEMBER,HEADER+LINE);
        var data=root.resolve(name);
        var receipt=root.resolve(name+".meta");
        Files.write(data,blob);
        String json="""
                {"year":"2024","table":"PL","url":"%s","bytes":%d,"sha256":"%s","received_at":"2026-12-29T00:00:00Z"}
                """.formatted(DartArchive.URL+name,blob.length,sha(blob));
        Files.writeString(receipt,json);
        var file=new DartArchive.File(name,sha(Files.readAllBytes(receipt)));
        assertArrayEquals(blob,DartArchive.verified(root,PERIOD,file));
        var wrong=new DartArchive.Period(2023,"PL");
        assertThrows(IOException.class,()->DartArchive.verified(root,wrong,file));
        Files.writeString(receipt,json+" ");
        assertThrows(IllegalArgumentException.class,()->DartArchive.verified(root,PERIOD,file));
        Files.writeString(receipt,json);
        blob[0]^=1;
        Files.write(data,blob);
        assertThrows(IllegalArgumentException.class,()->DartArchive.verified(root,PERIOD,file));
    }
}
