package filings.cash;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.List;
import org.apache.commons.csv.CSVRecord;

/** One formation candidate. Amounts use integer thousandths of the reporting currency. */
record CashEntry(String market, int year, String symbol, String industry, boolean shared, String stage,
                 Long operating, Long profit, Long assets, Long inventory, Long receivables, Long payables,
                 Long nextOperating, Long nextAssets, Double threeMonth, Double twelveMonth) {
    static final List<String> HEADER = List.of("market","year","symbol","industry","shared","stage","published",
            "ocf","profit","assets","inventory","receivables","payables","next_date","next_ocf",
            "next_assets","three_month","twelve_month");

    private static void check(boolean ok, String message) {
        if (!ok) throw new IllegalArgumentException(message);
    }

    static CashEntry read(CSVRecord record) {
        check(record.isConsistent(),"Invalid field count");
        int year = Integer.parseInt(record.get("year"));
        var r = new CashEntry(record.get("market"), year, record.get("symbol"), record.get("industry"),
                switch (record.get("shared")) {
                    case "1" -> true;
                    case "0" -> false;
                    default -> throw new IllegalArgumentException("Invalid accession flag");
                }, record.get("stage"), amount(record,"ocf"), amount(record,"profit"), amount(record,"assets"),
                amount(record,"inventory"), amount(record,"receivables"), amount(record,"payables"),
                amount(record,"next_ocf"), amount(record,"next_assets"),
                price(record,"three_month"), price(record,"twelve_month"));
        check(r.inWindow(record.get("published"),year) == r.hasBase(), "Bad formation date");
        check(r.inWindow(record.get("next_date"),year+1) == r.hasNext(), "Bad next-year date");
        return r;
    }

    CashEntry {
        check(year>=2016 && year<=2024 && !industry.isBlank(), "Bad year or industry");
        check(switch (market) {
            case "CN" -> !shared && symbol.matches("(?:60|68|30|00)[0-9]{4}[.](?:SH|SZ)");
            case "US" -> symbol.matches("[0-9]{10}") && !symbol.equals("0000000000")
                    && industry.matches("[0-9]{2}") && !stage.equals("unbalanced");
            default -> false;
        }, "Bad issuer or market");
        check(List.of("undated","incomplete","unbalanced","reported").contains(stage), "Bad stage");
        boolean known = stage.equals("reported") || stage.equals("unbalanced");
        check(known ? assets!=null && assets>0 && profit!=null && operating!=null
                : assets==null && profit==null && operating==null, "Incomplete basis");
        if (!stage.equals("reported") && !(market.equals("US") && stage.equals("incomplete")))
            check(inventory==null && receivables==null && payables==null, "Unusable signed items");
        check(nextAssets==null ? nextOperating==null : nextAssets>0 && nextOperating!=null, "Incomplete outcome");
    }

    private static Double price(CSVRecord record, String key) {
        var field = record.get(key);
        if (field.isEmpty()) return null;
        double value = Double.parseDouble(field);
        check(record.get("market").equals("CN") && Double.isFinite(value) && value>=-1, "Invalid price change");
        return value;
    }

    private static Long amount(CSVRecord r, String key) {
        String raw = r.get(key);
        if (raw.isEmpty()) return null;
        check(raw.matches("-?(?:0|[1-9][0-9]{0,18})"),"Invalid integer amount");
        return Long.parseLong(raw);
    }

    private boolean inWindow(String raw, int y) {
        if (raw.isEmpty()) return false;
        boolean cn = market.equals("CN");
        check(raw.matches(cn ? "[0-9]{8}" : "[0-9]{4}-[0-9]{2}-[0-9]{2}"),"Malformed filing date");
        var d = LocalDate.parse(raw,cn ? DateTimeFormatter.BASIC_ISO_DATE : DateTimeFormatter.ISO_LOCAL_DATE);
        check(d.getYear()==y+1 && d.getMonthValue()<=5,"Filing outside window");
        return true;
    }

    boolean dated() { return !stage.equals("undated"); }
    boolean reported() { return stage.equals("reported"); }
    boolean hasBase() { return assets!=null; }
    boolean allThree() { return inventory!=null && receivables!=null && payables!=null; }
    boolean complete() { return reported() && allThree(); }
    boolean hasNext() { return nextAssets!=null; }
    double cashRankInput() { return (double)operating / assets; }
    double profitRankInput() { return (double)profit / assets; }
    double inventoryRankInput() { return (double)inventory / assets; }
    double receivablesRankInput() { return (double)receivables / assets; }
    double payablesRankInput() { return (double)payables / assets; }
    double totalRankInput() { return (double)Math.addExact(Math.addExact(inventory,receivables),payables) / assets; }
    double outcome() { return (double)nextOperating / nextAssets; }
}
