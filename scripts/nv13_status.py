"""The kicker and the status sentence of the three-chairmen figure (nv13), in one place so that the build and the checks print the same words.
Its numbers are read from research/nv13_numbers.csv (scripts/derive_research.py writes it from data/*/rows/)."""
import csv
from pathlib import Path
KICKER = 'Huang resignation · dated public records, Nov 2026 · draft, v4'
_N = {r['key']: r['value'] for r in csv.DictReader(open(Path(__file__).resolve().parents[1] / 'research' / 'nv13_numbers.csv', newline=''))}
_W = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine'}
_g = lambda m: (f'${float(_N[f"emp:anthropic:{m}"]):,.0f} from {_W[int(_N[f"emp_people:anthropic:{m}"])]} people, not ${float(_N[f"old:emp:anthropic:{m}"]):,.0f} from '
                f'{_W[int(_N[f"old:emp_people:anthropic:{m}"])]}')
STATUS_V4 = ('<b>Status:</b> draft, fourth version, of Nov 30, 2026. Every record was read again from its source on Nov 29 to 30, 2026, and every number here is rebuilt by '
             'the repository\'s scripts from the records saved in its data/ folder (python3 scripts/build_all.py). Among the corrections to the third version (CHANGES.md lists each, with its cause): '
             'the employees\' gifts now include lines filed with the company\'s name in the occupation field or misspelt, and lines filed after the third version\'s files were read '
             f'(Mast {_g("mast")}; Moolenaar {_g("moolenaar")}; Crawford {_g("crawford")}); ranks are within the House over all {_N["house_members"]} members; '
             f'{_W[int(_N["lobby:anthropic:moolenaar:own_bill"])]} reports filed for Anthropic name the GAIN AI Act; Nvidia\'s part of Anthropic\'s stock placement is given; and Public First Action\'s TV spots, '
             'the closed roundtable with Anthropic\'s chief executive and an adviser to Anthropic testifying to Crawford\'s committee are added. '
             'Three independent audits, by a model from another maker, read the third version and its rows against the saved copies; this fourth version has been checked by script only, '
             'and its rows have not yet been read by an independent reader.')
# The published figure draws the ties to Anthropic only (fig_ties(scope='anthropic')). The fuller version (scope='both') also draws the
# same records for Nvidia; it is kept by the builder, not published.
SCOPE = 'anthropic'
PUBLISHED_STATUS = STATUS_V4
