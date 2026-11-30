# money/ REPORT (helper H1, 2026-11-30T02:09Z; written to disk by the session from the helper's reply, which the harness kept
# from writing a file of this name). Rules, congress-pack faults and gaps are also rows/rules_and_gaps.tsv (built by build_money.py).

`python3 -I build_money.py --check` exits 0; a planted byte made it exit 1 (the helper's control). raw/: 343 files, 25 MB,
raw/MANIFEST.sha256. rows/: 13 kinds, 157 rows. RECONCILE.tsv: 33 statements.

## Corrected numbers (count from the committees' own filings; equals the congress pack's card totals)

| | total | people | gifts | span | House rank (of 433) | share of campaign receipts |
|---|---|---|---|---|---|---|
| Mast | $57,000 | 7 | 10 | Oct 6, 2025 – May 11, 2026 | 10 | 0.96% ($49,000 of $5,097,731.89) |
| Moolenaar | $31,750 | 6 | 7 | Sep 29, 2025 – Oct 14, 2026 | 51 | 1.53% ($31,750 of $2,068,418.39) |
| Crawford | $45,500 | 3 | 5 | Sep 11, 2025 – Oct 5, 2026 | 23 | 0.92% ($10,500 of $1,135,655.28) |

Rank: within the House over every serving member, zeros included (House Clerk list of Nov 3, 2026: 433 serving, 2 vacant).
Share: dollars the campaign committee itself reported, over its receipts Jan 1, 2025 – Oct 14, 2026. The repo's old basis
(bulk + API lines) rebuilds exactly: $43,000/5 rank 38, $28,000/4 joint 68, $42,000/2 rank 39, now among 152 members.

## Changes from the repo and why
- Mast +$14,000, +2 people: two $7,000 gifts (Apr 29 and May 11, 2026) filed with employer and occupation swapped ("ANTHROPIC"
  in the occupation field; file 2043226).
- Moolenaar +$3,750, +2: $3,500 (Oct 6) and $250 (Oct 14) on the pre-general report filed Oct 22; neither the Nov 13 bulk file
  nor the repo's API pull had them.
- Crawford +$3,500, +1: Jul 22, 2026, employer misspelt "ANTRHOPIC" (file 2025883).
- Ranks: the repo ranked among the 154 members of both chambers with a gift; Kevin's rule ranks within the chamber over everyone.
- Shares: the repo set joint-committee money against campaign receipts (Crawford 3.7%); Crawford Victory Committee still held
  its $35,000 on Oct 14, nothing transferred out since the Oct 5 gift.
- Mast Victory Committee's $17,000: $9,000 reached Mast for Congress, $5,000 Valor PAC; $3,000 on neither report (the committee
  paid the NRCC afterwards). The repo said this could not be seen.
- The three together: $134,250 from 11 people, $76,000 dated Apr 29 – May 20, 2026 (repo $113,000 and $62,000).
- Base rate: 212 of 533 serving members, $7,145,848 in 1,316 lines, 125 D / 85 R / 2 I (repo 154 of 535, $4.6M, 788, 89/64/1).
- AnthroPAC base rate: 81 members, $195,750 (repo 78, $190,250): the repo missed the Senate committees of Hern, Husted, Moody.
- Trade PACs: SIA 13 candidates, ITI 38 by their own reports (repo 11 and 35, from the lagging bulk file).

