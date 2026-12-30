package filings.model;

import static org.junit.jupiter.api.Assertions.*;
import filings.model.ProfitRanks.Firm;
import filings.model.ProfitSpreads.Match;
import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class ProfitSpreadsTest {
    private static Match pair(int i, Double x, Double y) {
        return new Match("A"+i, "B"+i, 50000, true, x, y);
    }

    @Test void symmetricCutoffsKeepBoundaryAndUncappedGaps() {
        var rows = List.of(pair(1,.01,0.),pair(2,0.,.01),pair(3,.25,0.),pair(4,.0,.08));
        var a = ProfitSpreads.annual(2023,rows);
        assertEquals(List.of(2,2,0,0,0,0),a.get("main"));
        assertEquals(List.of(List.of(2,2),List.of(1,1),List.of(1,0)),a.get("leads"));
        assertEquals(List.of(170000L,0L,0L,20000L),a.get("totals"));
        assertEquals(0L,a.get("median2"));
        assertEquals(10001L,ProfitSpreads.annual(2023,
                List.of(pair(1,0.,0.),pair(2,.010001,0.))).get("median2"));
    }

    @Test void theObservedSignMattersEvenInAnUnresolvedPair() {
        var unknown = List.of(pair(1,-.1,null),pair(2,null,.01),pair(3,null,null));
        var a = ProfitSpreads.annual(2019,unknown);
        assertNull(a.get("median2"));
        assertEquals(List.of(0,0,1,0,0,0,0,1,1),a.get("losses"));
        assertEquals(List.of(List.of(-3,1),List.of(-3,1)),a.get("limits"));
        var barely = ProfitSpreads.annual(2019,List.of(pair(1,-.00000001,0.)));
        assertEquals(List.of(0,0,1,0,0,0),barely.get("main"));
        assertEquals(List.of(0,1,0,0,0,0,0,0,0),barely.get("losses"));
    }

    @Test void otherCashCutoffsDoNotChangeMatches() {
        var rows = List.of(new Match("A","B",30000,false,.05,.04),
                new Match("C","D",50000,false,.02,.10),
                new Match("E","F",70000,true,null,-.1));
        var a = ProfitSpreads.annual(2020,rows);
        assertEquals(List.of(1,1,0,1),a.get("smaller"));
        assertEquals(List.of(0,0,0,1),a.get("larger"));
        assertEquals(List.of(0,1,0,1,0,0),a.get("main"));
        assertEquals(List.of(0,0,0,1,0,0),a.get("positive"));
        assertEquals(-160000L,a.get("median2"));
        var firms=Map.of("A",new Firm("A","S",.01,.1,.09,0.),
                         "B",new Firm("B","S",.02,.07,.05,-.01),
                         "C",new Firm("C","S",.04,.2,.16,.2),
                         "D",new Firm("D","S",.05,.1,.05,.1),
                         "E",new Firm("E","S",.09,.08,-.01,.1));
        assertEquals(2,ProfitSpreads.matches(firms).size());
        assertEquals(1,ProfitPairs.contests(firms,50000).size());
    }

    @Test void leavingOutACodeRemovesAllItsExistingPairs() {
        var a=pair(1,.12,0.);
        var b=pair(2,.0,.02);
        var c=pair(3,.0,.0);
        var result=ProfitSpreads.omissions(List.of(List.of(a,b),List.of(a,c)));
        assertEquals(6,result.get("issuers"));
        assertEquals(2L,result.get("repeated"));
        assertEquals(List.of(-50.,-1.,-1.),result.get("min"));
        assertEquals(List.of(75.,9.,3.75),result.get("max"));
        assertThrows(IllegalArgumentException.class,()->ProfitSpreads.omissions(List.of(List.of(a,a))));
        assertEquals(java.util.Collections.nCopies(3,null),
                ProfitSpreads.omissions(List.of(List.of(a),List.of(b,c))).get("min"));
    }

    @Test void rejectAnUnsealedInputBeforePrintingAnything(@TempDir Path tmp) throws Exception {
        var buf=new ByteArrayOutputStream();
        var data=Files.writeString(tmp.resolve("bad.csv"),"wrong");
        try (var out=new PrintStream(buf); var err=new PrintStream(java.io.OutputStream.nullOutputStream())) {
            assertEquals(2,ProfitSpreads.run(new String[]{"profit-spreads",data.toString()},out,err));
            assertEquals(0,buf.size());
            assertEquals(0,ProfitSpreads.run(new String[]{"profit-spreads","--help"},out,err));
            assertTrue(buf.toString().contains("profit-spreads"));
        }
    }
}
