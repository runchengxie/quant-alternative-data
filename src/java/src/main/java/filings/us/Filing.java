package filings.us;

import java.time.Instant;
import java.time.LocalDate;
import java.time.Month;
import java.time.ZoneId;
import java.util.List;
import org.apache.commons.csv.CSVRecord;

/** Original and amendment accessions stay distinct even if they report the same fiscal year. */
record Filing(String accession, String form, LocalDate report, LocalDate filed, Instant accepted, boolean xbrl) {
    private static final ZoneId EASTERN = ZoneId.of("America/New_York");

    Filing {
        if (!accession.matches("[0-9]{10}-[0-9]{2}-[0-9]{6}") || !List.of("10-K", "10-K/A").contains(form)
                || report.getMonthValue() != 12 || report.getDayOfMonth() != 31) {
            throw new IllegalArgumentException("Expected a calendar-year 10-K or 10-K/A accession");
        }
    }

    static Filing parse(CSVRecord row) {
        return new Filing(row.get("accession"), row.get("form"), LocalDate.parse(row.get("report")),
                LocalDate.parse(row.get("filed")), Instant.parse(row.get("accepted")), switch (row.get("xbrl")) {
                    case "1" -> true;
                    case "0" -> false;
                    default -> throw new IllegalArgumentException("Invalid XBRL indicator");
                });
    }

    boolean inWindow() {
        return inWindow(Month.MAY);
    }

    boolean inWindow(Month through) {
        if (through!=Month.MAY && through!=Month.AUGUST)
            throw new IllegalArgumentException("Unexpected original filing window");
        var last = LocalDate.of(report.getYear() + 1, through, 31);
        var received = accepted.atZone(EASTERN).toLocalDate();
        return filed.isAfter(report) && !filed.isAfter(last)
                && received.isAfter(report) && !received.isAfter(last);
    }

    record Choice(String status, Filing filing, long amendments) {}

    static Choice select(List<Filing> reports) {
        return select(reports, Month.MAY);
    }

    static Choice select(List<Filing> reports, Month through) {
        var amendments = reports.stream().filter(f -> f.inWindow(through) && f.form.equals("10-K/A")).count();
        var originals = reports.stream().filter(f -> f.form.equals("10-K")).toList();
        if (originals.isEmpty()) return new Choice("missing", null, amendments);
        var onTime = originals.stream().filter(f -> f.inWindow(through)).toList();
        if (onTime.isEmpty()) return new Choice("outside_window", null, amendments);
        if (onTime.size() > 1) return new Choice("ambiguous", null, amendments);
        var original = onTime.getFirst();
        return new Choice(original.xbrl ? "original" : "non_xbrl", original, amendments);
    }
}
