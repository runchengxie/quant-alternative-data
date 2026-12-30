package filings.model;

import static filings.model.ProfitPairs.PP;
import static filings.model.ProfitPairs.units;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonGenerator;
import filings.AuditValues;
import filings.model.ProfitRanks.Firm;
import java.io.IOException;
import java.io.PrintStream;
import java.io.StringReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Compare the size, sign and downside of next-year earnings on the published pairs. */
public final class ProfitSpreads {
    private ProfitSpreads() {}
    public static final String HELP = "java -jar filing-audit.jar profit-spreads PRIVATE.csv";
    static final List<Integer> LEVELS = List.of(PP,5*PP,10*PP);

    record Match(String high, String peer, long lead, boolean positive, Double x, Double y) {
        private static int bucket(Double v) {
            return v==null ? 2 : v<0 ? 0 : 1;
        }

        int cell() {
            return 3*bucket(x)+bucket(y);
        }

        Long gap() {
            return x==null || y==null ? null : units(x)-units(y);
        }

        String line() {
            return high+"|"+peer+"|"+lead+"|"+(positive?1:0)+"|"+(x==null?"null":units(x))
                    +"|"+(y==null?"null":units(y))+"|"+cell();
        }
    }

    static List<Match> matches(Map<String,Firm> firms) {
        var contests = new ArrayList<Match>();
        for (var edge:ProfitPairs.contests(firms,3*PP)) {
            var a = firms.get(edge.lower().code());
            var b = firms.get(edge.higher().code());
            contests.add(new Match(a.code(),b.code(),units(a.cash())-units(b.cash()),
                                   edge.lower().profit()>0,a.future(),b.future()));
        }
        return contests;
    }

    /** Possible loss flags on a missing side are zero and one. */
    private static List<Integer> limits(List<Integer> matrix) {
        int worst=0, best=0;
        for (int high=0; high<3; high++) {
            for (int other=0; other<3; other++) {
                int count=matrix.get(3*high+other);
                if (other==0) worst+=count;
                if (other!=1) best+=count;
                if (high!=1) worst-=count;
                if (high==0) best-=count;
            }
        }
        return List.of(worst,best);
    }

    private static List<Integer> zeros(int n) {
        return new ArrayList<>(Collections.nCopies(n,0));
    }

    private static int direction(long value, int threshold) {
        return value>=threshold ? 0 : value<=-threshold ? 1 : 2;
    }

    static Map<String,Object> annual(int year,List<Match> matches) {
        var main = ProfitPairs.empty();
        var positive = ProfitPairs.empty();
        var smaller = zeros(4);
        var larger = zeros(4);
        var losses = zeros(9);
        var profitable = zeros(9);
        var leads = LEVELS.stream().map(threshold -> zeros(2)).toList();
        var gaps = new ArrayList<Long>();
        var totals = new ArrayList<>(Collections.nCopies(4,0L));
        for (var row:matches) {
            Long value=row.gap();
            int sign=value==null ? 3 : direction(value,PP);
            if (row.lead()>=3*PP) ProfitPairs.bump(smaller,sign);
            if (row.lead()>=7*PP) ProfitPairs.bump(larger,sign);
            if (row.lead()<5*PP) continue;
            int state=ProfitPairs.outcome(row.x(),row.y());
            ProfitPairs.bump(main,state);
            ProfitPairs.bump(losses,row.cell());
            if (row.positive()) {
                ProfitPairs.bump(positive,state);
                ProfitPairs.bump(profitable,row.cell());
            }
            if (value==null) continue;
            gaps.add(value);
            totals.set(0,Math.addExact(totals.getFirst(),value));
            for (int k=0; k<LEVELS.size(); k++) {
                int level=LEVELS.get(k);
                int side=direction(value,level);
                if (side<2) ProfitPairs.bump(leads.get(k),side);
                totals.set(k+1,Math.addExact(totals.get(k+1),Math.clamp(value,-level,level)));
            }
        }
        Collections.sort(gaps);
        int n=gaps.size();
        var r = new LinkedHashMap<String,Object>();
        r.put("year",year);
        r.put("main",main);
        r.put("positive",positive);
        r.put("leads",leads);
        r.put("totals",totals);
        r.put("median2",n==0 ? null : gaps.get((n-1)/2)+gaps.get(n/2));
        r.put("losses",losses);
        r.put("profitable",profitable);
        r.put("smaller",smaller);
        r.put("larger",larger);
        r.put("limits",List.of(limits(losses),limits(profitable)));
        r.put("ledger",AuditValues.signature(matches.stream().map(Match::line)));
        return r;
    }

