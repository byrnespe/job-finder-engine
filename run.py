"""Entry point: run `python run.py` or `python -m app.main`"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.main import main

if __name__ == "__main__":
    main()
