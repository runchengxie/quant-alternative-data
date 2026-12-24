"""Compatibility entry point. Implementation: src.quant_alternative_data.cn1_holdout.holdout."""
if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.quant_alternative_data.cn1_holdout.holdout import *  # noqa: F403

if __name__ == "__main__":
    main()