    record Known(String high,String peer,long gap) {}

    // Recompute from the remaining pairs. Python subtracts each participant's totals instead.
    private static double[] without(String code,List<List<Known>> years) {
        double[] means=new double[3];
        for (var period:years) {
            int count=0, net=0;
            long raw=0, bounded=0;
            for (var match:period) {
                if (match.high().equals(code) || match.peer().equals(code)) continue;
                long d=match.gap();
                count++;
                if (d>=PP) net++;
                if (d<=-PP) net--;
                raw=Math.addExact(raw,d);
                bounded=Math.addExact(bounded,Math.clamp(d,-5*PP,5*PP));
            }
            if (count==0) return null;
            means[0]+=100.0*net/count;
            means[1]+=raw/((double)PP*count);
            means[2]+=bounded/((double)PP*count);
        }
        for (int i=0; i<means.length; i++) means[i]/=years.size();
        return means;
    }

    static Map<String,Object> omissions(List<List<Match>> periods) {
        var codes=new HashMap<String,Integer>();
        var years=new ArrayList<List<Known>>();
        for (var period:periods) {
            var seen=new HashSet<String>();
            var known=new ArrayList<Known>();
            for (var r:period) {
                if (r.lead()<5*PP) continue;
                if (!seen.add(r.high()) || !seen.add(r.peer()))
                    throw new IllegalArgumentException("Member appears twice");
                var gap=r.gap();
                if (gap!=null) known.add(new Known(r.high(),r.peer(),gap));
            }
            seen.forEach(code -> codes.merge(code,1,Integer::sum));
            years.add(known);
        }
        var min=new ArrayList<Double>(Collections.nCopies(3,null));
        var max=new ArrayList<Double>(Collections.nCopies(3,null));
        for (String code:codes.keySet()) {
            var x=without(code,years);
            if (x==null) {
                Collections.fill(min,null);
                Collections.fill(max,null);
                break;
            }
            for (int i=0; i<x.length; i++) {
                if (min.get(i)==null || min.get(i)>x[i]) min.set(i,x[i]);
                if (max.get(i)==null || max.get(i)<x[i]) max.set(i,x[i]);
            }
        }
        var r=new LinkedHashMap<String,Object>();
        r.put("issuers",codes.size());
        r.put("repeated",codes.values().stream().filter(k -> k>1).count());
        r.put("min",min);
        r.put("max",max);
        return r;
    }

    static Map<String,Object> audit(byte[] data) throws IOException {
        var book=ProfitRanks.read(new StringReader(new String(data,StandardCharsets.UTF_8)));
        var results = new LinkedHashMap<String,Object>();
        for (var market:ProfitRanks.MARKETS) {
            var rows=new ArrayList<Map<String,Object>>();
            var periods=new ArrayList<List<Match>>();
            for (int y=2019; y<=2024; y++) {
                var group=matches(book.get(market).get(y));
                periods.add(group);
                rows.add(annual(y,group));
            }
            var m=new LinkedHashMap<String,Object>();
            m.put("rows",rows);
            m.put("omit",omissions(periods));
            results.put(market,m);
        }
        return results;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && "--help".equals(args[1])) { out.println(HELP); return 0; }
        if (args.length!=2) { err.println(HELP); return 2; }
        try {
            var data=AuditValues.sealed(Path.of(args[1]),ProfitPairs.INPUT,20_000_000);
            var result=audit(data);
            try (var json=new JsonFactory().createGenerator(out)) {
                json.disable(JsonGenerator.Feature.AUTO_CLOSE_TARGET);
                AuditValues.write(json,result);
            }
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | ArithmeticException e) {
            err.println("Check the frozen input and private earnings comparison.");
            return 2;
        }
    }
}
