package filings.cash;

import static org.junit.jupiter.api.Assertions.*;

import filings.cash.CashPrices.Firm;
import filings.cash.CashPrices.Tails;
import filings.model.RankRidge;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Random;
import java.util.stream.IntStream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class CashPricesTest {
    @TempDir Path folder;

    private static Firm firm(int id, String industry, Double price) {
        var entry = new CashEntry("CN",2020,String.format(Locale.ROOT,"60%04d.SH",id),industry,
                false,"reported",8L,5L,100L,4L,-1L,0L,null,null,null,price);
        var row = new CashForecast.Example(entry,0,0,0,0,0,0,null);
        return new Firm(row,new double[5],0,id,0);
    }

    @Test void formationNeverRequiresAnExitOrFutureAccounts() {
        var data = IntStream.rangeClosed(1,31).mapToObj(i -> firm(i,"sector",null)).toList();
        var tails = CashPrices.select(data,Firm::total);
        assertEquals(6,tails.width());
        assertEquals("600006.SH",tails.low().getLast().id());
        assertEquals("600026.SH",tails.high().getFirst().id());
        assertEquals(0,tails.nearTies());
        var tied = CashPrices.select(data.reversed(),r -> Math.floor((r.total()-1)/4));
        assertEquals(tails.low(),tied.low());
        assertEquals(tails.high(),tied.high());
        assertEquals(2,tied.nearTies());
        assertThrows(IllegalArgumentException.class,() -> CashPrices.select(data,Firm::base));
        assertThrows(IllegalArgumentException.class,() -> CashPrices.select(data.subList(0,29),Firm::total));
    }

    @Test void matchOnlyCommonIndustriesAndKeepMissingPricesInStress() {
        var low = List.of(firm(1,"A",.20),firm(2,"A",.40),firm(3,"B",.10),
                          firm(4,"B",.10),firm(5,"D",-.50),firm(6,"A",null));
        var high = List.of(firm(7,"A",.10),firm(8,"B",.20),firm(9,"B",.30),
                           firm(10,"B",.40),firm(11,"C",null),firm(12,"A",null));
        var row = new HashMap<String,Object>();
        CashPrices.prices(row,new Tails(low,high,0),r -> r.row().entry().twelveMonth());
        assertEquals(1,row.get("missing_low"));
        assertEquals(2,row.get("missing_high"));
        assertEquals(1./4-.30/5,(double)row.get("gross"),1e-14);
        assertEquals(.18,(double)row.get("after_cost"),1e-14);
        assertEquals((1.-2-.30-1)/6-.01,(double)row.get("adverse"),1e-14);
        assertEquals(2,row.get("industries"));
        assertEquals(3,row.get("support"));
        assertEquals((1*(-.20)+2*.20)/3,(double)row.get("within_gross"),1e-14);
        CashPrices.prices(row,new Tails(low,high,0),f -> null);
        assertNull(row.get("gross"));
        assertNull(row.get("after_cost"));
        assertNull(row.get("within_gross"));
        assertEquals(0,row.get("support"));
        assertEquals(-2.01,(double)row.get("adverse"),1e-14);
    }

    @Test void removeContemporaneousExposuresButRejectCollinearity() {
        var random = new Random(8205);
        var data = new ArrayList<Firm>();
        for (int i=1;i<=60;i++) {
            var entry = firm(i,"A",null).row().entry();
            var x = random.doubles(5).toArray();
            double z = random.nextDouble();
            var row = new CashForecast.Example(entry,z,random.nextDouble(),0,0,0,0,null);
            data.add(new Firm(row,x,0,2*z-.5*x[3]+.1*random.nextDouble(),0));
        }
        var residual = CashPrices.adjusted(data);
        assertEquals(0,data.stream().mapToDouble(residual).sum(),1e-11);
        assertEquals(0,data.stream().mapToDouble(r -> r.row().cash()*residual.applyAsDouble(r)).sum(),1e-11);
        for (int j=0;j<5;j++) {
            int k=j;
            assertEquals(0,data.stream().mapToDouble(r -> r.controls()[k]*residual.applyAsDouble(r)).sum(),1e-11);
        }
        assertThrows(IllegalArgumentException.class,
                () -> RankRidge.leastSquares(data,List.of(Firm::total,Firm::total),Firm::base));
    }

    @Test void controlsRequireIdenticalMembershipPricesAndIndustry() throws Exception {
        var entry = firm(1,"A",.4).row().entry();
        var window = new CashForecast.Window(2020,List.of(entry),List.of(),List.of(),null,0,List.of());
        var path = folder.resolve("cash-2020.jsonl");
        var good = """
                {"symbol":"600001.SH","industry":"A","size":10,"sales_yield":5,"margin":0.1,"growth":0.2,"momentum":-0.5,"three_month":null,"twelve_month":0.4}
                """;
        Files.writeString(path,good);
        assertEquals(0,MarketControls.ranks(folder,window).length);
        for (var s:List.of(good+good,good.replace("600001","600002"),good.replace(".4",".5"),
                good.replace("null","0"),good.replace("\"A\"","\"B\""),good.replace(":10",":0"),
                good.replace(":10",":null"),good.replace(":10",":1e400"),good.replace("growth","other"))) {
            Files.writeString(path,s);
            assertThrows(IllegalArgumentException.class,() -> MarketControls.ranks(folder,window));
        }
        Files.writeString(path,good.replace("momentum","size"));
        assertThrows(IOException.class,() -> MarketControls.ranks(folder,window));
    }
}
