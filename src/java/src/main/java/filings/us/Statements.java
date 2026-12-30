package filings.us;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.Month;
import java.util.EnumMap;
import java.util.Map;
import java.util.TreeSet;
import java.util.stream.Collectors;

/** All amounts are unscaled US dollars. Missing and conflicting values never become zero. */
final class Statements {
    enum Metric { REVENUE, PROFIT, ASSETS, OCF, RD, INVENTORY, RECEIVABLES, PAYABLES }
    // Deltas as filed, before the sign convention of the cash reconciliation.
    static final Map<String,Metric> CASH_TAGS = Map.of(
        "IncreaseDecreaseInInventories", Metric.INVENTORY,
        "IncreaseDecreaseInAccountsReceivable", Metric.RECEIVABLES,
        "IncreaseDecreaseInAccountsPayable", Metric.PAYABLES
    );
    static final Map<String,Metric> TAGS = Map.of(
        "RevenueFromContractWithCustomerExcludingAssessedTax", Metric.REVENUE,
        "Revenues", Metric.REVENUE,
        "SalesRevenueNet", Metric.REVENUE,
        "NetIncomeLoss", Metric.PROFIT,
        "Assets", Metric.ASSETS,
        "NetCashProvidedByUsedInOperatingActivities", Metric.OCF,
        "ResearchAndDevelopmentExpense", Metric.RD
    );

    private final Filing report;
    private final Month through;
    private final EnumMap<Metric,TreeSet<BigDecimal>> values = new EnumMap<>(Metric.class);

    Statements(Filing report) {
        this(report,Month.MAY);
    }

    Statements(Filing report, Month through) {
        this.report = report;
        this.through = through;
    }

    void add(Metric metric, String start, String end, String filed, String year, String period, BigDecimal value) {
        if (report == null || !report.xbrl() || !report.inWindow(through) || !report.form().equals("10-K")) return;
        LocalDate date = report.report();
        if (!date.toString().equals(end) || !String.valueOf(date.getYear()).equals(year)
                || !"FY".equals(period) || !report.filed().toString().equals(filed)) return;
        // Year-end assets are point observations. Q4 and multi-year flows can have the same end date.
        if (metric == Metric.ASSETS ? start != null : !date.withDayOfYear(1).toString().equals(start)) return;
        values.computeIfAbsent(metric, ignored -> new TreeSet<>()).add(value);
    }

    BigDecimal get(Metric metric) {
        var candidates = values.get(metric);
        return candidates != null && candidates.size() == 1 ? candidates.first() : null;
    }

    String conflicts() {
        return values.entrySet().stream().filter(e -> e.getValue().size() > 1)
                .map(e -> e.getKey().name()).collect(Collectors.joining("|"));
    }
}
