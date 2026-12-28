package filings.cash;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonToken;
import com.fasterxml.jackson.core.StreamReadFeature;
import filings.model.RankRidge;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** Controls known at formation. The two price fields are used solely to check the join. */
final class MarketControls {
    private MarketControls() {}

    static final List<String> FIELDS = List.of("size", "sales_yield", "margin", "growth", "momentum");
    private static final List<String> PRICES = List.of("three_month", "twelve_month");
    private static final JsonFactory JSON = JsonFactory.builder()
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build();

    private record Row(String industry, Map<String,Double> values) {}

    private static void check(boolean ok) {
        if (!ok) throw new IllegalArgumentException("Invalid market controls or unmatched accounts");
    }

    private static void parse(String line, Map<String,Row> market) throws IOException {
        String id = null, industry = null;
        var values = new HashMap<String,Double>();
        try (var p = JSON.createParser(line)) {
            check(p.nextToken() == JsonToken.START_OBJECT);
            while (p.nextToken() != JsonToken.END_OBJECT) {
                check(p.hasToken(JsonToken.FIELD_NAME));
                String key = p.currentName();
                JsonToken type = p.nextToken();
                if (key.equals("symbol") || key.equals("industry")) {
                    check(type == JsonToken.VALUE_STRING);
                    if (key.equals("symbol")) id = p.getText();
                    else industry = p.getText();
                } else if (PRICES.contains(key) && type == JsonToken.VALUE_NULL) {
                    values.put(key,null);
                } else if (FIELDS.contains(key) || PRICES.contains(key)) {
                    check(type != null && type.isNumeric());
                    double value = p.getDoubleValue();
                    check(Double.isFinite(value));
                    values.put(key,value);
                } else {
                    p.skipChildren();
                }
            }
            check(p.nextToken()==null);
        }
        check(id!=null && industry!=null && values.keySet().containsAll(FIELDS)
                && values.keySet().containsAll(PRICES) && values.get("size")>0 && values.get("sales_yield")>0);
        check(market.putIfAbsent(id,new Row(industry, values))==null);
    }

    /** Return five centered fractional ranks per firm, in the original formation order. */
    static double[][] ranks(Path directory, CashForecast.Window window) throws IOException {
        var market = new HashMap<String,Row>();
        var file = directory.resolve("cash-"+window.year()+".jsonl");
        try (var input = Files.newBufferedReader(file)) {
            String line;
            while ((line = input.readLine())!=null) parse(line,market);
        }
        check(market.size()==window.entrants().size());
        for (var entry : window.entrants()) {
            var row = market.get(entry.symbol());
            check(row != null && row.industry().equals(entry.industry())
                    && Objects.equals(entry.threeMonth(),row.values().get("three_month"))
                    && Objects.equals(entry.twelveMonth(),row.values().get("twelve_month")));
        }
        var sample = window.formed();
        double[][] result = new double[sample.size()][FIELDS.size()];
        for (int j=0; j<FIELDS.size(); j++) {
            var key = FIELDS.get(j);
            var ranks = RankRidge.centered(sample,r -> r.entry().industry(),
                    r -> market.get(r.entry().symbol()).values().get(key));
            for (int i=0; i<sample.size(); i++) result[i][j] = ranks[i]/sample.size();
        }
        return result;
    }
}
