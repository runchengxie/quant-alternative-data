package filings.model;

import static org.junit.jupiter.api.Assertions.*;
import java.io.PrintStream;
import java.io.OutputStream;
import java.nio.file.Path;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;
import java.util.TreeMap;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class ProfitRanksTest {
    private static ProfitRanks.Firm firm(int i,String sector,Double next) {
        return new ProfitRanks.Firm("M"+i,sector,i%11,i%7,i%7-i%11,next);
    }

    @Test void tieSharesAddToQuotaAndDependOnlyOnScores() {
        var members = new ArrayList<ProfitRanks.Firm>();
        Map<String,Double> score = new HashMap<>();
        for (int j=0;j<16;j++) {
            var f = firm(j,j<10?"X":"Y",null);
            members.add(f);
            score.put(f.code(),j==9?1.0:0.0);
        }
        var picks = ProfitRanks.choose(members,score);
        assertEquals("1/1",picks.get("M9").weight().text());
        assertEquals("1/9",picks.get("M4").weight().text());
        assertEquals("1/6",picks.get("M10").weight().text());
        assertEquals(3,picks.values().stream().mapToDouble(v -> v.weight().value()).sum(),1e-13);
        assertEquals("1/3",new ProfitRanks.Share(2,6).text());
    }

    @Test void commonMissingPositionCancelsAndChangedMissingPositionWidensRange() {
        var yes = new ProfitRanks.Estimate(.7,new ProfitRanks.Share(1,1));
        var no = new ProfitRanks.Estimate(.2,new ProfitRanks.Share(0,1));
        var base = Map.of("x",yes,"a",yes,"b",no);
        var changed = Map.of("x",yes,"a",no,"b",yes);
        var observed = Map.of("a",new ProfitRanks.Outcome(-.2,.3));
        Map<String,Object> out = new HashMap<>();
        ProfitRanks.compare(base,changed,observed,out);
        assertEquals(50.0,out.get("changed"));
        assertEquals(50.0,out.get("missing_in"));
        assertEquals(0.0,out.get("missing_out"));
        assertEquals(-15.0,(double)out.get("pick_low"),1e-12);
        assertEquals(35.0,(double)out.get("pick_high"),1e-12);
    }

    @Test void noCurrentOrFutureLabelMayChangePicks() {
        var data = new TreeMap<Integer,TreeMap<String,ProfitRanks.Firm>>();
        for (int year=2016;year<=2024;year++) {
            var firms = new TreeMap<String,ProfitRanks.Firm>();
            for (int i=0;i<64;i++) {
                var f = firm(i,"A"+i/15,(double)(i%10));
                firms.put(f.code(),f);
            }
            data.put(year,firms);
        }
        var expected = ProfitRanks.series("KR",data);
        assertEquals(22,expected.size());
        data.get(2024).clear();
        for (int i=0;i<64;i++) {
            var f = firm(i,"A"+i/15,i%7==0 ? null : -99.);
            data.get(2024).put(f.code(),f);
        }
        var other = ProfitRanks.series("KR",data);
        for (int i=0;i<expected.size();i++) {
            var r = expected.get(i);
            assertEquals(60,r.get("formed"));
            assertEquals(12L,r.get("slots"));
            assertEquals((int)r.get("year")-1-(int)r.get("lag"),r.get("last"));
            assertEquals(r.get("picks"),other.get(i).get("picks"));
            if ((int)r.get("year")<2024) assertEquals(r,other.get(i));
            else assertNotEquals(r.get("observations"),other.get(i).get("observations"));
        }
    }

    @Test void reinsertingAnUnselectedCompanyCanMoveThePercentileGap() {
        var fixed = java.util.List.of(new ProfitRanks.Block(1,-1),new ProfitRanks.Block(1,1));
        var missing = java.util.List.of(0.0);
        assertEquals(1.0,ProfitRanks.extreme(fixed,missing,false));
        assertEquals(2.0,ProfitRanks.extreme(fixed,missing,true));
        var tied = java.util.List.of(new ProfitRanks.Block(2,0));
        assertEquals(0.0,ProfitRanks.extreme(tied,missing,true));
    }

    @Test void rejectIncompletePanelsAndNonFiniteData(@TempDir Path dir) throws Exception {
        assertThrows(IllegalArgumentException.class,()->firm(1,"A",Double.NaN));
        var sink = new PrintStream(OutputStream.nullOutputStream());
        var file = dir.resolve("bad.csv");
        Files.writeString(file,String.join(",",ProfitRanks.HEADER)+"\nCN,2020,C1,A,1,1,0,\n");
        assertEquals(1,ProfitRanks.run(new String[]{"profit-ranks",file.toString()},sink,sink));
        assertEquals(2,ProfitRanks.run(new String[]{"profit-ranks"},sink,sink));
    }
}
