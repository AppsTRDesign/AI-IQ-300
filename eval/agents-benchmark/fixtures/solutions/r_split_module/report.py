"""Monthly sales report. Usage: python report.py [csv]  (default data/sales.csv)"""
import sys

from salesreport.__main__ import main

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/sales.csv")
