package filings.jp;

import static java.nio.charset.StandardCharsets.UTF_8;
import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayOutputStream;
import java.math.BigInteger;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;
import org.junit.jupiter.api.Test;

class JapanStatementsTest {
    static final JapanStatements.Report REPORT = new JapanStatements.Report(
            "S1234567","E12345","2022-04-01","2023-03-31","2023-06-30");

    static String context(String type, String period, boolean standalone) {
        String dimension = standalone ? """
            <scenario><xbrldi:explicitMember dimension="jppfs_cor:ConsolidatedOrNonConsolidatedAxis">jppfs_cor:NonConsolidatedMember</xbrldi:explicitMember></scenario>""" : "";
        return """
            <context id="%s"><entity><identifier scheme="http://disclosure.edinet-fsa.go.jp">E12345-000</identifier></entity>
            <period>%s</period>%s</context>
            """.formatted(type,period,dimension);
    }

    static String dei(String name, String value) {
        return "<jpdei_cor:"+name+"DEI contextRef=\"FilingDateInstant\">"+value+"</jpdei_cor:"+name+"DEI>";
    }

    static String xml(boolean group) {
        String suffix = group ? "" : "_NonConsolidatedMember";
        return """
             <xbrl xmlns="http://www.xbrl.org/2003/instance"
               xmlns:xbrldi="http://xbrl.org/2006/xbrldi"
               xmlns:iso4217="http://www.xbrl.org/2003/iso4217"
               xmlns:jppfs_cor="http://disclosure.edinet-fsa.go.jp/taxonomy/jppfs/2022-01-01/jppfs_cor"
               xmlns:jpdei_cor="http://disclosure.edinet-fsa.go.jp/taxonomy/jpdei/2022-01-01/jpdei_cor">
             <unit id="JPY"><measure>iso4217:JPY</measure></unit>
             """ + context("FilingDateInstant","<instant>2023-06-30</instant>",false)
               + context("CurrentYearInstant"+suffix,"<instant>2023-03-31</instant>",!group)
               + context("CurrentYearDuration"+suffix,
                    "<startDate>2022-04-01</startDate><endDate>2023-03-31</endDate>",!group)
               + dei("EDINETCode","E12345") + dei("AmendmentFlag","false")
               + dei("CurrentFiscalYearStartDate","2022-04-01") + dei("CurrentFiscalYearEndDate","2023-03-31")
               + dei("AccountingStandards","Japan GAAP")
               + dei("WhetherConsolidatedFinancialStatementsArePrepared",Boolean.toString(group))
               + """
             <jppfs_cor:Assets contextRef="CurrentYearInstant%s" unitRef="JPY" decimals="-3">9000</jppfs_cor:Assets>
             <jppfs_cor:ProfitLoss contextRef="CurrentYearDuration%s" unitRef="JPY" decimals="-3">-3000</jppfs_cor:ProfitLoss>
             <jppfs_cor:ProfitLoss contextRef="CurrentYearDuration%s" unitRef="JPY" decimals="-3">-3000</jppfs_cor:ProfitLoss>
             <jppfs_cor:NetCashProvidedByUsedInOperatingActivities contextRef="CurrentYearDuration%s" unitRef="JPY" decimals="-3">0</jppfs_cor:NetCashProvidedByUsedInOperatingActivities>
             </xbrl>
             """.formatted(suffix,suffix,suffix,suffix);
    }

    static JapanStatements.Statement read(String xml) throws Exception {
        return new JapanStatements(xml.getBytes(UTF_8)).decode(REPORT);
    }

    @Test void negativeProfitZeroCashAndTwoScopes() throws Exception {
        for (boolean group : new boolean[]{true,false}) {
            var data = read(xml(group));
            assertEquals(group,data.consolidated());
            assertEquals(BigInteger.valueOf(-3000),data.profit().value());
            assertEquals(BigInteger.ZERO,data.cash().value());
            assertEquals("-3",data.assets().decimals());
        }
        assertNull(read(xml(true).replace("Japan GAAP","IFRS")).profit());
        assertNull(read(xml(false).replace("jppfs_cor:Assets","jppfs_cor:NetAssets")).assets());
    }

    @Test void identityScopeDuplicatesAndMeasureMustMatch() {
        for (var pair : new String[][]{{"E12345-000","E12344-000"},{"iso4217:JPY","iso4217:USD"},
                {"2003/iso4217","2003/other"},{"2022-04-01","2022-04-02"},{"-3000","3000"},
                {"2023-03-31","2023-04-30"},{"2023-06-30","2023-07-01"},
                {"jppfs_cor:NonConsolidatedMember","jppfs_cor:DifferentMember"},
                {"jppfs/2022-01-01","other/2022-01-01"},{"9000","0"}}) {
            String invalid = xml(false).replaceFirst(pair[0],pair[1]);
            assertThrows(IllegalArgumentException.class,() -> read(invalid),pair[0]);
        }
        assertThrows(org.xml.sax.SAXParseException.class,() -> read("<!DOCTYPE xbrl>"+xml(true)));
    }

    static byte[] archive(String... paths) throws Exception {
        var bytes = new ByteArrayOutputStream();
        try (var out = new ZipOutputStream(bytes)) {
            for (var path : paths) {
                out.putNextEntry(new ZipEntry(path));
                out.write(xml(true).getBytes(UTF_8));
                out.closeEntry();
            }
        }
        return bytes.toByteArray();
    }

    @Test void onePublicInstanceWithoutExtraction() throws Exception {
        String path = "XBRL/PublicDoc/a_E12345-000_2023-03-31_01.xbrl";
        assertArrayEquals(xml(true).getBytes(UTF_8),JapanStatements.instance(
                archive(path,"XBRL/AuditDoc/check.xbrl"),REPORT));
        assertThrows(IllegalArgumentException.class, () -> JapanStatements.instance(
                archive(path,"../notes.xml"),REPORT));
        assertThrows(IllegalArgumentException.class, () -> JapanStatements.instance(
                archive(path,path.replace("_01","_02")),REPORT));
        assertThrows(IllegalArgumentException.class, () -> JapanStatements.instance(
                archive(path.replace("E12345","E12346")),REPORT));
    }
}
