package filings.cash;

import static org.junit.jupiter.api.Assertions.*;

import filings.us.SubmissionLinks.Clocks;
import java.nio.file.Path;
import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class JointReportsTest {
    private static CashEntry entry(int n, int year) {
        return new CashEntry("US",year,"000000000"+n,"11",n==1,"reported",
                14L,24L,500L,3L,-4L,1L,20L,600L,null,null);
    }

    @Test void censorFutureLabelWithoutChangingCurrentFormation() {
        var rows=new ArrayList<CashEntry>();
        for (int y=2016;y<=2024;y++) for(int n=1;n<=5;n++) rows.add(entry(n,y));
        var clocks=new Clocks(Map.of("0000000001", LocalDate.of(2022,5,31)),Set.of(), Set.of("joint"));
        var policy=JointReports.select(rows,clocks,"dated");
        var windows=CashForecast.windows(policy);
        assertEquals(5,windows.get(3).paired().size());     // FY19 outcomes end on 31 May 2021
        assertEquals(5,windows.get(4).formed().size());     // FY20 retains all features
        assertEquals(4,windows.get(4).formed().stream().filter(r->r.entry().hasNext()).count());
        assertTrue(windows.get(4).paired().isEmpty());       // now below five observed peers
        assertEquals(4,windows.get(5).entrants().size());
        assertTrue(windows.get(5).formed().isEmpty());
        assertEquals(5,CashForecast.windows(rows).get(4).paired().size());
    }

    @Test void preserveTheOriginalExclusionAndQuarantineConflicts() {
        var rows=List.of(entry(1,2016),entry(2,2016),entry(3,2016));
        var clocks=new Clocks(Map.of("0000000001", LocalDate.of(2021,6,1)),
                Set.of("0000000002"),Set.of("joint","diff"));
        assertEquals(rows.subList(1,3),JointReports.select(rows,clocks,"legacy"));
        assertEquals(List.of(entry(3,2016)),JointReports.select(rows,clocks,"ever"));
        assertEquals(List.of(entry(1,2016),entry(3,2016)),JointReports.select(rows,clocks,"dated"));
        assertThrows(IllegalArgumentException.class,()->JointReports.select(rows,clocks,"other"));
    }

    @Test void neverEchoPrivatePathsOnInvalidInput(@TempDir Path p) {
        var out=new ByteArrayOutputStream();
        var err=new ByteArrayOutputStream();
        String file=p.resolve("sensitive").toString();
        assertNotEquals(0,JointReports.run(new String[]{"us-joint",file,file,file,file,file},
                new PrintStream(out),new PrintStream(err)));
        assertEquals(0,out.size());
        assertFalse(err.toString().contains("sensitive"));
    }
}
