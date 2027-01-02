"""Offline hog-cycle checks. Emits private JSON to stdout, never fetches data."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from datetime import date
from hashlib import sha256
import json
from math import isfinite, prod, sqrt
from pathlib import Path
from statistics import linear_regression, mean, median, stdev


FIRMS = ('muyuan', 'wens', 'haid')
WINDOWS = {'before': (-20, -1), 'reaction': (0, 1), 'later': (2, 20)}


def stats(values):
    if not values:
        return {'n': 0}
    return dict(n=len(values), mean=mean(values), median=median(values),
                positive=sum(x > 0 for x in values), worst=min(values))


def quotes(rows):
    out = {}
    for day, op, close, high, low, volume, *_ in rows:
        if date.fromisoformat(day).isoformat() != day or day in out:
            raise ValueError('Expected unique ISO trading dates')
        prices = tuple(map(float, (op, close, high, low)))
        if not all(isfinite(p) and p > 0 for p in prices) or not float(volume) > 0:
            raise ValueError('Invalid trading quote')
        out[day] = prices
    return out


def event(days, market, stock, notice, strict, cost):
    anchor = (bisect_right if strict else bisect_left)(days, notice)
    if not stock or notice < min(stock):
        return {'excluded': 'before_series'}
    if anchor < 141 or anchor + 20 >= len(days):
        return {'excluded': 'index_boundary'}
    # 120 regression returns and 41 event returns require 162 consecutive closes.
    dates = days[anchor-141:anchor+21]
    if any(d not in stock for d in dates):
        return {'excluded': 'missing_stock_session'}

    def changes(prices):
        return [prices[b][1] / prices[a][1] - 1 for a, b in zip(dates, dates[1:])]

    x, y = changes(market), changes(stock)
    if not stdev(x[:120]):
        return {'excluded': 'constant_market'}
    beta, alpha = linear_regression(x[:120], y[:120])
    residuals = [r - alpha - beta * m for m, r in zip(x, y)]
    sigma = sqrt(sum(v*v for v in residuals[:120]) / 118)
    if sigma < 1e-12:
        return {'excluded': 'no_residual_variance'}
    ar = residuals[120:]
    car = {key: sum(ar[a+20:b+21]) for key, (a, b) in WINDOWS.items()}
    d0, d1 = days[anchor:anchor+2]
    opening, close, high, low = stock[d0]
    exit_open, exit_close, hi1, lo1 = stock[d1]
    prev = stock[days[anchor-1]][1]
    # Conservative flag, not an exchange price-limit or fill reconstruction.
    flagged = ((high == low and opening / prev >= 1.09) or
               (hi1 == lo1 and exit_close / close <= .91))
    gross = exit_close / opening - 1
    bench = market[d1][1] / market[d0][0] - 1
    return dict(day=d0, exit=d1, alpha=alpha, beta=beta, sigma=sigma,
                ar=ar, sar=[v/sigma for v in ar], car=car,
                trade=dict(gross=gross, next_open=exit_open/opening-1,
                           net=gross-cost, market=bench, excess=gross-cost-bench,
                           flagged=flagged))


def summarize(rows):
    ok = [r for r in rows if 'trade' in r]
    groups = {}
    for kind in ['all', *sorted({r['kind'] for r in rows})]:
        subset = [r for r in ok if kind == 'all' or r['kind'] == kind]
        trades = [r['trade'] for r in subset if not r['trade']['flagged']]
        groups[kind] = dict(n=len(subset), flagged=len(subset)-len(trades),
                            car={k: stats([r['car'][k] for r in subset]) for k in WINDOWS},
                            trade={k: stats([t[k] for t in trades]) for k in
                                   ('gross', 'net', 'excess', 'next_open')})
    return dict(total=len(rows), excluded=Counter(r['excluded'] for r in rows if 'excluded' in r),
                groups=groups, events=rows)


def two_prices(days, stocks, calendar):
    """Gross sensitivity for unambiguous growth notices, without a full event window."""
    gross = []
    for (firm, notice), types in sorted(calendar.items()):
        if types != {'预增'}:
            continue
        stock = stocks[firm]
        i = bisect_right(days, notice)
        if stock and notice >= min(stock) and i + 1 < len(days):
            buy, sell = stock.get(days[i]), stock.get(days[i + 1])
            if buy and sell:
                gross.append(sell[1] / buy[0] - 1)
    return stats(gross)


def replay(raw, daily, cost):
    market = quotes(daily['csi300'])
    days = sorted(market)
    stocks = {firm: quotes(daily[firm]) for firm in FIRMS}
    results = {}
    for scope in ('parent', 'all_metrics'):
        calendar = defaultdict(set)
        for firm, reports in raw.items():
            for r in reports:
                if scope == 'parent' and r['PREDICT_FINANCE_CODE'] != '004':
                    continue
                notice = date.fromisoformat(r['NOTICE_DATE'][:10]).isoformat()
                calendar[firm, notice].add(r['PREDICT_TYPE'])
        for strict in (True, False):
            rows = []
            for (firm, notice), types in sorted(calendar.items()):
                kind = next(iter(types)) if len(types) == 1 else 'mixed'
                rows.append(dict(firm=firm, notice=notice, kind=kind, types=sorted(types),
                                 **event(days, market, stocks[firm], notice, strict, cost)))
            result = summarize(rows)
            if strict:
                result['two_price_gross'] = two_prices(days, stocks, calendar)
            results[scope + ('_next' if strict else '_same')] = result
    return results


def portfolio(returns):
    nav = peak = 1
    drawdown = 0
    for change in returns:
        nav *= 1 + change
        peak = max(peak, nav)
        drawdown = min(drawdown, nav/peak - 1)
    return dict(n=len(returns), annual=nav**(12/len(returns))-1,
                volatility=stdev(returns)*sqrt(12), drawdown=drawdown)


def operating(months, quarters):
    for records, field, step in [(months, 'month', 1), (quarters, 'end', 3)]:
        stamps = [date.fromisoformat(r[field]+'-01') for r in records]
        serial = [d.year*12+d.month for d in stamps]
        if not serial or any(b-a != step for a, b in zip(serial, serial[1:])):
            raise ValueError('Nonconsecutive periods')
    shock = [r for r in quarters if float(r['pig_yoy']) > .2]
    q = dict(n=len(quarters), shocks=len(shock),
             lower_margin=sum(float(r['gm_delta']) < 0 for r in shock),
             higher_profit=sum(float(r['profit_yoy']) > 0 for r in shock))
    comparison = {}
    for start in [months[0]['month'], '2021-01']:
        sample = [r for r in months if r['month'] >= start]
        if len(sample) < 2:
            continue
        sh = [float(r['SH']) for r in sample]
        my = [float(r['MY']) for r in sample]
        mix = [.8*a+.2*b for a,b in zip(sh,my)]
        bad = [i for i,r in enumerate(sample) if float(r['hog']) >= .1 and sh[i] < 0]
        comparison[start] = dict(sh=portfolio(sh), mix=portfolio(mix),
                                 cash=portfolio([.8*a for a in sh]), bad=len(bad),
                                 helped=sum(mix[i] > sh[i] for i in bad),
                                 beat_cash=sum(mix[i] > .8*sh[i] for i in bad),
                                 positive=sum(mix[i] > 0 for i in bad))
    # At month i close use i-1 versus all earlier values. No strike based on future ranks.
    hog = [float(r['hog_avg']) for r in months]
    rotation = {}
    for start in [months[0]['month'], '2021-01']:
        paths = defaultdict(list)
        for i in range(5, len(months)):
            if months[i]['month'] < start:
                continue
            down = hog[i-2] < hog[i-5]
            sh, my = float(months[i]['SH']), float(months[i]['MY'])
            for name, weight in [('down', .2 if down else 0), ('reverse', 0 if down else .2),
                                 ('static', .1), ('processor', 0)]:
                paths[name].append((1-weight)*sh + weight*my)
            paths['cash'].append(.9*sh)
        if len(paths.get('down', [])) > 1:
            rotation[max(start, months[5]['month'])] = {k: portfolio(v) for k, v in paths.items()}
    forward = {}
    for horizon in (12, 36):
        bins = {'low': [], 'middle': [], 'high': []}
        for i in range(37, len(months)-horizon):
            rank = sum(p <= hog[i-1] for p in hog[:i-1]) / (i-1)
            key = 'low' if rank <= .2 else 'high' if rank >= .8 else 'middle'
            period = months[i+1:i+1+horizon]
            bins[key].append(prod(1+float(r['SH']) for r in period)-1)
        forward[horizon] = {k: stats(v) for k,v in bins.items()}
    return dict(quarters=q, portfolios=comparison, rotation=rotation, forward=forward)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('daily', 'forecasts', 'monthly', 'quarterly'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--cost-bps', type=float, default=20)
    args = parser.parse_args()
    if not 0 <= args.cost_bps < 10000:
        parser.error('Invalid round-trip cost')
    fingerprints = {}

    def read(path):
        content = path.read_bytes()
        fingerprints[path.name] = sha256(content).hexdigest()
        return content.decode('utf-8-sig')

    forecasts = {}
    for firm, code in zip(FIRMS, ['002714', '300498', '002311']):
        response = json.loads(read(args.forecasts / (firm+'-predict.json')))['result']
        rows = response['data']
        if not rows or len(rows) != response['count'] or any(r['SECURITY_CODE'] != code for r in rows):
            parser.error('Missing forecasts or wrong issuer: '+firm)
        forecasts[firm] = rows
    daily = json.loads(read(args.daily))
    study = operating(*[list(csv.DictReader(read(p).splitlines())) for p in (args.monthly, args.quarterly)])
    print(json.dumps(dict(cost_bps=args.cost_bps, inputs=fingerprints, study=study,
                          replay=replay(forecasts, daily, args.cost_bps/10000)),
                     ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':
    main()
