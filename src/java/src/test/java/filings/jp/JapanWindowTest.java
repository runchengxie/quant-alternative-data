package filings.jp;

import static org.junit.jupiter.api.Assertions.*;

import java.io.StringWriter;
import java.time.LocalDate;
import java.util.Map;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.junit.jupiter.api.Test;

class JapanWindowTest {
    private static final String ANNUAL = """
        {"docID":"S1234567","docTypeCode":"120","edinetCode":"E00001","secCode":"123A0",
         "ordinanceCode":"010","formCode":"030000","parentDocID":null,
         "submitDateTime":"2023-06-30 09:00","periodStart":"2022-04-01","periodEnd":"2023-03-31",
         "xbrlFlag":"1","pdfFlag":"1","withdrawalStatus":"0","disclosureStatus":"0",
         "docInfoEditStatus":"0"}""";
    private static final String CORRECTION = """
        {"docID":"S2000001","docTypeCode":"130","edinetCode":"E00001","secCode":null,
         "periodStart":null,"periodEnd":null,"parentDocID":"S1234567",
         "submitDateTime":"2024-06-29 09:00"}""";

    private static String run(String rows) throws Exception {
        var data = new JapanWindow(Map.of("E00001","123A0"));
        String json = "{\"metadata\":{},\"results\":[" + rows + "]}";
        try (var parser = JapanWindow.JSON.createParser(json)) {
            data.load(LocalDate.of(2023,6,30), parser);
        }
        var text = new StringWriter();
        data.output(new CSVPrinter(text, CSVFormat.DEFAULT));
        return text.toString().strip();
    }

    @Test void day91AndCorrectionAtDay365() throws Exception {
        assertTrue(run(ANNUAL+","+CORRECTION).endsWith(
                "2023-06-30,09:00,pre_close,2024-06-29,true,true,false,true,true,true"));
        assertTrue(run(ANNUAL+","+CORRECTION.replace("06-29","06-30"))
                .endsWith("true,true,false,true,true,false"));
        assertTrue(run(ANNUAL+","+CORRECTION.replace("E00001","E00002"))
                .endsWith("2023-06-30,09:00,pre_close,,true,true,false,true,true,false"));
    }

    @Test void twoPeriodsOrEditedParentLoseTheUniqueFlag() throws Exception {
        String other = ANNUAL.replace("1234567","1234568").replace("03-31","03-30");
        assertEquals(2, run(ANNUAL+","+other).lines()
                .filter(s -> s.endsWith(",false,false,false,false,false,false")).count());
        String metadata = ANNUAL.replace("Status\":\"0\"}", "Status\":\"1\"}");
        assertTrue(run(ANNUAL+","+metadata).endsWith(",false,false,false,false,false,false"));
        assertThrows(IllegalArgumentException.class, () -> run(ANNUAL+","+ANNUAL));
    }

    @Test void matchBothIdentifiersAndRejectRepeatedKeys() throws Exception {
        assertEquals(3, run(ANNUAL.replace("123A0","123B0")).lines().count());
        assertEquals(3, run(ANNUAL.replace("06-30","07-01")).lines().count());
        assertThrows(com.fasterxml.jackson.core.JsonParseException.class,
                     () -> run(ANNUAL.replaceFirst("\\{","{\"docID\":\"different\",")));
    }

    @Test void openingClosingAndWeekendBoundaries() {
        for (var test : new String[][]{{"2023","08:59","pre_open"},{"2023","09:00","pre_close"},
                {"2023","15:00","after"},{"2024","11:00","weekend"},{"2025","15:29","pre_close"},
                {"2025","15:30","after"}}) {
            var e = new JapanWindow.Event("S1234567","E00001","123A0",null,test[0]+"-03-31",
                    null,LocalDate.parse(test[0]+"-06-30"), java.time.LocalTime.parse(test[1]));
            assertEquals(test[2],e.clock(true));
            assertEquals("",e.clock(false));
        }
    }

    @Test void repeatedCorrectionsAndRejectionReasonsSurviveExport() throws Exception {
        assertTrue(run(ANNUAL+","+CORRECTION+","+CORRECTION+","+CORRECTION).lines().toList()
                .contains("links,0,0,0,1,1,0,2,1"));
        assertTrue(run(ANNUAL+","+CORRECTION.replace("E00001","E00002"))
                .contains("links,0,1,0,0,0,0,0,0"));
        assertTrue(run(ANNUAL+","+CORRECTION.replace("2024-06-29 09:00","2023-06-30 08:59"))
                .contains("links,0,0,1,0,0,0,0,0"));
    }
}
