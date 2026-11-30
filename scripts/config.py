"""Loads config.json from the repo root. Every script reads the candidate's name, resume filename
and search filters from here, so config.json is the only file to edit when someone else uses the repo."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
NAME = CONFIG["candidate"]["name"]
RESUME_FILENAME = CONFIG["candidate"]["resume_filename"]
WHERE_DEFAULT = CONFIG["resume"]["where_default"]
SEARCH = CONFIG["search"]
