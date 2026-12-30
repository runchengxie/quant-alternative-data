package filings.us;

import static org.junit.jupiter.api.Assertions.*;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.Map;
import java.util.Set;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import java.util.zip.ZipOutputStream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class SubmissionLinksTest {
    private static final String A="0000000001", B="0000000002", X="0000000099-18-000111";
    private static final String RECENT="""
            {"accessionNumber":["0000000099-18-000111"],"reportDate":["2017-12-31"],
             "form":["10-K"],"filingDate":["2018-05-31"],"acceptanceDateTime":["2018-06-01T02:00:00Z"]}
            """;
    private static final String MAIN="{\"cik\":\"1\",\"filings\":{\"recent\":"+RECENT+",\"files\":[]}}";
    private static final String OLD="CIK"+B+"-submissions-001.json";
    private static final String OTHER="{\"cik\":\"2\",\"filings\":{\"recent\":"+RECENT
            .replace(X,"0000000003-17-000001")+",\"files\":[{\"name\":\""+OLD+"\"}]}}";

    @Test void doNotNormalizeInvalidOrNonstandardDates() {
        for (String date: new String[]{"2018-02-30","20180531","2018-W22-4","2017-12-31"}) {
            assertNull(new SubmissionLinks.Release("10-K","2017-12-31",date,"2018-06-01T02:00:00Z").publicDay());
        }
        for (String clock: new String[]{"","2018-05-31T24:00:00Z","2018-06-01T02:00:00+00:00",
                                        "2018-06-01T02:00:00.0000001Z","2018-06-01T03:00:60Z"}) {
            assertNull(new SubmissionLinks.Release("10-K","2017-12-31","2018-05-31",clock).publicDay());
        }
    }

    private ZipFile input(Path file,Map<String,String> data) throws IOException {
        try (var z = new ZipOutputStream(Files.newOutputStream(file))) {
            for (var e:data.entrySet()) {
                z.putNextEntry(new ZipEntry(e.getKey()));
                z.write(e.getValue().getBytes(java.nio.charset.StandardCharsets.UTF_8));
                z.closeEntry();
            }
        }
        return new ZipFile(file.toFile());
    }

    @Test void readBothPagesAndUseEasternDate(@TempDir Path dir) throws Exception {
        try (var file=input(dir.resolve("a.zip"), Map.of("CIK"+A+".json", MAIN, "CIK"+B+".json",OTHER, OLD,RECENT))) {
            var scan=SubmissionLinks.scan(file,Set.of(X),dir.resolve("STOP"));
            assertEquals(3,scan.counts().get("files"));
            assertEquals(2,scan.rows().get(X).size());
            var clocks=SubmissionLinks.clocks(scan,Map.of(X,Set.of(A)));
            assertEquals(Map.of(A,LocalDate.of(2018,5,31)),clocks.first());
            assertEquals(Set.of(X),clocks.multiple());
            assertTrue(clocks.conflicts().isEmpty());
        }
    }

    @Test void matchedHistoryUsesAllSelectedPagesAndHonorsStop(@TempDir Path dir) throws Exception {
        var name="CIK"+B+".json";
        var stop=dir.resolve("STOP");
        try (var file=input(dir.resolve("years.zip"),Map.of(name,MAIN.replace("\"1\"","\"2\""),
                OLD,RECENT.replace(X,"0000000003-17-000002")))) {
            var rows=SubmissionLinks.histories(file,Set.of(B),PairFilings.FORMS,stop);
            assertEquals(2,rows.get(B).size());
            assertThrows(IOException.class,()->SubmissionLinks.histories(file,Set.of(A),PairFilings.FORMS,stop));
            Files.createFile(stop);
            assertThrows(IOException.class,()->SubmissionLinks.histories(file,Set.of(B),PairFilings.FORMS,stop));
        }
    }

    @Test void matchedHistoryRejectsMissingPagesAndChangingDates(@TempDir Path dir) throws Exception {
        var name="CIK"+B+".json";
        var stop=dir.resolve("STOP");
        try (var file=input(dir.resolve("missing.zip"),Map.of(name,OTHER))) {
            assertThrows(IOException.class,()->SubmissionLinks.histories(file,Set.of(B),PairFilings.FORMS,stop));
        }
        var other=MAIN.replace("\"1\"","\"2\"");
        try (var file=input(dir.resolve("conflicting.zip"),Map.of(name,other,OLD,RECENT.replace("05-31","06-01")))) {
            assertThrows(IOException.class,()->SubmissionLinks.histories(file,Set.of(B),PairFilings.FORMS,stop));
        }
    }

    @Test void doNotUseASecondFilerWithConflictingClock(@TempDir Path dir) throws Exception {
        try (var file=input(dir.resolve("a.zip"), Map.of("CIK"+A+".json", MAIN,
                "CIK"+B+".json",OTHER, OLD,RECENT.replace("02:00","05:00")))) {
            var scan=SubmissionLinks.scan(file,Set.of(X),dir.resolve("STOP"));
            var clocks=SubmissionLinks.clocks(scan,Map.of(X,Set.of(A,B)));
            assertTrue(clocks.first().isEmpty());
            assertEquals(Set.of(A,B),clocks.conflicts());
        }
    }

    @Test void requireDirectoryAndCheckForStop(@TempDir Path dir) throws Exception {
        Path stop=dir.resolve("STOP");
        try (var file=input(dir.resolve("c.zip"), Map.of("CIK"+A+".json", MAIN,
                "placeholder.txt","1234567890ABCDEF"))) {
            assertThrows(IOException.class,()->SubmissionLinks.scan(file,Set.of(X),stop));
        }
        try (var file=input(dir.resolve("a.zip"), Map.of(OLD,RECENT))) {
            assertThrows(IOException.class,()->SubmissionLinks.scan(file,Set.of(X),stop));
        }
        try (var file=input(dir.resolve("q.zip"),Map.of("CIK"+A+".json", MAIN, OLD,RECENT))) {
            var data=SubmissionLinks.scan(file,Set.of(X),stop);
            var clock=SubmissionLinks.clocks(data,Map.of(X,Set.of(A)));
            assertEquals(Set.of(X),data.unresolved());
            assertEquals(Set.of(A),clock.conflicts());
            assertTrue(clock.multiple().isEmpty());
        }
        try (var file=input(dir.resolve("same.zip"),Map.of("CIK"+B+".json",MAIN.replace("\"1\"","\"2\""),OLD,RECENT))) {
            var data=SubmissionLinks.scan(file,Set.of(X),stop);
            assertTrue(data.unresolved().isEmpty());
            assertEquals(1,data.counts().get("orphan_repeats"));
            assertEquals(0,data.counts().get("duplicates"));
        }
        try (var file=input(dir.resolve("b.zip"), Map.of("CIK"+A+".json", MAIN))) {
            Files.createFile(stop);
            assertThrows(IOException.class,()->SubmissionLinks.scan(file,Set.of(X),stop));
        }
    }
}
