package filings.exits;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;
import static filings.exits.ExitWindow.*;
import static org.junit.jupiter.api.Assertions.*;

class ExitWindowTest {
    private static final LocalDate START = LocalDate.of(2019,6,3);
    private static final LocalDate END = LocalDate.of(2020,6,1);
    private static final Key KEY = new Key("000001.SZ", END);
    private static final BigDecimal TEN = BigDecimal.TEN, ONE = BigDecimal.ONE;
    private static final BigDecimal NINE = new BigDecimal("9"), ELEVEN = new BigDecimal("11");

    Position position(Double original, LocalDate delist) {
        return new Position("cash",2018, KEY, Side.high,START,10, original, START.minusYears(1), delist);
    }

    Quote at(int offset, BigDecimal price) {
        return new Quote(offset, END.plusDays(offset),true,ONE,price,price,price,ONE,ELEVEN,NINE);
    }

    List<Quote> gap(int first) {
        var days = new ArrayList<Quote>();
        for (int i=0; i<=DAYS; i++) {
            if (i>=first) days.add(at(i,TEN));
            else days.add(new Quote(i,END.plusDays(i),false,null,null,null,null,ONE,ELEVEN,NINE));
        }
        return days;
    }

    @Test void noBackfillOrDelistingRecovery() {
        var p = position(null, END);
        var x = check(p,gap(1));
        assertEquals(Identity.delisted_by_target,x.identity());
        assertNull(x.delayed());
        assertEquals(Reason.no_row,x.reason());
        var before = check(position(null,END.plusDays(11)),gap(10));
        assertEquals(Identity.delisted_in_window,before.identity());
        assertEquals(10,before.delayed().offset());
        assertEquals(0,before.delayed().change(p));
        assertNull(before.position().original());
        assertNull(check(position(null,END.plusDays(10)),gap(10)).delayed());
    }

    @Test void missingIdentityOrRelistingCannotCreateAnObservation() {
        var a = new Position("rd",2018,KEY,Side.low,START,10,null,null,null);
        var b = new Position("rd",2018,KEY,Side.low,START,10,null,START.plusDays(1),null);
        assertEquals(Identity.unknown, check(a,gap(1)).identity());
        assertEquals(Identity.changed_listing, check(b,gap(1)).identity());
        assertNull(check(a,gap(1)).delayed());
        assertNull(check(b,gap(1)).delayed());
    }

    @Test void limitIsDirectionalAndUnknownIsDistinct() {
        assertEquals(Limit.one_price,at(0,NINE).risk(Side.high));
        assertEquals(Limit.one_price,at(0,ELEVEN).risk(Side.low));
        assertEquals(Limit.away,at(0,ELEVEN).risk(Side.high));
        assertEquals(Limit.away,at(0,NINE).risk(Side.low));
        assertEquals(Limit.unknown,at(0,ONE).risk(Side.high));
        assertEquals(Limit.at_limit,new Quote(0,END,true,ONE,NINE,TEN,NINE,ONE,ELEVEN,NINE).risk(Side.high));
        assertEquals(Limit.unknown,new Quote(0,END,true,ONE,NINE,TEN,NINE,ONE,null,NINE).risk(Side.high));
    }

    @Test void keepsTheMarketGapSeparateFromMissingInputs() {
        assertEquals(Reason.close,at(0,null).reason());
        assertEquals(Reason.volume,new Quote(0,END,true,null,TEN,TEN,TEN,ONE,ELEVEN,NINE).reason());
        assertEquals(Reason.factor,new Quote(0,END,true,ONE,TEN,TEN,TEN,null,ELEVEN,NINE).reason());
        assertEquals(Reason.observed,check(position(0.0,null),List.of(at(0,TEN))).reason());
        assertThrows(IllegalArgumentException.class,()->check(position(0.01,null),List.of(at(0,TEN))));
    }

    @Test void twentySessionLimitAndMissingDayAreEnforced() {
        var p = position(null,null);
        assertNull(check(p,gap(21)).delayed());
        assertEquals(20,check(p,gap(20)).delayed().offset());
        var rows = gap(1);
        rows.set(3,at(2,TEN));
        assertThrows(IllegalArgumentException.class,()->check(p,rows));
        assertThrows(IllegalArgumentException.class,()->check(p,gap(21).subList(0,20)));
        assertThrows(IllegalArgumentException.class,()->check(p,gap(0)));
    }
}
