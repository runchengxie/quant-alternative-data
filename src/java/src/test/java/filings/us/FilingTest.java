package filings.us;

import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import org.junit.jupiter.api.Test;
import static filings.us.Statements.Metric.*;
import static org.junit.jupiter.api.Assertions.*;

class FilingTest {
    private static final LocalDate YEAR = LocalDate.of(2020,12,31);
    private static final String FIRST = "0000000007-21-000001";
    private static final String SECOND = "0000000007-21-000002";
    private static final Filing BASE = new Filing(FIRST, "10-K", YEAR, LocalDate.parse("2021-05-31"),
            Instant.parse("2021-06-01T03:59:59Z"), true);

    @Test void easternCutoffAndNoPostCutoffSelection() {
        var late = new Filing(SECOND, "10-K", YEAR, BASE.filed(), BASE.accepted().plusSeconds(1), true);
        assertTrue(BASE.inWindow());
        assertFalse(late.inWindow());
        assertEquals("outside_window", Filing.select(List.of(late)).status());
        assertEquals(BASE, Filing.select(List.of(BASE, late)).filing());
        assertFalse(new Filing(SECOND, "10-K", YEAR, BASE.filed().plusDays(1), BASE.accepted(), true).inWindow());
        assertFalse(new Filing(SECOND, "10-K", YEAR, YEAR, BASE.accepted(), true).inWindow());
        assertEquals("non_xbrl", Filing.select(List.of(
                new Filing(FIRST, "10-K", YEAR, BASE.filed(), BASE.accepted(), false))).status());
    }

    @Test void anAmendmentDoesNotReplaceTheOriginal() {
        var change = new Filing(SECOND, "10-K/A", YEAR, BASE.filed(), BASE.accepted(), true);
        assertEquals("missing", Filing.select(List.of(change)).status());
        assertEquals(new Filing.Choice("original", BASE, 1), Filing.select(List.of(change, BASE)));
        var another = new Filing(SECOND, "10-K", YEAR, BASE.filed(), BASE.accepted(), true);
        assertEquals("ambiguous", Filing.select(List.of(BASE, another)).status());
    }

    private static void add(Statements s, Statements.Metric m, String start, String amount) {
        s.add(m, start, "2020-12-31", "2021-05-31", "2020", "FY", new BigDecimal(amount));
    }

    @Test void onlyAnnualFlowsAndYearEndStocks() {
        var s = new Statements(BASE);
        add(s, PROFIT, "2020-10-01", "10");
        add(s, OCF, "2019-01-01", "12");
        add(s, ASSETS, "2020-01-01", "40");
        s.add(RD, "2020-01-01", "2020-12-31", "2022-04-05", "2021", "FY", BigDecimal.TEN);
        for (var key : Statements.Metric.values()) assertNull(s.get(key));
        add(s, ASSETS, null, "45");
        add(s, OCF, "2020-01-01", "0");
        add(s, PROFIT, "2020-01-01", "-21");
        assertEquals(new BigDecimal("45"),s.get(ASSETS));
        assertEquals(BigDecimal.ZERO,s.get(OCF));
        assertEquals(new BigDecimal("-21"),s.get(PROFIT));
        assertNull(s.get(RD));
    }

    @Test void conflictDoesNotDisappearOnAThirdOccurrence() {
        var s = new Statements(BASE);
        add(s, REVENUE, "2020-01-01", "50");
        add(s, REVENUE, "2020-01-01", "50.00");
        assertEquals(new BigDecimal("50"),s.get(REVENUE));
        add(s, REVENUE, "2020-01-01", "55");
        add(s, REVENUE, "2020-01-01", "50");
        assertNull(s.get(REVENUE));
        assertEquals("REVENUE",s.conflicts());
    }

    @Test void dateModesAndDuplicateKeys() {
        assertEquals(new Snapshot.Flags(false,false), Snapshot.Flags.of(YEAR,"","2021-03-31"));
        assertEquals(new Snapshot.Flags(true,false), Snapshot.Flags.of(YEAR,"2021-03-31",""));
        assertEquals(new Snapshot.Flags(true,false), Snapshot.Flags.of(YEAR,"2021-03-31","2022-04-01"));
        assertEquals(new Snapshot.Flags(true,false), Snapshot.Flags.of(YEAR,"2021-03-31","2021-03-30"));
        assertEquals(new Snapshot.Flags(true,true), Snapshot.Flags.of(YEAR,"2021-05-31","2021-05-31"));
        assertEquals(new Snapshot.Flags(false,false), Snapshot.Flags.of(YEAR,"2021-06-01","2021-06-01"));
        var keys = new Snapshot.Unique<String, Integer>();
        for (int i=0;i<3;i++) keys.put("2020", i);
        assertTrue(keys.rows.isEmpty());
    }
}
