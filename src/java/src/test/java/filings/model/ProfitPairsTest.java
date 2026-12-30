package filings.model;

import static org.junit.jupiter.api.Assertions.*;
import filings.model.ProfitPairs.Point;
import java.io.OutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class ProfitPairsTest {
    @Test void greedyShortestCanSacrificeAPair() {
        var rows = List.of(new Point("A",0),new Point("B",3),new Point("C",4),new Point("D",7));
        var set = ProfitPairs.select(rows,3);
        assertEquals(List.of("A","C"),set.stream().map(e -> e.lower().code()).toList());
        assertEquals("B",ProfitPairs.select(rows,2).getFirst().lower().code());
        assertEquals(0,ProfitPairs.select(rows,0).size());
    }

    @Test void closestFirstAndDeterministicOnTies() {
        var rows = List.of(new Point("C",1),new Point("A",1),new Point("B",1));
        var set = ProfitPairs.select(rows,0);
        assertEquals("A",set.getFirst().lower().code());
        assertEquals("B",set.getFirst().higher().code());
        var shifted = List.of(new Point("A",0),new Point("B",3),new Point("C",4));
        assertEquals("B",ProfitPairs.select(shifted,5).getFirst().lower().code());
    }

    @Test void missingSidesAndHalfUnits() {
        assertEquals(7812L,ProfitPairs.units(0.0078125));
        assertEquals(-23438L,ProfitPairs.units(-0.0234375));
        assertEquals(0,ProfitPairs.outcome(-0.01,-0.02));
        assertEquals(1,ProfitPairs.outcome(0.0,0.01));
        assertEquals(2,ProfitPairs.outcome(0.01,0.0100003));
        assertEquals(3,ProfitPairs.outcome(null,0.01));
        assertEquals(4,ProfitPairs.outcome(0.01,null));
        assertEquals(5,ProfitPairs.outcome(null,null));
    }

    private static ProfitRanks.Firm firm(String code, double p, double c, Double y) {
        return new ProfitRanks.Firm(code,"S",p,c,c-p,y);
    }

    @Test void cashAndTargetsNeverDetermineMatches() {
        var book = new TreeMap<String,ProfitRanks.Firm>();
        book.put("A",firm("A",0,0.06,null));
        book.put("B",firm("B",0.01,0.01,0.01));
        book.put("C",firm("C",0.2,0.1,0.03));
        book.put("D",firm("D",0.21,0,0.02));
        book.put("E",firm("E",0.6,0.1,0.03));
        book.put("F",firm("F",0.6,0.2,0.02));
        var first = ProfitPairs.annual(2024,book);
        var row = (Map<?,?>)first.get("row");
        assertEquals(List.of(1,0,0,1,0,0),row.get("main"));
        assertEquals(List.of(1,0,0,0,0,0),row.get("positive"));
        assertEquals(row.get("positive"),row.get("large"));
        assertEquals(List.of(1,3,3),row.get("paired"));
        assertEquals(1,row.get("equal"));
        book.put("B",firm("B",0.01,0.15,0.0));
        var next = ProfitPairs.annual(2024,book);
        var prior = (Map<?,?>)first.get("audit");
        var audit = (Map<?,?>)next.get("audit");
        assertEquals(prior.get("pairs"),audit.get("pairs"));
        assertNotEquals(prior.get("states"),audit.get("states"));
        assertEquals(List.of(0,0,0,0,1,0),((Map<?,?>)next.get("row")).get("agree"));
    }

    @Test void refuseChangedOrIncompleteArchive(@TempDir Path dir) throws Exception {
        var file = Files.writeString(dir.resolve("example.csv"),"test");
        assertThrows(IllegalArgumentException.class,() -> ProfitPairs.audit(Files.readAllBytes(file)));
        try (var ps=new PrintStream(OutputStream.nullOutputStream())) {
            assertEquals(2,ProfitPairs.run(new String[]{"profit-pairs",file.toString()},ps,ps));
            assertEquals(0,ProfitPairs.run(new String[]{"profit-pairs","--help"},ps,ps));
        }
    }
}
