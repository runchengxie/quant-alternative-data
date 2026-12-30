package filings.us;

import static filings.us.Statements.Metric.ASSETS;
import static filings.us.Statements.Metric.PROFIT;

import filings.AuditValues;
import filings.model.ProfitPairs;
import java.io.IOException;
import java.io.StringReader;
import java.math.MathContext;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.time.LocalDate;
import java.time.Month;
import java.time.ZoneId;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.zip.ZipFile;

/** Look up only outcome filings for fixed pairs. Never infer a delisting from these forms. */
final class PairFilings {
    private PairFilings() {}
    private static final String FACTS = "2f8295dabdc63e1f60d64e0886c16ef11b44d6afd17f36ed40b5241b94953609";
    private static final ZoneId LOCAL = ZoneId.of("America/New_York");
    static final Set<String> FORMS = Set.of("10-K","10-K/A","10-KT","20-F","40-F","NT 10-K",
                                           "15-12B","15-12G","15-15D","25","25-NSE");
    static final int REGISTRATION=1, LISTING=2, DELAY=4, SHIFT=8, FOREIGN=16;
    record Result(String reason, Long profit) {}
    record Search(Filing.Choice may, Filing.Choice used, int flags) {}
    record Key(String cik,int year) {}
    record Member(Result may, Result august, int flags, String accession) {}

    static int notice(SubmissionLinks.Release row, int year) {
        var start=LocalDate.of(year,1,1);
        var end=LocalDate.of(year,12,31);
        var cutoff=LocalDate.of(year+1,5,31);
        var filed=LocalDate.parse(row.filed());
        var received=Instant.parse(row.accepted()).atZone(LOCAL).toLocalDate();
        if (filed.isBefore(start) || received.isBefore(start) || filed.isAfter(cutoff) || received.isAfter(cutoff))
            return 0;
        return switch (row.form()) {
            case "15-12B","15-12G","15-15D" -> REGISTRATION;
            case "25","25-NSE" -> LISTING;
            case "NT 10-K" -> row.end().equals(end.toString()) ? DELAY : 0;
            case "10-K","10-KT","20-F","40-F" -> {
                if (row.end().isEmpty()) yield 0;
                var close=LocalDate.parse(row.end());
                if (Math.abs(close.toEpochDay()-end.toEpochDay())>90
                        || !filed.isAfter(close) || !received.isAfter(close)) yield 0;
                if (row.form().endsWith("-F")) yield FOREIGN;
                yield row.form().equals("10-K") && close.equals(end) ? 0 : SHIFT;
            }
            default -> 0;
        };
    }

    static Search lookup(int year, SecPanel.Issuer issuer, Map<String,SubmissionLinks.Release> docs) {
        var reports=issuer.filings().values().stream().filter(f->f.report().getYear()==year).toList();
        int matches=0, flags=0;
        for (var item:docs.entrySet()) {
            var row=item.getValue();
            flags |= notice(row,year);
            if (!row.end().equals(year+"-12-31") || !Set.of("10-K","10-K/A").contains(row.form())) continue;
            var f=issuer.filings().get(item.getKey());
            if (f==null || !f.form().equals(row.form()) || f.report().getYear()!=year
                    || !f.filed().toString().equals(row.filed()) || !f.accepted().equals(Instant.parse(row.accepted())))
                throw new IllegalArgumentException("Calendar filing not in the original index");
            matches++;
        }
        if (matches!=reports.size()) throw new IllegalArgumentException("History omits a calendar filing");
        var may=Filing.select(reports);
        var use=may.status().equals("outside_window") ? Filing.select(reports,Month.AUGUST) : may;
        return new Search(may,use,flags);
    }

    static Result resolve(Filing.Choice choice, Statements facts) {
        if (!choice.status().equals("original")) return new Result(choice.status(),null);
        var p=facts.get(PROFIT);
        var a=facts.get(ASSETS);
        for (var label:facts.conflicts().split("[|]"))
            if (label.equals("PROFIT") || label.equals("ASSETS")) return new Result("conflict",null);
        if (p==null && a==null) return new Result("neither",null);
        if (p==null) return new Result("profit",null);
        if (a==null) return new Result("assets",null);
        if (a.signum()<=0) return new Result("nonpositive",null);
        double ratio=p.divide(a,MathContext.DECIMAL128).doubleValue();
        return new Result("known",ProfitPairs.units(ratio));
    }

    static Map<Key,Member> read(List<ProfitPairs.Pair> pairs, Path index, Path folder, Path stop)
            throws IOException {
        var years=new TreeMap<String,Set<Integer>>();
        for (var pair:pairs) {
            for (var side:List.of(pair.cash(),pair.peer())) {
                if (!years.computeIfAbsent(side.cik(),k -> new HashSet<>()).add(pair.year()+1))
                    throw new IllegalArgumentException("Reused paired firm");
            }
        }
        var csv=AuditValues.sealed(index,SubmissionLinks.INDEX,32*1024*1024);
        var issuers=SecPanel.readIndex(new StringReader(new String(csv,StandardCharsets.UTF_8)));
        Map<String,Map<String,SubmissionLinks.Release>> histories;
        try (var sub=new ZipFile(SubmissionLinks.verified(folder).toFile())) {
            histories=SubmissionLinks.histories(sub,years.keySet(),FORMS,stop);
        }
        var members=new HashMap<Key,Member>();
        try (var facts=new BulkFacts(folder,FACTS)) {
            for (var item:years.entrySet()) {
                if (Files.exists(stop)) throw new IOException("Stopped by operator");
                var id=item.getKey();
                var issuer=issuers.get(id);
                if (issuer==null || !issuer.audit().equals("verified")) throw new IllegalArgumentException();
                var uses=new HashMap<Integer,Search>();
                var originals=new HashMap<String,Statements>();
                for (int y:item.getValue()) {
                    var search=lookup(y,issuer,histories.get(id));
                    uses.put(y,search);
                    if (!search.used().status().equals("original")) continue;
                    var doc=search.used().filing();
                    var month=search.may().equals(search.used()) ? Month.MAY : Month.AUGUST;
                    if (originals.putIfAbsent(doc.accession(),new Statements(doc,month))!=null)
                        throw new IllegalArgumentException("Repeated original");
                }
                if (!originals.isEmpty()) facts.read(id,originals);
                for (var use:uses.entrySet()) {
                    var s=use.getValue();
                    var doc=s.used().filing();
                    String accession=doc==null ? "" : doc.accession();
                    var table=originals.get(accession);
                    var member=new Member(resolve(s.may(),table),resolve(s.used(),table),s.flags(),accession);
                    members.put(new Key(id,use.getKey()),member);
                }
            }
        }
        return members;
    }
}
