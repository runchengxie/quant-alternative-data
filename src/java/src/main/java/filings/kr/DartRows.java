package filings.kr;

import static java.nio.charset.StandardCharsets.ISO_8859_1;
import static java.nio.charset.StandardCharsets.UTF_8;

import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.Charset;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.regex.Pattern;

/** Retain company name bytes without converting the mixed English and Korean text to a new encoding. */
final class DartRows {
    static final List<String> FIELDS = List.of("assets","profit","cash");
    static final List<String> TYPES = List.of("english","korean","literal","blank","other");
    static final String ANNUAL = new String("사업보고서".getBytes(Charset.forName("x-windows-949")),ISO_8859_1);
    private static final Pattern KRW = Pattern.compile("-?(?:[0-9]{1,18}|[0-9]{1,3}(?:,[0-9]{3}){1,5})");
    private static final Pattern TICKER = Pattern.compile("\\[[0-9A-Z]{6}\\]");
    final Map<String,Integer> labels = new TreeMap<>();
    final List<Item> items = new ArrayList<>();

    DartRows() {
        TYPES.forEach(type -> labels.put(type,0));
    }

    static String text(Object key) {
        String token = key==null ? "" : key.toString();
        if (token.contains("|") || token.contains("\n") || token.contains("\r"))
            throw new IllegalArgumentException("Ambiguous field");
        return token;
    }

    static String line(Object... parts) {
        return String.join("|",Arrays.stream(parts).map(DartRows::text).toList());
    }

    record Item(String code, LocalDate end, String name, String market, String sector, String month,
                String field, Long current, Long prior, boolean implicit) {
        String canonical() {
            return line(code,end,name,market,sector,month,field,current,prior,implicit ? 1 : 0);
        }
    }

    static Long money(String cell) {
        String x=cell.trim();
        return KRW.matcher(x).matches() ? Long.valueOf(x.replace(",","")) : null;
    }

    static String identity(String raw) {
        String name = raw.trim();
        if (name.isEmpty() || name.equals("null")) return "";
        try {
            byte[] digest=MessageDigest.getInstance("SHA-256").digest(name.getBytes(ISO_8859_1));
            return HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }

    private static String decoded(String raw) {
        return new String(raw.trim().getBytes(ISO_8859_1),UTF_8);
    }

    private record Periods(int size, int current, int previous) {
        static Periods read(String header) throws IOException {
            if (header==null) throw new IOException("Empty table");
            var h=Arrays.stream(header.split("\t",-1)).map(String::trim).toList();
            int size=h.size()-(h.getLast().isEmpty() ? 1 : 0);
            int current=h.indexOf("Current term"), previous=h.indexOf("Previous term");
            if (size<=11 || !h.subList(1,5).equals(List.of("Item code","Company name","Market category","Industry"))
                    || !h.subList(6,11).equals(List.of("Settlement month","Settlement date","Report type","Currency","Element id"))
                    || current<=11 || current>=previous || current!=h.lastIndexOf("Current term")
                    || previous!=h.lastIndexOf("Previous term")) throw new IOException("Ambiguous current or prior period");
            return new Periods(size,current,previous);
        }
    }

    void read(byte[] content, DartArchive.Period period) throws IOException {
        int column=switch (period.kind()) {
            case "BS" -> 0;
            case "PL" -> 1;
            case "CF" -> 2;
            default -> throw new IOException("Unknown table");
        };
        String tag=List.of("Assets","ProfitLoss","CashFlowsFromUsedInOperatingActivities").get(column);
        var allowed=Set.of("ifrs_"+tag,"ifrs-full_"+tag);
        // ISO-8859-1 is used as a one-byte mapping. Tabs and signs retain their original positions.
        try (var input = new BufferedReader(new InputStreamReader(new ByteArrayInputStream(content),ISO_8859_1))) {
            Periods fields=Periods.read(input.readLine());
            String line;
            while ((line=input.readLine())!=null) {
                if (!line.contains(tag)) continue;
                String[] row=line.split("\t",-1);
                if (row.length<11 || !allowed.contains(row[10])) continue;
                if (row.length!=fields.size()) throw new IOException("Ragged statement");
                if (!row[9].equals("KRW") || !TICKER.matcher(row[1]).matches()) continue;
                String label = switch (row[8]) {
                    case "Annual Report" -> "english";
                    case "null" -> "literal";
                    default -> row[8].equals(ANNUAL) ? "korean" : row[8].trim().isEmpty() ? "blank" : "other";
                };
                labels.merge(label,1,Integer::sum);
                if (label.equals("other") || label.equals("blank")) continue;
                var end=LocalDate.parse(row[7]);
                if (end.getYear()!=period.year()) continue;
                items.add(new Item(row[1].substring(1,7),end,identity(row[2]),decoded(row[3]),decoded(row[4]),
                        decoded(row[6]),FIELDS.get(column),money(row[fields.current()]),money(row[fields.previous()]),
                        label.equals("literal")));
            }
        }
    }
}
