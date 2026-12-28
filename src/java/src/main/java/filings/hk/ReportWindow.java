package filings.hk;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonToken;
import java.io.IOException;
import java.io.PrintStream;
import java.net.URI;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.YearMonth;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;

/** Screen an existing, local Hong Kong annual report index. Never fetch or print document URLs. */
public final class ReportWindow {
    public static final String HELP = "java -jar filing-audit.jar hk-report-window ANNOUNCEMENTS.jsonl";
    private static final JsonFactory JSON = new JsonFactory();
    private static final Set<String> HOSTS = Set.of("www.hkexnews.hk", "www1.hkexnews.hk",
                                                      "www2.hkexnews.hk", "www3.hkexnews.hk");
    private static final Pattern PATH = Pattern.compile(
        "/listedco/listconews/(?:sehk|gem)/([0-9]{4})/([0-9]{4})/(?:LTN)?([0-9]{8})[0-9]+_C\\.pdf",
        Pattern.CASE_INSENSITIVE);
    private record Key(String code, LocalDate end) {
        boolean window(Set<Key> accepted) {
            var month = YearMonth.from(end);
            for (int shift : new int[]{-2, -1, 0, 1}) {
                if (!accepted.contains(new Key(code, month.plusYears(shift).atEndOfMonth()))) return false;
            }
            return true;
        }
    }
    private record Row(int line, Key key, LocalDate day, String status) {}

    private ReportWindow() {}

    private static boolean allowed(String address, LocalDate day) {
        URI uri;
        try {
            uri = URI.create(address);
        } catch (IllegalArgumentException e) {
            return false;
        }
        // Historical records include HTTP. These are offline identifiers, never live requests.
        if (!("https".equals(uri.getScheme()) || "http".equals(uri.getScheme()))
                || uri.getRawAuthority() == null || !HOSTS.contains(uri.getRawAuthority())
                || uri.getRawQuery() != null || uri.getRawFragment() != null) return false;
        var path = PATH.matcher(uri.getRawPath());
        String date = day.format(DateTimeFormatter.BASIC_ISO_DATE);
        return path.matches() && date.equals(path.group(1) + path.group(2)) && date.equals(path.group(3));
    }

    private static Row parse(int index, String line) throws IOException {
        if (line.length() > 16_384) throw new IllegalArgumentException();
        String[] fields = new String[5];
        try (var p = JSON.createParser(line)) {
            if (p.nextToken() != JsonToken.START_ARRAY) throw new IllegalArgumentException();
            for (int i = 0; i < fields.length; i++) {
                if (p.nextToken() != JsonToken.VALUE_STRING) throw new IllegalArgumentException();
                fields[i] = p.getText();
                if (fields[i].isBlank() || fields[i].chars().anyMatch(Character::isISOControl))
                    throw new IllegalArgumentException();
            }
            if (p.nextToken() != JsonToken.END_ARRAY || p.nextToken() != null) throw new IllegalArgumentException();
        }
        if (!fields[0].matches("[0-9]{5}") || fields[1].length() != 10 || fields[2].length() != 10)
            throw new IllegalArgumentException();
        var end = LocalDate.parse(fields[1]);
        var day = LocalDate.parse(fields[2]);
        String status;
        if (end.getDayOfMonth() != end.lengthOfMonth() || !day.isAfter(end)
                || day.isAfter(YearMonth.from(end).plusMonths(5).atEndOfMonth())) status = "timing";
        else if (!allowed(fields[4], day)) status = "link";
        else status = Title.status(fields[0], end.getYear(), fields[3]);
        return new Row(index, new Key(fields[0], end), day, status);
    }

    private static void report(List<Row> rows, PrintStream out, PrintStream err) throws IOException {
        // Do not pick a winner from rival filings, cancelled versions or a split report.
        var counts = new HashMap<Key, Integer>();
        for (Row row : rows) counts.merge(row.key, 1, Integer::sum);
        var accepted = new HashSet<Key>();
        for (Row row : rows) {
            if (row.status.equals("candidate") && counts.get(row.key) == 1) accepted.add(row.key);
        }
        var csv = new CSVPrinter(out, CSVFormat.RFC4180);
        csv.printRecord("line", "code", "candidate_end", "publication_day", "status", "four_year_window");
        int windows = 0;
        for (Row row : rows) {
            Key key = row.key;
            boolean chain = key.window(accepted);
            if (chain) windows++;
            String reason = row.status.equals("candidate") && !accepted.contains(key) ? "multiple" : row.status;
            csv.printRecord(row.line, key.code, key.end, row.day, reason, chain);
        }
        csv.flush();
        if (out.checkError()) throw new IOException();
        err.printf("rows=%d periods=%d candidates=%d windows=%d%n",
                   rows.size(), counts.size(), accepted.size(), windows);
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length == 2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        if (args.length != 2) {
            err.println(HELP);
            return 2;
        }
        var rows = new ArrayList<Row>();
        try {
            Path path = Path.of(args[1]).toAbsolutePath();
            if (!Files.isRegularFile(path, LinkOption.NOFOLLOW_LINKS) || !path.toRealPath().equals(path.normalize()))
                throw new IOException();
            try (var input = Files.newBufferedReader(path)) {
                for (String line; (line = input.readLine()) != null;) rows.add(parse(rows.size()+1, line));
            }
            if (rows.isEmpty()) throw new IllegalArgumentException();
        } catch (IOException | IllegalArgumentException | DateTimeException invalid) {
            err.printf("Invalid announcement input at or before line %d%n", rows.size()+1);
            return 2;
        }
        try {
            report(rows, out, err);
            return 0;
        } catch (IOException invalid) {
            err.println("Cannot write the report window audit");
            return 1;
        }
    }
}
