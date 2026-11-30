# lobbying/ REPORT (helper H2, 2026-11-30; written to disk by the session from the helper's reply: the harness refuses .md
# report files from a helper). Files: RECONCILE.tsv (428 lines: 379 kept, 17 corrected, 32 added), build_lobbying.py, rows/,
# raw/MANIFEST.sha256, work/recount.py + recount.out (independent recount agrees on every count), DONE.

## Searched
Fresh pull (Nov 30) of every LDA filing for Anthropic, Nvidia and six groups in the key, 2024-2026 (224 filings, 190 current
reports); Coefficient Giving, IFP, Horizon, CNAS, Carnegie and Public First Action have no filings. Bills: all 645 bills the three
sponsored or cosponsored in the 119th Congress (Mast 140, Moolenaar 371, Crawford 134), the same set the congress pack has.

## Per chairman (reports through 2026 Q3)
- Mast. H.R. 6875 (AI OVERWATCH): Anthropic 8 (3 in-house, 5 firms), Nvidia 6, both 2026 Q1-Q3, all by bill number. His State
  Department bill H.R. 5300 is named by the CAIS Action Fund (2025 Q3) and by Kyle House Group for Open Philanthropy Action Fund
  (2025 Q3, Q4). Nvidia's firm Nickles Group named the 118th-Congress ENFORCE Act (H.R. 8315), which he cosponsored, 2024 Q2-Q3.
  None of his other 137 bills is named.
- Moolenaar. GAIN AI Act (H.R. 5885): Anthropic 4, 2025 Q3-Q4 (1 by the House number, 1 by the Senate bill S. 3150 only, 1 as
  Senate amendment 3505 with the act's name, 1 by name only); Nvidia 3 (1 by number, 2 as amendment 3505); CAIS 2. Bills he
  cosponsors: H.R. 6875 (Anthropic 8 / Nvidia 6), Chip Security Act (Anthropic 5, two only by S. 1705 / Nvidia 11), MATCH Act
  (5 / 0), Remote Access Security Act (0 / 5), Ratepayer Protection Act (Anthropic's own 2026 Q3 report). Reports naming any of
  his bills: Anthropic 12, Nvidia 12.
- Crawford. No bill he sponsors is named by number. The four chip bills he cosponsors: Anthropic 12 reports (9 by a House
  number), Nvidia 12; no single report names all four. Anthropic's Q2 2026 report names S. 4615 (Senate FY2027 intelligence bill)
  a quarter before his House bill of that title existed. His FY2026 intelligence bill appears only inside the defense bills and
  was enacted within S. 1071 (Public Law 119-60).
- Committee votes (Mast voted yes on each): H.R. 6875 Jan 21, 2026 42-2, 1 abstaining (Issa); H.R. 3447 Mar 26, 2026 42-0;
  H.R. 8170 Apr 22, 2026 36-8; H.R. 2683 Apr 9, 2025 51-0; H.R. 5300 Sep 2025 27-24. None of 6875, 3447, 8170 has moved since.
- Spend: Anthropic's own reports $720,000 (2024), $3.13M (2025), $5.64M (2026 Q1-Q3). Nvidia's $4.97M (2025), $4.69M (2026
  Q1-Q3); 2024 only its two firms reported ($640,000).

## Changes from the repo
1. GAIN AI Act line (CT24, README l.106, Moolenaar's glance line): 4 Anthropic reports; the repo left out Fierce Government
   Relations' report naming S. 3150, which its own family table counted.
2. "Reports naming other bills of his were not counted", "(cosponsors both)", "not searched: bills other than the two chip
   bills" (CT42, glance, README l.193): corrected by the widened search.
3. Senate cosponsor counts grew: S. 4456 12 (was 10), S. 1705 22 (21), S. 3519 7 (6); 4 backers added.
4. The API now names Aquia's registrant "AQUIA GROUP INC." on its 7 rows; the repo's builder read only 3-5 digit bill numbers
   (missed H.R. 1, not a bill of the three).
5. Kept after checking: CT03 (8 and 6), events CE03-CE20, CS01, CS06, CT12, CT60, the official titles, Banks amendment Aug 1, 2025.

## Faults in the congress pack (not edited)
- Crawford card 1: "9 reports name the 4 chip-export bills"; none names all four.
- Chip Security Act printed as 3 Anthropic reports; it is 5 counting the two naming S. 1705 (pack gap G189).
- Moolenaar's GAIN AI Act printed 1 / 1; on all bases 4 / 3.

## Open
- Oct-Dec 2026 lobbying reports public 2027-01-20.
- 2024 reports read by bill number only, not by name.
- The four 2025-26 committee vote tallies read from page images without a text layer; each matches the bill record; an
  independent reader should confirm.
- raw/ is 60 MB, 53 MB govinfo bulk bill-status zips: S4 decides zips vs the 645 extracted records.

## Correction, Nov 30, 2026: the sentence of reports.tsv on the chairmen's bills
A number reader (round 5 of the cards) found that the words of a report row said "names N bill number(s), of them the chairmen's X"
with X every chairmen's bill the report reaches by any route, so a report that named one number (LB-RP223: H.R. 8595) was said to
name the chairmen's H.R. 22 and H.R. 7296, which it reaches only as a portion of H.R. 8595 (not decidable). The sentence now lists
under "of them" only the chairmen's bills among the numbers named, and gives each other bill by its route, from how_named in
reports_naming_bills.tsv: "by its Senate number, S. N", "as Senate amendment N", "by name", or "only as a portion of H.R. N (not
decidable)". 21 rows of reports.tsv change, in their words only; no row id moves, and no other table changes. The column
chairmen_bills_named still lists every chairmen's bill a report reaches by any route, as before.
