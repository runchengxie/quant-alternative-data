"""Run a study or data tool from the source checkout."""
import argparse
import runpy
import sys

# Only these modules are command-line programs. Each owns its own argument parser.
COMMANDS = {
    "release-coverage": "evaluation.release_coverage",
    "event-study": "evaluation.event_study",
    "hog-cycle": "evaluation.hog_cycle",
    "audit-filings": "research.cn_rd.audit_filings",
    "review-headers": "research.cn_rd.review_headers",
    "milestones": "research.cn_rd.milestones",
    "cn1": "research.cn_rd.cn1",
    "commercial": "research.cn_rd.commercial",
    "holdout": "research.cn_rd.holdout",
    "expansion": "research.cn_rd.expansion",
    "panel-study": "research.cn_rd.panel_study",
    "archive-growth": "evaluation.archive_growth",
    "research-panel": "evaluation.research_panel",
    "annual-windows": "evaluation.windows",
    "revenue-scan": "evaluation.receipts",
    "revenue-pairs": "evaluation.revenue_pairs",
    "revenue-pages": "evaluation.revenue_pages",
    "revenue-continuations": "evaluation.revenue_continuations",
    "revenue-periods": "evaluation.revenue_periods",
    "business-manifests": "evaluation.business_manifest",
    "business-pages": "evaluation.business_pages",
    "gross-impact": "evaluation.gross_impact",
    "gross-profit": "evaluation.gross_profit",
    "parser-benchmark": "evaluation.benchmarks.cli",
    "income-check": "evaluation.income_check",
    "decade": "evaluation.decade",
    "rd-markets": "evaluation.rd_comparison",
    "cash-forecast": "evaluation.cash_forecast",
    "kr-cash": "evaluation.kr_cash",
    "kr-annual": "evaluation.kr_annual",
    "profit-ranks": "evaluation.profit_ranks",
    "profit-pairs": "evaluation.profit_pairs",
    "us-pair-gaps": "evaluation.us_pair_gaps",
    "profit-spreads": "evaluation.profit_spreads",
    "jp-ledger": "evaluation.jp_ledger",
    "jp-reviews": "evaluation.jp_reviews",
    "rd-sales": "evaluation.rd_sales",
    "rd-selection": "evaluation.rd_selection",
    "inventory": "evaluation.inventory",
    "inventory-results": "evaluation.inventory_results",
    "inventory-mix": "evaluation.inventory_mix",
    "annual-evidence": "evaluation.annual_evidence",
    "rd-annual": "evaluation.rd_annual",
    "rd-cases": "evaluation.rd_cases",
    "rd-coverage": "evaluation.rd_archive",
    "rd-pages": "evaluation.rd_pages",
    "exit-evidence": "evaluation.exit_evidence",
    "decade-report": "evaluation.decade_report",
    "decade-sensitivity": "evaluation.decade_sensitivity",
    "international": "evaluation.international",
    "us-vintages": "evaluation.us_study",
    "statement-recovery": "evaluation.statement_recovery",
    "layout-batch": "evaluation.layout_batch",
    "discussion-replay": "evaluation.discussion_replay",
    "filing-review": "evaluation.filing_review",
    "statement-check": "evaluation.statement_check",
    "revenue-query": "evaluation.revenue_query",
    "us1": "research.us_earnings.pilot",
    "us-html": "research.us_earnings.local_html",
    "announcements": "research.us_earnings.announcements",
    "x1": "research.cross_market.compare",
    "baselines": "market_baselines",
    "synthetic": "market_baselines.synthetic",
    "coverage": "universe.coverage",
    "match-cn": "universe.match_cn",
    "us-universe": "universe.us_universe",
    "cn-text": "processing.cn_text",
    "filings": "processing.filings",
    "cninfo-catalog": "processing.desk_catalog",
    "archive": "collection.archive",
    "cn-queue": "collection.cn_queue",
    "cn-intake-plan": "collection.intake_plan",
    "cn-collect": "collection.cn_collect",
    "fy25-gaps": "collection.fy25_gaps",
    "sec-watch": "collection.sec_watch",
    "market-queue": "collection.market_queue",
    "sec-bulk": "collection.sec_bulk",
    "sec-cash": "evaluation.sec_cash",
    "us-joint": "evaluation.sec_joint",
    "sec-batch": "collection.sec_batch",
    "sec-collect": "collection.sec_collect",
    "sec-window": "collection.sec_window",
    "tw-daily": "collection.tw_daily",
    "tw-audit": "collection.tw_audit",
}


def main():
    groups = {}
    for name, module in COMMANDS.items():
        group = module.split(".")[0]
        groups.setdefault(group, []).append(name)
    listing = "\n".join(f"  {group:18} {', '.join(names)}" for group, names in groups.items())
    parser = argparse.ArgumentParser(
        prog=f"python -m {__package__}", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"Commands by package\n{listing}\n\nTry: python -m {__package__} holdout draw")
    parser.add_argument("command", metavar="COMMAND", choices=COMMANDS, help="use COMMAND --help for options")
    parser.add_argument("args", nargs=argparse.REMAINDER, help=argparse.SUPPRESS)
    args = parser.parse_args()
    sys.argv = [f"{parser.prog} {args.command}", *args.args]
    runpy.run_module(f"{__package__}.{COMMANDS[args.command]}", run_name="__main__")


if __name__ == "__main__":
    main()
