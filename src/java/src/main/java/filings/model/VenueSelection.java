package filings.model;

import static filings.model.ProfitRanks.*;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.DoubleSummaryStatistics;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/** Rebuild the three equally sized lists and check their private memberships. */
public final class VenueSelection {
    private VenueSelection() {}

    public static final List<String> CATEGORIES =
            List.of("pilot", "unmatched", "late", "unreadable", "original", "added", "miss");

    public record FirmScore(String id, String group, String status, double base, double score) {
        public FirmScore {
            if (!id.matches("[0-9]{6}\\.(SH|SZ)") || group.isBlank() || !CATEGORIES.contains(status)
                    || !Double.isFinite(base) || !Double.isFinite(score)) throw new IllegalArgumentException();
        }
        boolean shanghai() { return id.endsWith(".SH"); }
        boolean read() { return selected(true) || status.equals("miss"); }
        boolean selected(boolean both) { return status.equals("original") || both && status.equals("added"); }
        long grade() { return (long)Math.floor(score*1e9 + 0.5); }
    }

    public record Actual(double centered, double percentile) {
        public Actual {
            if (!Double.isFinite(centered) || !(percentile>0 && percentile<=1)) throw new IllegalArgumentException();
        }
    }

    public record Year(Map<String,Object> data, Map<String,String> checks) {}

    static Map<String,Object> errors(List<FirmScore> rows, Map<String,Actual> actual) {
        var old = new DoubleSummaryStatistics();
        var current = new DoubleSummaryStatistics();
        var gap = new DoubleSummaryStatistics();
        for (var r : rows) {
            var outcome = actual.get(r.id);
            if (outcome==null) {
                gap.accept(Math.abs(r.base-r.score));
            } else {
                old.accept(Math.abs(outcome.centered-r.base));
                current.accept(Math.abs(outcome.centered-r.score));
            }
        }
        var record = new LinkedHashMap<String,Object>();
        record.put("formed", rows.size());
        record.put("observed", old.getCount());
        if (old.getCount()>=30) {
            double gain = old.getSum()-current.getSum();
            record.put("base",100*old.getAverage());
            record.put("error",100*current.getAverage());
            record.put("gain",100*gain/old.getCount());
            record.put("error_low",100*(gain-gap.getSum())/rows.size());
            record.put("error_high",100*(gain+gap.getSum())/rows.size());
        }
        return record;
    }

    // A venue gets an exact fraction of the original boundary block. The next
    // ranking can split that same quota across a different tie.
    static void fill(List<FirmScore> input, int units, int scale, Map<String,Estimate> out) {
        if (units<0 || scale<=0 || units>(long)scale*input.size()) throw new IllegalArgumentException();
        var pool = new ArrayList<>(input);
        pool.sort(Comparator.comparingLong(FirmScore::grade).reversed());
        for (int i=0; i<pool.size() && units>0;) {
            int j=i+1;
            while (j<pool.size() && pool.get(j).grade()==pool.get(i).grade()) j++;
            int size = Math.multiplyExact(j-i,scale);
            var share = new Share(Math.min(units,size),size);
            for (int x=i; x<j; x++) {
                var f=pool.get(x);
                out.put(f.id, new Estimate(f.score,share));
            }
            units-=share.num();
            i=j;
        }
    }

    static void match(List<FirmScore> pool, Map<String,Estimate> screen, Map<String,Estimate> out) {
        int whole=0, parts=0, scale=1;
        for (var f : pool) {
            var w=screen.get(f.id).weight();
            if (w.num()==w.den()) whole++;
            else if (w.num()!=0) {
                if (scale!=1 && scale!=w.den()) throw new IllegalArgumentException("More than one cutoff");
                scale=w.den();
                parts+=w.num();
            }
        }
        fill(pool,Math.addExact(Math.multiplyExact(whole,scale),parts),scale,out);
    }

    static Map<String,Object> contrast(Map<String,Estimate> a, Map<String,Estimate> b,
            Map<String,Outcome> observed) {
        var r=new LinkedHashMap<String,Object>();
        compare(a,b,observed,r);
        r.keySet().removeAll(Set.of("base","error","gain","error_low","error_high"));
        return r;
    }

