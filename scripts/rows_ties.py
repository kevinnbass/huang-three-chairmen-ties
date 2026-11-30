"""The three chairmen's header facts and the employees' gift lines of the three-chairmen figure (nv13, v4), read from research/.
research/nv13_members.csv and research/employee_gifts.csv are written by scripts/derive_research.py from data/committees/ and data/money/."""
import csv
from pathlib import Path
R = Path(__file__).resolve().parents[1] / 'research'
csv.field_size_limit(10**9)
THREE = ['mast', 'moolenaar', 'crawford']


def table(name):
    p = R / name
    return list(csv.DictReader(open(p, newline=''))) if p.exists() else []


def gifts():
    """One row per FEC line counted for the three chairmen (data/money/rows/employee_gifts.tsv, found lines)."""
    return table('employee_gifts.csv')


def members():
    """The three chairmen's header facts (name, role line, pages naming each)."""
    return {r['key']: r for r in table('nv13_members.csv')}
