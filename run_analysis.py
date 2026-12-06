"""
run_analysis.py
---------------
Master runner: executes all analysis modules in dependency order.
Run from the project root: python run_analysis.py
"""
import logging
import sys
import traceback
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def run_step(label, module_path):
    logger.info("=" * 60)
    logger.info("STEP: %s", label)
    logger.info("=" * 60)
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(label, module_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.run()
        logger.info("  ✓ %s complete", label)
        return True
    except Exception as exc:
        logger.error("  ✗ %s FAILED: %s", label, exc)
        traceback.print_exc()
        return False


steps = [
    ("watershed_analysis",     ROOT / "src" / "analysis" / "watershed_analysis.py"),
    ("impervious_analysis",    ROOT / "src" / "analysis" / "impervious_analysis.py"),
    ("flood_analysis",         ROOT / "src" / "analysis" / "flood_analysis.py"),
    ("infrastructure_analysis",ROOT / "src" / "analysis" / "infrastructure_analysis.py"),
    ("terrain_analysis",       ROOT / "src" / "analysis" / "terrain_analysis.py"),
]

results = {}
for label, path in steps:
    ok = run_step(label, path)
    results[label] = ok

logger.info("\n" + "=" * 60)
logger.info("Analysis Summary")
logger.info("=" * 60)
for label, ok in results.items():
    logger.info("  %s  %s", "✓" if ok else "✗", label)
