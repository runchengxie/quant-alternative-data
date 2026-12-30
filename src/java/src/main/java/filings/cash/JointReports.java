package filings.cash;

import static filings.AuditValues.signature;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonGenerator;
import filings.AuditValues;
import filings.us.SubmissionLinks;
import filings.us.SubmissionLinks.Clocks;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Compare the same cash model under four treatments of shared SEC original filings. */
public final class JointReports {
    private JointReports() {}
    public static final String HELP="java -jar filing-audit.jar us-joint BULK INDEX.csv ASSETS.csv ACCOUNTS.csv STOP";
    private static final String ACCOUNTS="569996f4d005934194a71792aca5a0eec5659b82332c5646af81cc2370d74d8a";
    private static final List<String> RULES=List.of("all","legacy","ever","dated");

    static List<CashEntry> select(List<CashEntry> rows,Clocks clocks,String policy) {
        var result=new ArrayList<CashEntry>();
        if (!RULES.contains(policy)) throw new IllegalArgumentException("Unknown policy");
        for (var r:rows) {
            if (policy.equals("all")) { result.add(r); continue; }
            if (policy.equals("legacy")) {
                if (!r.shared()) result.add(r);
                continue;
            }
            if (clocks.conflicts().contains(r.symbol())) continue;
            var day=clocks.first().get(r.symbol());
            if (day!=null) {
                var formation=LocalDate.of(r.year()+1,5,31);
                if (policy.equals("ever") || !day.isAfter(formation)) continue;
                // The outcome must never change the earlier ranking population.
                if (!day.isAfter(formation.plusYears(1))) {
                    r=new CashEntry(r.market(),r.year(),r.symbol(),r.industry(),r.shared(),r.stage(),
                            r.operating(),r.profit(),r.assets(),r.inventory(),r.receivables(),r.payables(),
                            null,null,r.threeMonth(),r.twelveMonth());
                }
            }
            result.add(r);
        }
        return result;
    }

    static Map<String,Object> results(List<CashEntry> rows,SubmissionLinks.Result source) {
        var clocks=source.clocks();
        var companies=new HashSet<>(clocks.first().keySet());
        companies.addAll(clocks.conflicts());
        if (rows.stream().anyMatch(r->r.shared() && !companies.contains(r.symbol())))
            throw new IllegalArgumentException("Earlier exclusions missing from archive");
        var audit=new LinkedHashMap<String,Object>();
        audit.put("archive",source.archive());
        audit.put("starts",signature(companies.stream().map(id->id+"|"+
                (clocks.conflicts().contains(id) ? "unresolved" : clocks.first().get(id).toString()))));
        audit.put("keys",signature(clocks.multiple().stream()));
        for (String rule : RULES) {
            var annual=new ArrayList<Map<String,Object>>();
            for (var w:CashForecast.windows(select(rows,clocks,rule))) {
                var row=new LinkedHashMap<String,Object>();
                row.put("year",w.year());
                row.put("candidates",signature(w.entrants().stream().map(CashEntry::symbol)));
                row.put("formed",signature(w.formed().stream().map(r->r.entry().symbol())));
                row.put("observed",signature(w.formed().stream().filter(r->r.entry().hasNext())
                        .map(r->r.entry().symbol())));
                row.put("paired",signature(w.paired().stream().map(r->r.entry().symbol())));
                row.put("train_n",w.history().size());
                row.put("train_end",w.last());
                boolean fit=w.years()>=2 && w.paired().size()>=30;
                for (var model:CashForecast.Model.values()) {
                    String name=switch (model) { case BASE -> "base"; case SUM -> "total"; case SEPARATE -> "split"; };
                    row.put(name,fit ? model.error(w.history(),w.paired()) : null);
                }
                annual.add(row);
            }
            audit.put(rule,annual);
        }
        return audit;
    }

    public static int run(String[] args,PrintStream out,PrintStream err) {
        if (args.length==2 && "--help".equals(args[1])) { out.println(HELP); return 0; }
        if (args.length!=6) { err.println(HELP); return 2; }
        String stage="sealed accounts";
        try {
            byte[] raw=AuditValues.sealed(Path.of(args[4]),ACCOUNTS,32*1024*1024);
            var input=new InputStreamReader(new ByteArrayInputStream(raw),StandardCharsets.UTF_8);
            var samples=CashForecast.read(input);
            if (!samples.cn().isEmpty()) throw new IOException("Expected US annuals");
            stage="submission archive";
            var source=SubmissionLinks.read(Path.of(args[1]),Path.of(args[2]),Path.of(args[3]),Path.of(args[5]));
            stage="forecast samples";
            var audit=results(samples.us(),source);
            try (var g=new JsonFactory().createGenerator(out)) {
                g.disable(JsonGenerator.Feature.AUTO_CLOSE_TARGET);
                AuditValues.write(g,audit);
            }
            return out.checkError() ? 1 : 0;
        } catch (SubmissionLinks.SubmissionProblem problem) {
            err.println(problem.getMessage());
            return 2;
        } catch (IOException | UncheckedIOException | DateTimeException | IllegalArgumentException | ArithmeticException e) {
            err.println("Check "+stage+" ("+e.getClass().getSimpleName()+").");
            return 2;
        }
    }
}
