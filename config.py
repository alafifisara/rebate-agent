from pathlib import Path

APP_NAME = "RebateRoute"
MODEL = "claude-opus-5-5"
EFFORT = "medium"
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
QUESTION_ESTIMATE = 15  # "around 15 questions": said by the agent and shown in the panel