## Kept
AnthroPAC Mast $2,500 and Crawford $1,000 (both Jul 7, 2026), none to Moolenaar through Oct 14. ARI's PACs $2,500 Mast,
$2,500 Moolenaar via joint committee, $1,000 Crawford; 115 candidates / $279,000 to Sep 30 on both routes (through Oct 14:
117 / $284,500, plus $122,500 to joint, leadership and party committees). Trade PACs $4,500 to Mast from SIA and ITI (they list
Nvidia, not Anthropic; TechNet lists both, re-read Nov 30). Lobbyists, firm rule: every repo figure; under the congress pack's
listed-lobbyist rule: Crawford $3,500 on Anthropic's side; Mast $1,500 and Moolenaar $2,625 on Nvidia's. Public First and Public
First Action as the repo says (PFA's one FEC filing is an electioneering notice on an ad about Rep. Budzinski). Nvidia: nothing
to the three from Nvidia-employed givers or Nvidia's PAC. Campaign receipts: report sums equal the FEC candidate summary.

## Identity verdicts
- A039 (Ziegler): one person. Moolenaar's committee reports an aggregate of $7,000 on the Apr 2026 gift (SF 94103) = $4,000 of
  Sep 2025 (Berkeley 94704) + $3,000, exactly filling the $3,500 primary and general limits; employer and occupation match.
  If wrong, Mast and Moolenaar each gain one person.
- A008 (Lofgren): one person, same Burlingame 94010 street address on every line; $49,000 to the three. Ziegler also gave to
  all three ($21,000).

## Faults in the congress pack (not edited)
- Moolenaar and Crawford dossiers still label Oct 2026 lines "dated after the cutoff" though the no-cutoff ruling counts them.
- 212 of the ledger's 1,423 rows point to no filing line on disk; carried as ledger rows, not re-read.

## Open gaps
- Moolenaar's rank would be 50 if Rep. Katherine Clark's $12,000 line (not re-read) did not count.
- "Listed" status of the groups' lobbyists ($1,000 Mast, $500 Moolenaar) not re-derived.
- Trade groups' member counts not recounted.
- FEC post-general reports public 2026-12-04 (incl. where Crawford Victory's $35,000 went).
- LD-203 for Jul–Dec 2026 public about 2027-02-02.

## Round 2 (2026-11-30 UTC)
- **Clark's $12,000 line is on file:** the Katherine Clark Majority Fund's Q2 2026 report (file 1993726, line 18) shows $12,500 on Jun 29, 2026, employer Anthropic, PBC; its Q3 report shows a $500 refund on Jul 2. Net $12,000; her total stays $42,500. **Moolenaar's rank is 51 of 433, settled.**
- **Ledger rows that named no filing line:** of 212 such rows, 105 belong to serving members (the other 107 to the two candidate sets, which enter no rank). I re-read all 105 (`work/reread_ledger.py` writes `raw/fec/all_members/reread_lines.tsv`; the rows are in `rows/reread.tsv`) from the committees' own e-filings in every version, the FEC bulk and API lines, the lake, and the FEC API records the congress pack saved. 86 rows read, 12 in doubt (the amount on file differs, or the line found does not name Anthropic), 7 not found.
- **Ranks on lines read on file only:** they do not move: Mast 10, Moolenaar 51, Crawford 23 of 433. Base rate: still 212 of 533 members; $7,062,348 on lines read vs $7,145,848 counted, with $83,500 in the 19 doubtful or unfound rows.
- **How firm each rank is** (`rows/rank_neighbours.tsv`, House members within $5,000):
  - Mast: 3 above (nearest Lawler, $3,357 above), 2 below.
  - Moolenaar: 13 above (Strickland, $750 above), 14 below (Tran, $75 below). His rank is the most fragile of the three.
  - Crawford: 10 above (Auchincloss, $750 above), 7 below (Rogers, $500 below).
  - Every neighbour's lines were read, except $3,500 of Rep. Casar's (Casar is below Moolenaar).
- **Listed lobbyists, from the registrations' LD-1/LD-2 filings** (`raw/lda/network_filings/`):
  - Moolenaar, Navigators $500: listed for ARI. Kept.
  - Mast, Kyle House $1,000: the lobbyist is named for Open Philanthropy Action Fund only on its 2023 Q1 filings, so he was not listed when he gave. **Corrected: Mast's listed part is $0** (the repo said $1,000).
- **Trade groups' member lists,** recounted from the copies saved Nov 14, 2026: SIA 108, ITI 81, TechNet 107 distinct names. All three list Nvidia; only TechNet lists Anthropic (read again Nov 30).
- **Per person across the three** (`rows/employee_people.tsv`, kind `employee_person_across`; ids only, names stay in raw/): 3 of the 11 gave to more than one chairman.
  - AP01 gave to all three ($21,000): one person, on the receiving committee's own aggregate, which ties the Berkeley and San Francisco addresses.
  - AP02 gave to all three ($49,000): one person, same name and ZIP 94010 on every line.
  - AP03 gave to Mast and Moolenaar ($14,000): one person, same name and ZIP 94103.
- **Names removed from rows:** donors' names and streets now appear only in raw/ (rows keep person ids, city and ZIP).
- **A doubt in the congress pack:** Rep. Lieu's $7,000 from "Lin, Tao" (Sep 24, 2025). His committee lists the donor at Worcester, MA, employer Concord USA. The ActBlue conduit line for the same gift names Anthropic as employer. A $7,000 refund to this donor follows on Feb 22, 2026, and I have not checked whether the ledger nets it. No rank changes either way.

## Added 2026-11-30 (cards round 3)
- **base_rates.tsv BAS005, the House split:** of the 433 serving House members, 150 received a gift from someone who gave Anthropic
  as employer and 283 received nothing (counted rule; campaign reports through 2026-10-14, joint fundraising committees included).
  Built from raw/fec/all_members/counted_lines.tsv and raw/congress/roster_serving.csv with the three chairmen's own totals, as the
  ranks are; added after BAS004 so no earlier row id moved. The post's lead card asserts its rank strip against this row.