    static Map<String,Object> select(List<FirmScore> all, List<List<FirmScore>> sectors,
            boolean both, Map<String,Outcome> observed, Map<String,String> checks) {
        var free=new HashMap<String,Estimate>();
        for (var r : all) free.put(r.id,new Estimate(r.score,new Share(0,1)));
        var matched=new HashMap<>(free);
        var screen=new HashMap<>(free);
        int slots=0;
        for (var pool : sectors) {
            int budget=pool.size()/5;
            slots+=budget;
            fill(pool,budget,1,free);
            fill(pool.stream().filter(r -> r.selected(both)).toList(),budget,1,screen);
            pool.stream().collect(Collectors.partitioningBy(FirmScore::shanghai)).values()
                    .forEach(rows->match(rows,screen,matched));
        }
        var result=new LinkedHashMap<String,Object>();
        for (var entry : Map.of("free",free,"matched",matched,"screen",screen).entrySet()) {
            String k=entry.getKey();
            var p=entry.getValue();
            double total=p.values().stream().mapToDouble(e->e.weight().value()).sum();
            if (Math.abs(total-slots)>1e-8) throw new IllegalArgumentException("Changed budget");
            double sh=all.stream().filter(FirmScore::shanghai).mapToDouble(r->p.get(r.id).weight().value()).sum();
            result.put(k+"_sh",sh);
            checks.put((both?"both_":"original_")+k,signature(p.entrySet().stream()
                    .map(e->e.getKey()+"|"+e.getValue().weight().text())));
        }
        result.put("screen_free",contrast(free,screen,observed));
        result.put("matched_free",contrast(free,matched,observed));
        result.put("screen_matched",contrast(matched,screen,observed));
        return result;
    }

    public static Year year(int year, int train, List<FirmScore> rows, Map<String,Actual> actual) {
        var ids=rows.stream().map(FirmScore::id).collect(Collectors.toSet());
        if (rows.size()!=ids.size() || !ids.containsAll(actual.keySet()) || actual.size()<30)
            throw new IllegalArgumentException("Invalid sales sample");
        var observed=new HashMap<String,Outcome>();
        actual.forEach((k,v)->observed.put(k,new Outcome(v.centered,v.percentile)));
        var checks=new LinkedHashMap<String,String>();
        checks.put("pool",signature(rows.stream().map(r->r.id+"|"+r.status)));
        checks.put("paired",signature(actual.keySet().stream()));
        checks.put("scores",signature(rows.stream().map(r->r.id+"|"+r.grade())));
        var status=new LinkedHashMap<String,Long>();
        for (String key : CATEGORIES) status.put(key,rows.stream().filter(r->key.equals(r.status)).count());
        var read=rows.stream().filter(FirmScore::read).toList();
        var support=new LinkedHashMap<String,Integer>();
        for (String stage : List.of("small","short","used")) {
            for (String unit : List.of("groups","firms","slots")) support.put(stage+"_"+unit,0);
        }
        var groups=read.stream().collect(Collectors.groupingBy(FirmScore::group));
        var active=new ArrayList<List<FirmScore>>();
        for (var group : groups.values()) {
            int count=group.size(), seats=count/5;
            long original=group.stream().filter(r->r.selected(false)).count();
            String kind=seats==0?"small":original<seats?"short":"used";
            support.merge(kind+"_groups",1,Integer::sum);
            support.merge(kind+"_firms",count,Integer::sum);
            support.merge(kind+"_slots",seats,Integer::sum);
            if (kind.equals("used")) active.add(group);
        }
        var score=new LinkedHashMap<String,Object>();
        score.put("all",errors(rows,actual));
        score.put("read",errors(read,actual));
        var results=new LinkedHashMap<String,Object>();
        for (boolean both : List.of(false,true)) {
            String key=both?"both":"original";
            var split=read.stream().collect(Collectors.partitioningBy(r->r.selected(both)));
            score.put(key,errors(split.get(true),actual));
            score.put("outside_"+key,errors(split.get(false),actual));
            if (!active.isEmpty()) results.put(key,select(rows,active,both,observed,checks));
        }
        return new Year(Map.of("year",year,"train",train,"status",status,"support",support,
                "accuracy",score,"comparisons",results),checks);
    }
}
