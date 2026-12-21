"""Settings shared by every part of the package."""
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
FUELS = ["diesel", "petrol", "kerosene"]
# World price that drives each pump price (chosen in Stage 7 of the fuel project)
INPUT = {"diesel": "crude_kes_litre", "petrol": "petrol_ref_kes_litre", "kerosene": "kerosene_ref_kes_litre"}
FRED_FILE = {"diesel": "DDFUELUSGULF", "petrol": "DGASUSGULF", "kerosene": "DJFUELUSGULF"}
FEATURES = ["input_1m_ago", "input_2m_ago"]
TRAIN_START = "2012"
THRESHOLDS = [i * 0.25 for i in range(25)]  # hold lines tested: 0 to 6 percent
