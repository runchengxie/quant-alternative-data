package filings;

import com.fasterxml.jackson.core.JsonGenerator;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

/** Common snapshot and comparison helpers. Local audit files may contain private signatures. */
public final class AuditValues {
    private AuditValues() {}

    public static String signature(Stream<String> rows) {
        try {
            MessageDigest sha = MessageDigest.getInstance("SHA-256");
            rows.sorted().forEach(r -> sha.update((r+"\n").getBytes(StandardCharsets.UTF_8)));
            return HexFormat.of().formatHex(sha.digest());
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    public static byte[] sealed(Path input, String expected, int limit) throws IOException {
        if (!input.toRealPath().equals(input) || !Files.isRegularFile(input) || Files.size(input)>limit)
            throw new IllegalArgumentException("Use a canonical input file");
        byte[] data=Files.readAllBytes(input);
        try {
            byte[] digest=MessageDigest.getInstance("SHA-256").digest(data);
            if (!expected.equals(HexFormat.of().formatHex(digest))) throw new IllegalArgumentException("Changed file");
        } catch (NoSuchAlgorithmException ex) {
            throw new IllegalStateException(ex);
        }
        return data;
    }

    public static void write(JsonGenerator g,Object value) throws IOException {
        switch (value) {
            case null -> g.writeNull();
            case Map<?,?> rows -> {
                g.writeStartObject();
                for (var row:rows.entrySet()) {
                    g.writeFieldName((String)row.getKey());
                    write(g,row.getValue());
                }
                g.writeEndObject();
            }
            case List<?> rows -> {
                g.writeStartArray();
                for (var row:rows) write(g,row);
                g.writeEndArray();
            }
            case Double d when Double.isFinite(d) -> g.writeNumber(d);
            case Long n -> g.writeNumber(n);
            case Integer n -> g.writeNumber(n);
            case String s -> g.writeString(s);
            default -> throw new IllegalArgumentException("Unexpected audit value");
        }
    }
}
