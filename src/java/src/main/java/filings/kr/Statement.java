package filings.kr;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVRecord;
import org.apache.commons.csv.DuplicateHeaderMode;

/** The private, consolidated December panel already filtered by the archive reader. */
record Statement(String code, int year, String name, String sector, long assets, long profit,
                 Long cash, Long priorAssets, Long priorProfit, Long priorCash) {
    static final List<String> HEADER = List.of("code","year","name","sector","assets","profit","cash",
                                                "prior_assets","prior_profit","prior_cash");

    Statement {
        if (!code.matches("[0-9A-Z]{6}") || year < 2016 || year > 2025 || !name.matches("[a-f0-9]{64}")
                || !sector.matches("[0-9]{3}") || sector.matches("6[456][0-9]") || assets<=0)
            throw new IllegalArgumentException("Invalid annual account");
    }

    double income() { return (double) profit/assets; }
    double flow() { return (double) cash/assets; }
    double spread() { return (double) (cash-profit)/assets; }

    String comparison(Statement later) {
        if (later.priorAssets==null || later.priorProfit==null || later.priorCash==null) return "missing";
        return assets==later.priorAssets && profit==later.priorProfit && cash.equals(later.priorCash)
                ? "same" : "different";
    }

    static Long amount(CSVRecord r, String field, boolean required) {
        String value = r.get(field);
        if (!required && value.isEmpty()) return null;
        if (!value.matches("-?[0-9]{1,18}")) throw new IllegalArgumentException("Expected whole KRW");
        return Long.parseLong(value);
    }

    static Map<Integer, Map<String, Statement>> read(Path input) throws IOException {
        var panel = new TreeMap<Integer, Map<String, Statement>>();
        CSVFormat format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true)
                .setDuplicateHeaderMode(DuplicateHeaderMode.DISALLOW).get();
        try (var stream = Files.newBufferedReader(input); var rows = format.parse(stream)) {
            if (!rows.getHeaderNames().equals(HEADER)) throw new IllegalArgumentException("Bad panel columns");
            for (var r : rows) {
                if (!r.isConsistent() || !r.get("year").matches("[0-9]{4}"))
                    throw new IllegalArgumentException("Invalid panel row");
                var s = new Statement(r.get("code"),Integer.parseInt(r.get("year")),r.get("name"),r.get("sector"),
                        amount(r,"assets",true),amount(r,"profit",true),amount(r,"cash",false),
                        amount(r,"prior_assets",false),amount(r,"prior_profit",false),amount(r,"prior_cash",false));
                if (panel.computeIfAbsent(s.year,k -> new TreeMap<>()).putIfAbsent(s.code,s) != null)
                    throw new IllegalArgumentException("Duplicate code and year");
            }
        }
        if (panel.size()!=10) throw new IllegalArgumentException("Expected all ten annual exports");
        return panel;
    }
}
