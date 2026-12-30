package filings.jp;

import static filings.jp.JapanReviews.*;
import static org.junit.jupiter.api.Assertions.*;
import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class JapanReviewsTest {
    static Filing filed(int year, int day, String changed) {
        return new Filing("E10000", LocalDate.of(year,3,31), LocalDate.of(year,6,day),
                changed == null ? null : LocalDate.parse(changed));
    }

    @Test void useRealJuneDatesAndKeepBothEndpoints() {
        var current = filed(2023,24,"2024-06-30");
        var last = filed(2022,17,"2023-06-30");
        assertEquals("E10000|1111",compare(current,last).row());
        assertEquals("E10000|0000",compare(filed(2023,23,"2024-07-01"),
                filed(2022,17,"2023-07-01")).row());
        assertEquals("E10000|0101",compare(filed(2023,23,"2023-07-01"),filed(2022,16,null)).row());
        assertThrows(IllegalArgumentException.class,()->compare(filed(2023,28,"2023-06-30"),last));
        assertThrows(IllegalArgumentException.class,()->compare(current,filed(2020,20,null)));
    }

    @Test void splitAllEqualRatiosAndUseThePooledRateForAnEmptyBucket() {
        var training = List.of(new Case("a",0,0,0,1),new Case("b",0,0,0,0),
                new Case("c",1,1,0,1),new Case("d",1,1,0,0),new Case("e",1,1,0,1),new Case("f",1,1,1,0));
        var test = new ArrayList<Case>();
        for (int i=0; i<23; i++) test.add(new Case("s"+i,i%2,i%3==1?1:0,0,0));
        var picks = allocate(training,test,"both",2);
        assertTrue(picks.stream().allMatch(s->s.probability().equals(new Rate(2,4))
                && s.weight().equals(new Rate(2,23))));
        var weights = new java.util.HashMap<String,Rate>();
        for (var p : picks) weights.put(p.target().issuer(),p.weight());
        var data = measure(picks,weights,2);
        assertEquals(0.25, data.get("loss"));
        assertNull(data.get("recall"));
        assertEquals(0.0,data.get("replaced"));
        assertThrows(IllegalArgumentException.class,()->allocate(training,test,"both",24));
        assertThrows(IllegalArgumentException.class,()->allocate(List.of(),test,"both",2));
    }

    @Test void firstAndSecondBlocksHaveDifferentProbabilities() {
        var training = List.of(new Case("a",0,0,0,1),new Case("b",0,0,0,0),
                new Case("c",1,1,1,1),new Case("d",1,1,0,1));
        var picks = allocate(training,List.of(new Case("A",0,0,0,1),new Case("B",1,1,0,0),
                new Case("C",0,0,0,0)),"both",2);
        assertEquals("B|3/4|1/1",picks.getFirst().row());
        assertEquals(new Rate(1,2),picks.getLast().weight());
        var metrics = measure(picks,Map.of("A",new Rate(1,1),"B",new Rate(0,1),"C",new Rate(1,1)),2);
        assertEquals(25.0,metrics.get("precision"));
        assertEquals(50.0,metrics.get("recall"));
        assertEquals(50.0,metrics.get("replaced"));
    }

    @Test void doNotEchoOrReadAlternateSnapshots(@TempDir Path folder) throws Exception {
        var file=Files.writeString(folder.resolve("other.csv"),"private-test-record");
        var bytes=new ByteArrayOutputStream();
        try (var stream=new PrintStream(bytes)) {
            assertEquals(2,run(new String[]{"jp-reviews",file.toString()},stream,stream));
            assertEquals(0,run(new String[]{"jp-reviews","--help"},stream,stream));
            assertFalse(bytes.toString().contains("private-test-record"));
            assertFalse(bytes.toString().contains("other.csv"));
        }
    }
}
