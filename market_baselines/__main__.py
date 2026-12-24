import argparse
import json

from .engine import Dataset, read_tables


def main():
    parser = argparse.ArgumentParser(prog="python3 -m market_baselines",
                                     description="Run the market-only baselines offline.")
    parser.add_argument("folder", help="folder with the four CSV tables and config.json")
    parser.add_argument("--json", action="store_true", help="print signals and all evidence")
    args = parser.parse_args()
    try:
        result = Dataset(*read_tables(args.folder)).run()
    except (ValueError, KeyError, OSError) as error:
        parser.error(f"{type(error).__name__}: {error}")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2,
                         default=lambda v: v.isoformat()))
        return
    print(f"{result['dataset']} (synthetic={result['synthetic']})")
    for row in result["comparison"]:
        print(f"\n{row['task']} {row['mode']} scored={row['scored']} excluded={row['excluded']}")
        for name in ("baseline", "augmented"):
            if row[name]:
                m = row[name]
                print(f"  {name:<9} mae={m['mae']:.6f} rmse={m['rmse']:.6f} "
                      f"sign_hits={m['sign_hits']}/{row['scored']}")


if __name__ == "__main__":
    main()
