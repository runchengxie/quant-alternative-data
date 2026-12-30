package filings.kr;

import static filings.AuditValues.signature;
import static filings.kr.DartRows.FIELDS;
import static filings.kr.DartRows.line;

import filings.kr.DartRows.Item;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.function.Predicate;
import java.util.stream.Collectors;

/** Distinguish an accepted line, a complete set of amounts and an eligible issuer. */
record DartYear(Map<String,Object> proof, Map<String,Statement> archive,
                Map<String,Statement> strict, Map<String,Statement> uniform) {
    private static final Set<String> MARKETS = Set.of("KOSDAQ-listed","KOSPI-listed");

    private static Long amount(List<Item> items, String field, boolean prior, boolean ignoreBlanks) {
        var values = new HashSet<Long>();
        for (Item row : items) if (row.field().equals(field)) {
            Long value = prior ? row.prior() : row.current();
            if (value!=null || !ignoreBlanks) values.add(value);
        }
        return values.size()==1 ? values.iterator().next() : null;
    }

    private static List<String> broad(List<Item> rows) {
        var result = new ArrayList<String>();
        var dates = rows.stream().collect(Collectors.groupingBy(r -> line(r.code(),r.end())));
        dates.forEach((key,items) -> {
            Long assets=amount(items,"assets",false,true);
            Long profit=amount(items,"profit",false,true);
            Long cash=amount(items,"cash",false,true);
            if (assets!=null && assets>0 && profit!=null && cash!=null)
                result.add(key+"|"+line(assets,profit,cash));
        });
        return result;
    }

    private static Map<String,Statement> panel(List<Item> rows, Predicate<Item> use) {
        var result = new TreeMap<String,Statement>();
        var byCode = rows.stream().filter(use).collect(Collectors.groupingBy(Item::code));
        byCode.forEach((code,items) -> {
            Item first=items.getFirst();
            var end=first.end();
            if (end.getMonthValue()!=12 || end.getDayOfMonth()!=31 || !MARKETS.contains(first.market())
                    || first.name().isEmpty() || !first.sector().matches("[0-9]{3}")
                    || first.sector().matches("6[456][0-9]")) return;
            for (Item r : items) {
                if (!r.end().equals(end) || !r.month().equals("12") || !first.name().equals(r.name())
                        || !first.market().equals(r.market()) || !first.sector().equals(r.sector())) return;
            }
            Long assets=amount(items,"assets",false,false);
            Long profit=amount(items,"profit",false,false);
            if (assets==null || assets<=0 || profit==null) return;
            result.put(code, new Statement(code,end.getYear(),first.name(),first.sector(),assets,profit,
                    amount(items,"cash",false,false),amount(items,"assets",true,false),
                    amount(items,"profit",true,false),amount(items,"cash",true,false)));
        });
        return result;
    }

    private static String digest(Map<String,Statement> panel) {
        return signature(panel.values().stream().map(s -> line(s.code(),s.name(),s.sector(),s.assets(),
                s.profit(),s.cash(),s.priorAssets(),s.priorProfit(),s.priorCash())));
    }

    private static Map<String,Integer> groups() {
        return new TreeMap<>(Map.of("explicit",0,"mixed",0,"implicit",0));
    }

    private static String group(List<Item> rows) {
        if (rows.isEmpty()) throw new IllegalArgumentException("Empty source group");
        long implicit=rows.stream().filter(Item::implicit).count();
        if (implicit==0) return "explicit";
        return implicit==rows.size() ? "implicit" : "mixed";
    }

    private static long complete(Map<String,Statement> panel) {
        return panel.values().stream().filter(r -> r.cash()!=null).count();
    }

    static DartYear build(int year, DartRows source) {
        var original = source.items.stream().filter(r -> year>=2023 || !r.implicit()).toList();
        var archive = panel(original,r -> true);
        var strict = panel(source.items,r -> !r.implicit());
        var uniform = panel(source.items,r -> true);
        var broad = broad(original);
        var together = groups();
        var fields = new TreeMap<String,Map<String,Integer>>();
        for (String name : FIELDS) {
            fields.put(name,groups());
            fields.get(name).put("unsupported",0);
        }
        var patterns = new ArrayList<>(Collections.nCopies(8,0));
        var byCode = original.stream().collect(Collectors.groupingBy(Item::code));
        for (Statement s : archive.values()) {
            if (s.cash()==null) continue;
            var items=byCode.get(s.code());
            together.merge(group(items),1,Integer::sum);
            int mask=0;
            var values=List.of(s.assets(),s.profit(),s.cash());
            for (int i=0;i<FIELDS.size();i++) {
                String field=FIELDS.get(i);
                var parts=items.stream().filter(r -> r.field().equals(field)).toList();
                var counter=fields.get(field);
                String label=group(parts);
                counter.merge(label,1,Integer::sum);
                if (!label.equals("explicit")) mask|=1<<i;
                Long value=values.get(i);
                if (parts.stream().noneMatch(r -> !r.implicit() && value.equals(r.current())))
                    counter.merge("unsupported",1,Integer::sum);
            }
            patterns.set(mask,patterns.get(mask)+1);
        }
        var out = new LinkedHashMap<String,Object>();
        out.put("year",year);
        out.put("labels",source.labels);
        out.put("rawHash",signature(source.items.stream().map(Item::canonical)));
        out.put("broad",broad.size());
        out.put("broadHash",signature(broad.stream()));
        out.put("eligible",complete(archive));
        out.put("outcomes",archive.size());
        out.put("archiveHash",digest(archive));
        out.put("strictEligible",complete(strict));
        out.put("strictOutcomes",strict.size());
        out.put("strictHash",digest(strict));
        out.put("early",source.items.size()-original.size());
        out.put("uniformEligible",complete(uniform));
        out.put("uniformOutcomes",uniform.size());
        out.put("uniformHash",digest(uniform));
        out.putAll(together);
        out.put("fields",fields);
        out.put("patterns",patterns);
        return new DartYear(out,archive,strict,uniform);
    }
}
