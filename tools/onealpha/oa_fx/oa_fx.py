#!/usr/bin/env python3
"""OneAlpha effects (standalone).

  .venv/bin/python oa_fx.py --list
  .venv/bin/python oa_fx.py --plan plan.json in.mp4 out.mp4
  .venv/bin/python oa_fx.py --plan plan.json in.mp4 check.png --still 4.5,9.2
  .venv/bin/python oa_fx.py checklist in.mp4 out.mp4 --start 3 --end 5 --opt title="Why OneAlpha" --text "A|B|C"
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine, effects  # noqa: F401  (effects registers itself)

if __name__ == '__main__':
    engine.run()
