package filings.exits;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.List;
import org.apache.commons.csv.CSVRecord;

/** Reconcile the original day before following a gap. No proxy for delisting consideration. */
final class ExitWindow {
    private ExitWindow() {}
    static final int DAYS = 20;
    static final DateTimeFormatter FORMAT = DateTimeFormatter.BASIC_ISO_DATE;
    enum Side { high, low }
    enum Reason { observed, no_row, volume, close, factor }
    enum Limit { not_observed, unknown, away, at_limit, one_price }
    enum Identity { not_applicable, unknown, changed_listing, delisted_by_target, delisted_in_window, delisted_later, no_delist_record }

    record Key(String symbol, LocalDate target) {
        Key {
            if (!symbol.matches("[0-9]{6}\\.(SH|SZ)") || target.getMonthValue() != 6)
                throw new IllegalArgumentException("Invalid security or target");
        }
        static Key from(CSVRecord r) {
            return new Key(r.get("symbol"), LocalDate.parse(r.get("target"), FORMAT));
        }
    }

    static BigDecimal number(String value) {
        return value.isEmpty() ? null : new BigDecimal(value);
    }

    static LocalDate date(String value) {
        return value.isEmpty() ? null : LocalDate.parse(value, FORMAT);
    }

    private static boolean positive(BigDecimal value) {
        return value != null && value.signum() > 0;
    }

    record Position(String study, int year, Key key, Side side, LocalDate entry, double initial,
                    Double original, LocalDate listed, LocalDate delisted) {
        Position {
            if (!List.of("cash", "rd").contains(study) || year < 2016 || year > 2024
                    || !Double.isFinite(initial) || initial <= 0 || (original != null && !Double.isFinite(original))
                    || entry.getYear() != year+1 || entry.getMonthValue() != 6 || key.target.getYear() != year+2
                    || (listed != null && delisted != null && listed.isAfter(delisted)))
                throw new IllegalArgumentException("Invalid original position");
        }
        static Position from(CSVRecord r) {
            return new Position(r.get("study"), Integer.parseInt(r.get("year")), Key.from(r),
                    Side.valueOf(r.get("side")), LocalDate.parse(r.get("entry"), FORMAT),
                    Double.parseDouble(r.get("initial")),
                    r.get("original").isEmpty() ? null : Double.valueOf(r.get("original")),
                    date(r.get("listed")), date(r.get("delisted")));
        }

        Identity identity(LocalDate last) {
            if (listed == null) return Identity.unknown;
            if (listed.isAfter(entry)) return Identity.changed_listing;
            if (delisted == null) return Identity.no_delist_record;
            if (!delisted.isAfter(key.target)) return Identity.delisted_by_target;
            return delisted.isAfter(last) ? Identity.delisted_later : Identity.delisted_in_window;
        }
    }

    record Quote(int offset, LocalDate day, boolean present, BigDecimal volume, BigDecimal close,
                 BigDecimal high, BigDecimal low, BigDecimal factor, BigDecimal up, BigDecimal down) {
        Quote {
            if (offset < 0 || offset > DAYS || day == null
                    || (!present && (volume != null || close != null || high != null || low != null)))
                throw new IllegalArgumentException("Invalid quote");
        }
        static Quote from(CSVRecord r) {
            return new Quote(Integer.parseInt(r.get("offset")), date(r.get("day")), switch (r.get("present")) {
                case "1" -> true;
                case "0" -> false;
                default -> throw new IllegalArgumentException("Invalid row indicator");
            }, number(r.get("volume")), number(r.get("close")), number(r.get("high")), number(r.get("low")),
                    number(r.get("factor")), number(r.get("up")), number(r.get("down")));
        }

        Reason reason() {
            if (!present) return Reason.no_row;
            if (!positive(volume)) return Reason.volume;
            if (!positive(close)) return Reason.close;
            return positive(factor) ? Reason.observed : Reason.factor;
        }

        Limit risk(Side side) {
            if (reason() != Reason.observed) return Limit.not_observed;
            if (!positive(up) || !positive(down) || down.compareTo(up) >= 0 || !positive(high) || !positive(low)
                    || high.compareTo(close) < 0 || low.compareTo(close) > 0
                    || low.compareTo(down) < 0 || high.compareTo(up) > 0) return Limit.unknown;
            if (close.compareTo(side == Side.high ? down : up) != 0) return Limit.away;
            return low.compareTo(high) == 0 ? Limit.one_price : Limit.at_limit;
        }

        double change(Position p) {
            double result = close.doubleValue()*factor.doubleValue()/p.initial-1;
            if (!Double.isFinite(result)) throw new IllegalArgumentException("Unusable adjusted quote");
            return result;
        }
    }

    record Finding(Position position, Reason reason, Limit atTarget, Identity identity, Quote delayed) {}

    static Finding check(Position p, List<Quote> quotes) {
        if (quotes.isEmpty() || quotes.size() != (p.original == null ? DAYS+1 : 1))
            throw new IllegalArgumentException("Missing or extra sessions");
        var first = quotes.getFirst();
        if (!first.day.equals(p.key.target)) throw new IllegalArgumentException("Wrong exit date");
        for (int i=0; i<quotes.size(); i++) {
            var q = quotes.get(i);
            if (q.offset != i || i > 0 && !q.day.isAfter(quotes.get(i-1).day))
                throw new IllegalArgumentException("Invalid session sequence");
        }
        var id = p.identity(quotes.getLast().day);
        var state = first.reason();
        if ((state == Reason.observed) != (p.original != null))
            throw new IllegalArgumentException("Original missing state changed");
        if (state == Reason.observed) {
            if (Math.abs(first.change(p)-p.original) > 1e-12*Math.max(1, Math.abs(p.original)))
                throw new IllegalArgumentException("Adjusted exit price changed");
            return new Finding(p, state, first.risk(p.side), Identity.not_applicable, null);
        }
        Quote found = null;
        if (id != Identity.unknown && id != Identity.changed_listing) {
            for (var q : quotes) {
                if (p.delisted != null && !q.day.isBefore(p.delisted)) break;
                if (q.reason() == Reason.observed) {
                    found = q;
                    break;
                }
            }
        }
        return new Finding(p, state, Limit.not_observed, id, found);
    }
}
