package filings.rd;

import org.apache.commons.csv.CSVRecord;

/** Three years of expenses and sales; the outcome and valuation may be absent. */
record Observation(String id, String sector, double intensity, double stock, double annual,
                   double growth, Double next, Double priceSales, double history) {
    Observation {
        if (!Double.isFinite(intensity) || !Double.isFinite(stock) || !Double.isFinite(annual)
                || !Double.isFinite(growth) || !Double.isFinite(history)
                || next != null && !Double.isFinite(next)) {
            throw new IllegalArgumentException("Non-finite derived value");
        }
    }

    static Observation from(CSVRecord row) {
        String id = row.get("symbol"), sector = row.get("industry");
        boolean mainland = "CN".equals(row.get("market"));
        if (id.isBlank() || sector.isBlank() || mainland == row.get("ps").isEmpty()) {
            throw new IllegalArgumentException("Invalid issuer, sector or valuation");
        }
        double now = number(row, "sales"), prior = number(row, "sales1"), old = number(row, "sales2");
        double a = number(row, "rd"), b = number(row, "rd1"), c = number(row, "rd2");
        Double outcome = row.get("next_sales").isEmpty() ? null : number(row, "next_sales")/now-1;
        return new Observation(id, sector, a/now, (a + .8*b + .64*c)/now,
                a/now + .8*(b/prior) + .64*(c/old), now/prior-1, outcome,
                mainland ? number(row, "ps") : null, (.8*prior + .64*old)/now);
    }

    private static double number(CSVRecord row, String key) {
        double value = Double.parseDouble(row.get(key));
        if (!Double.isFinite(value) || value < 0 || (!key.startsWith("rd") && value == 0)) {
            throw new IllegalArgumentException("Invalid " + key);
        }
        return value;
    }
}
