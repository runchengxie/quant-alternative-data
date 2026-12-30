package filings.rd;

import static org.junit.jupiter.api.Assertions.*;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class SelectionAuditTest {
    @Test void onlyPinnedInputsBeforeProcessing(@TempDir Path folder) throws Exception {
        var data=Files.writeString(folder.resolve("data"),"sensitive fake record");
        var buffer=new ByteArrayOutputStream();
        var output=new PrintStream(buffer);
        assertEquals(2,SelectionAudit.run(new String[]{"rd-selection",data.toString(),data.toString()},output,output));
        assertFalse(buffer.toString().contains("sensitive"));
        assertEquals(0,SelectionAudit.run(new String[]{"rd-selection","--help"},output,output));
        assertTrue(buffer.toString().contains("REPORTS.json"));
    }

    @Test void cutoffAndAdditionalPattern() {
        var fields=new HashMap<String,String>();
        fields.put("status","ok");
        fields.put("url","https://static.cninfo.com.cn/finalpage/2023-05-31/1.pdf");
        fields.put("heading_page","0");
        fields.put("nearby_page","0");
        fields.put("outlook_page","1");
        assertEquals("added",SelectionAudit.classify(fields,2022));
        fields.put("nearby_page","3");
        assertEquals("original",SelectionAudit.classify(fields,2022));
        fields.put("status","blank");
        assertEquals("unreadable",SelectionAudit.classify(fields,2022));
        fields.put("url","https://static.cninfo.com.cn/finalpage/2023-06-01/1.PDF");
        assertEquals("late",SelectionAudit.classify(fields,2022));
        assertThrows(IllegalArgumentException.class,()->SelectionAudit.classify(fields,2021));
    }

    @Test void pilotExcludesEveryYearAndDuplicateKeysFail() throws Exception {
        String example="""
                {"code":"000007","year":"2022","exchange":"SZ","status":"blank","group":"pilot",
                "url":"https://static.cninfo.com.cn/finalpage/2023-05-01/1.pdf"}
                """;
        var inputs=SelectionAudit.index(("["+example+"]").getBytes(StandardCharsets.UTF_8));
        assertEquals("pilot",inputs.category("000007.SZ",2024));
        assertEquals("unmatched",inputs.category("000008.SZ",2024));
        assertThrows(IllegalArgumentException.class,()->inputs.category("000007.SH",2024));
        assertThrows(IllegalArgumentException.class,()->SelectionAudit.index(
                ("["+example+","+example+"]").getBytes(StandardCharsets.UTF_8)));
        assertThrows(IOException.class,()->SelectionAudit.index(
                "[{\"code\":1,\"code\":2}]".getBytes(StandardCharsets.UTF_8)));
    }
}
