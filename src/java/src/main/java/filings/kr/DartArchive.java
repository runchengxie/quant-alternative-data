package filings.kr;

import static filings.AuditValues.sealed;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonToken;
import com.fasterxml.jackson.core.StreamReadFeature;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.charset.Charset;
import java.nio.file.Path;
import java.time.OffsetDateTime;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.zip.ZipInputStream;

/** Read only the study's pinned annual exports. No HTTP, credentials or filesystem extraction. */
final class DartArchive {
    private DartArchive() {}

    static final JsonFactory JSON = JsonFactory.builder().enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build();
    static final String MANIFEST = "ba07f86005b84925e4bd9b93e84736ef62c8968783e9eddd1058f14f810bda5a";
    static final String URL = "https://engopendart.fss.or.kr/cmm/downloadFnlttZip.do?fl_nm=";
    static final Pattern ZIP = Pattern.compile("(201[6-9]|202[0-5])_4Q_(BS|PL|CF|CE)_[0-9]{14}_ENG\\.zip");
    private static final int MIB = 1024*1024;

    record File(String name, String digest) {}
    record Period(int year, String kind) {}

    private static Map<String,String> metadata(byte[] bytes) throws IOException {
        var result = new HashMap<String,String>();
        try (var p = JSON.createParser(bytes)) {
            if (p.nextToken()!=JsonToken.START_OBJECT) throw new IOException("Missing header");
            while (p.nextToken()!=JsonToken.END_OBJECT) {
                if (p.currentToken()!=JsonToken.FIELD_NAME) throw new IOException("Invalid key");
                String key = p.currentName();
                var type = p.nextToken();
                if (key.equals("bytes")) {
                    if (type!=JsonToken.VALUE_NUMBER_INT) throw new IOException("Expected length");
                } else if (type!=JsonToken.VALUE_STRING) {
                    p.skipChildren();
                    continue;
                }
                result.put(key,p.getText());
            }
            if (p.nextToken()!=null) throw new IOException("Unexpected trailer");
        }
        return result;
    }

    static Map<Period,File> inventory(byte[] manifest) throws IOException {
        var names = new HashMap<Period,File>();
        for (var e : metadata(manifest).entrySet()) {
            var m = ZIP.matcher(e.getKey());
            if (!m.matches() || !e.getValue().matches("[a-f0-9]{64}")) throw new IOException("Unknown export");
            var period = new Period(Integer.parseInt(m.group(1)),m.group(2));
            if (names.put(period,new File(e.getKey(),e.getValue()))!=null) throw new IOException("Duplicate export");
        }
        if (names.size()!=40) throw new IOException("Expected ten full years");
        return names;
    }

    static byte[] verified(Path root, Period period, File file) throws IOException {
        var meta = metadata(sealed(root.resolve(file.name()+".meta"),file.digest(),16384));
        if (!Integer.toString(period.year()).equals(meta.get("year")) || !period.kind().equals(meta.get("table"))
                || !(URL+file.name()).equals(meta.get("url")) || !meta.containsKey("sha256"))
            throw new IOException("Wrong annual export");
        OffsetDateTime.parse(meta.getOrDefault("received_at",""));
        byte[] bytes = sealed(root.resolve(file.name()),meta.get("sha256"),64*MIB);
        if (!Integer.toString(bytes.length).equals(meta.get("bytes"))) throw new IOException("Changed size");
        return bytes;
    }

    static void scan(byte[] bytes, Period period, DartRows rows) throws IOException {
        var names = new HashSet<String>();
        int size=0, selected=0;
        // Local entries and CRCs are read in order. Python separately checks the central directory.
        try (var z = new ZipInputStream(new ByteArrayInputStream(bytes),Charset.forName("IBM437"))) {
            for (var entry=z.getNextEntry(); entry!=null; entry=z.getNextEntry()) {
                String name = entry.getName();
                if (!names.add(name) || names.size()>100) throw new IOException("Check ZIP members");
                var content = z.readNBytes(96*MIB+1);
                if (content.length>96*MIB || (size+=content.length)>512*MIB) throw new IOException("ZIP too large");
                z.closeEntry();
                if (period.kind().equals("CE") || !name.contains("_Consolidated_")) continue;
                var formats = switch (period.kind()) {
                    case "BS" -> Set.of("01");
                    case "PL" -> Set.of("02","03");
                    case "CF" -> Set.of("04");
                    default -> throw new IOException("Unexpected table");
                };
                if (!name.startsWith(period.year()+"_Annual Report_") || !name.endsWith(".txt")
                        || !formats.contains(name.split("_",4)[2])) throw new IOException("Wrong member label");
                rows.read(content,period);
                selected++;
            }
        }
        if (names.isEmpty() || selected==0 && !period.kind().equals("CE")) throw new IOException("Missing member");
    }
}
