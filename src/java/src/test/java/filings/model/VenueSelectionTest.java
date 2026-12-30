package filings.model;

import static filings.model.VenueSelection.*;
import static org.junit.jupiter.api.Assertions.*;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class VenueSelectionTest {
    @Test void matchAHalfSlotWithoutRoundingAtEitherCutoff() {
        var a=new FirmScore("600001.SH","one","miss",0,3);
        var b=new FirmScore("600002.SH","one","miss",0,3);
        var c=new FirmScore("600003.SH","one","original",0,2);
        var d=new FirmScore("000004.SZ","one","original",0,2+1e-12);
        var e=new FirmScore("000005.SZ","one","miss",0,4);
        var gate=new HashMap<String,ProfitRanks.Estimate>();
        var quota=new HashMap<String,ProfitRanks.Estimate>();
        for (var f:List.of(a,b,c,d,e)) gate.put(f.id(),new ProfitRanks.Estimate(f.score(),new ProfitRanks.Share(0,1)));
        fill(List.of(c,d),1,1,gate);
        match(List.of(a,b,c),gate,quota);
        match(List.of(d,e),gate,quota);
        assertEquals("1/2",gate.get(d.id()).weight().text());
        assertEquals("1/4",quota.get(a.id()).weight().text());
        assertEquals("1/4",quota.get(b.id()).weight().text());
        assertEquals("1/2",quota.get(e.id()).weight().text());
        assertFalse(quota.containsKey(c.id()));
        assertThrows(IllegalArgumentException.class,()->fill(List.of(a),2,1,quota));
    }

    @Test void changingTheHeadingCannotAdmitAnIndustryWithInsufficientOriginalMatches() {
        var rows=new ArrayList<FirmScore>();
        var labels=new HashMap<String,Actual>();
        for (int i=0;i<40;i++) {
            String id="6000"+(10+i)+".SH";
            String group=i<30?"A":i<36?"B":"C";
            String status=i<6?"original":"added";
            rows.add(new FirmScore(id,group,status,0.1,i/40.0));
            labels.put(id,new Actual(0.0,(i+1)/40.0));
        }
        var result=year(2024,200,rows,labels);
        var observed=(Map<?,?>)result.data().get("support");
        assertEquals(30,observed.get("used_firms"));
        assertEquals(1,observed.get("short_slots"));
        assertEquals(4,observed.get("small_firms"));
        assertEquals(result.checks().get("original_free"),result.checks().get("both_free"));
        assertEquals(result.checks().get("original_free"),result.checks().get("both_screen"));
        assertNotEquals(result.checks().get("original_free"),result.checks().get("original_screen"));
        var original=(Map<?,?>)((Map<?,?>)result.data().get("comparisons")).get("original");
        var scored=(Map<?,?>)original.get("screen_free");
        assertEquals(100.0,(Double)scored.get("changed"),1e-12);
        assertEquals(-60.0,(Double)scored.get("rerank_low"),1e-12);
        rows.add(rows.getFirst());
        assertThrows(IllegalArgumentException.class,()->year(2024,200,rows,labels));
    }
}
