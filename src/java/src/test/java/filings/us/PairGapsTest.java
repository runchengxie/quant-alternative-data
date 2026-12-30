package filings.us;

import static filings.us.PairFilings.*;
import static filings.us.Statements.Metric.*;
import static org.junit.jupiter.api.Assertions.*;

import filings.model.ProfitPairs;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.time.Month;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class PairGapsTest {
    private static final LocalDate END=LocalDate.parse("2025-12-31");
    private static final String FIRST="0000000001-26-000001", SECOND="0000000001-26-000002";
    private static final Filing LATE=new Filing(FIRST,"10-K",END,LocalDate.parse("2026-08-31"),
            Instant.parse("2026-09-01T03:59:59Z"),true);

    private static SubmissionLinks.Release release(Filing f) {
        return new SubmissionLinks.Release(f.form(),f.report().toString(),f.filed().toString(),f.accepted().toString());
    }

    @Test void aDifferentVerificationMonthIsExplicitAndCannotMoveMayFacts() {
        var early = new Filing(SECOND,"10-K",END,LocalDate.parse("2026-05-31"),
                Instant.parse("2026-06-01T03:59:59Z"),true);
        var tooLate = new Filing(SECOND,"10-K",END,LATE.filed(),LATE.accepted().plusSeconds(1),true);
        assertFalse(LATE.inWindow());
        assertTrue(LATE.inWindow(Month.AUGUST));
        assertThrows(IllegalArgumentException.class,()->LATE.inWindow(Month.JUNE));
        assertFalse(tooLate.inWindow(Month.AUGUST));
        var company=new SecPanel.Issuer("1234","verified",Map.of(FIRST,LATE,SECOND,early));
        var all=Map.of(FIRST,release(LATE),SECOND,release(early));
        var study=lookup(2025,company,all);
        assertEquals(early,study.may().filing());
        assertEquals(early,study.used().filing());
        assertEquals("ambiguous",Filing.select(List.of(LATE,early),Month.AUGUST).status());
        assertThrows(IllegalArgumentException.class,()->lookup(2025,company,Map.of(SECOND,release(early))));
        var lateOnly=lookup(2025,new SecPanel.Issuer("1234","verified",Map.of(FIRST,LATE)),
                Map.of(FIRST,release(LATE)));
        assertEquals("outside_window",lateOnly.may().status());
        assertEquals("original",lateOnly.used().status());
    }

    private static void fact(Statements st,Statements.Metric column,int value) {
        st.add(column,column==ASSETS ? null : "2025-01-01",END.toString(),LATE.filed().toString(),
                "2025","FY",BigDecimal.valueOf(value));
    }

    @Test void lateAmountsRemainAbsentFromTheOriginalStudy() {
        var early=new Statements(LATE);
        var later=new Statements(LATE,Month.AUGUST);
        for (var st:List.of(early,later)) {
            fact(st,PROFIT,0);
            fact(st,ASSETS,100);
        }
        assertNull(early.get(PROFIT));
        var choice=Filing.select(List.of(LATE),Month.AUGUST);
        assertEquals(new Result("known",0L),resolve(choice,later));
        fact(later,PROFIT,1);
        assertEquals("conflict",resolve(choice,later).reason());
        var missing=new Statements(LATE,Month.AUGUST);
        assertEquals("neither",resolve(choice,missing).reason());
        fact(missing,ASSETS,0);
        assertEquals("profit",resolve(choice,missing).reason());
        fact(missing,PROFIT,-7);
        assertEquals("nonpositive",resolve(choice,missing).reason());
    }

    private static int mark(String form,String close,String accepted) {
        return notice(new SubmissionLinks.Release(form,close,"2026-05-31",accepted),2025);
    }

    @Test void noticesAreOnlyEvidenceForThatIssuerAndThoseDates() {
        var in="2026-06-01T03:59:59Z";
        assertEquals(LISTING,mark("25-NSE","",in));
        assertEquals(0,mark("25","","2026-06-01T04:00:00Z"));
        assertEquals(REGISTRATION,mark("15-12G","",in));
        assertEquals(0,mark("15-12G/A","",in));
        assertEquals(DELAY,mark("NT 10-K","2025-12-31",in));
        assertEquals(0,mark("NT 10-K","2024-12-31",in));
        assertEquals(SHIFT,mark("10-K","2025-12-30",in));
        assertEquals(SHIFT,mark("10-KT","2025-12-31",in));
        assertEquals(FOREIGN,mark("20-F","2026-03-31",in));
        assertEquals(0,mark("40-F","2026-04-01",in));
        assertEquals(0,mark("10-K","2025-12-31",in));
        var counts=PairGaps.zeros(7);
        PairGaps.mark(counts,REGISTRATION|LISTING|SHIFT);
        assertEquals(List.of(1,1,1,1,0,1,0),counts);
    }

    @Test void oneNewMemberDoesNotNecessarilyGiveANewPair() {
        var pair=new ProfitPairs.Pair(2024,new ProfitPairs.Side("A",null),new ProfitPairs.Side("B",null));
        var early=new Result("outside_window",null);
        var late=new Result("known",7L);
        var absent=new Result("missing",null);
        var a=new Member(early,late,DELAY,"A1");
        var b=new Member(absent,absent,REGISTRATION,"");
        var data=Map.of(new Key("A",2025),a,new Key("B",2025),b);
        var row=PairGaps.annual(2024,List.of(pair),data);
        assertEquals(List.of(0,0,0,0,0,1),row.get("may"));
        assertEquals(List.of(0,0,0,0,1,0),row.get("august"));
        assertEquals(List.of(2,1,0,0,1,0,0),row.get("unresolved"));
        var changed=new Member(absent,late,REGISTRATION,"");
        var bad=Map.of(new Key("A",2025),a,new Key("B",2025),changed);
        assertThrows(IllegalArgumentException.class,()->PairGaps.annual(2024,List.of(pair),bad));
    }
}
