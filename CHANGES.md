# Changes and corrections

This file lists what changed between drafts and every error found on the way, with what was done about it.

## 2026-11-30: v4, re-excavated and reproducible

**What was done.** Every record behind the figure, the tables and the README was read again from its source on Nov 29 to
30, 2026, in four streams, each in its own folder under `data/`: money (`data/money/`), lobbying reports and bills
(`data/lobbying/`), the ads, the funders, the key and what is at stake (`data/ads_key/`), and the committees, the people,
the posts and the summons (`data/committees/`). Each folder holds the primary records whole (`raw/`, with
`MANIFEST.sha256`), the pages linked and quoted (`raw/links.tsv`), the builder that turns them into rows
(`build_<stream>.py`), the rows (`rows/`), a report (`REPORT.md`) and `RECONCILE.tsv`, which gives every statement the third
version made in the stream's scope one disposition: kept, corrected, added or dropped, with why and the record that shows
it. Every table in `research/` is now written from those rows by `scripts/derive_research.py`, the figure from the tables by
`scripts/build_nv13.py`, this repository's README from `docs/README.template.md` by `scripts/build_readme.py`, and
`scripts/verify_nv13.py` checks the figure against the tables and recounts the tables from the primary records a second
way. `python3 scripts/build_all.py --check` runs all of it. Where the rows and the third version differ, the rows win;
every such line is below, grouped by stream, with its cause. The fourth version has been checked by script only: no
independent reader has read its rows yet.

### Money (`data/money/RECONCILE.tsv`: 17 kept, 16 corrected, 1 added, 1 dropped)

Corrected:
- **Mast: employees' gifts $57,000 from 7 people, not $43,000 from 5.** Two gifts of $7,000 (Apr 29 and May 11, 2026) were
  filed with the employer and occupation fields swapped: the occupation field holds ANTHROPIC, the employer field the job
  (FEC file 2043226, lines 2119, 2120, 885, 886). The third version read the employer field only.
- **Moolenaar: $31,750 from 6 people, not $28,000 from 4.** Two gifts ($3,500 on Oct 6 and $250 on Oct 14, 2026) are on the
  committee's pre-general report, filed Oct 22, 2026 (file 2039153, lines 7 and 18); neither the FEC bulk file of Nov 13
  nor the API pull the third version used held them.
- **Crawford: $45,500 from 3 people, not $42,000 from 2.** A gift of $3,500 (Jul 22, 2026) was filed with the employer
  misspelt "ANTRHOPIC" (file 2025883, line 35); the third version required the employer to begin with ANTHROPIC.
- **The three together: $134,250 from 11 people, $76,000 of it dated Apr 29 to May 20, 2026**, not $113,000 and $62,000
  (the lines above). Three of the people gave to more than one chairman, two of them to all three.
- **Mast's detail row.** Dates now Oct 6, 2025 to May 11, 2026 (not May 4). Share: the $49,000 his campaign committee itself
  reported is 0.96% of its $5,097,731.89 receipts (Jan 1, 2025 to Oct 14, 2026), not 0.8%; the third version set gifts to
  the joint committee against the campaign's receipts. Rank: 10th of the 433 serving House members, those with nothing
  included, not 38th of the 154 members of both chambers who received such a gift (the owner's ruling on ranks).
- **Moolenaar's detail row.** Dates now Sep 29, 2025 to Oct 14, 2026; share 1.53% (not 1.4%); rank 51st of 433 (not joint
  69th of 154). The rank is settled: Rep. Katherine Clark's $12,000 line, which decides it, is on file (file 1993726, line
  18, less a $500 refund).
- **Crawford's detail row.** Share 0.92% ($10,500 in his campaign's own receipts), not 3.7%: the third version set the
  $35,000 given to the Crawford Victory Committee against the campaign's receipts; rank 23rd of 433 (not 39th of 154).
- **Mast Victory Committee.** The third version said the records do not show how much of the $17,000 reached the campaign.
  The participants' reports show it: $9,000 reached Mast for Congress and $5,000 his leadership PAC, Valor PAC; $3,000 is on
  neither (the joint committee paid the NRCC after the gift).
- **Crawford Victory Committee.** None of the $35,000 had moved by Oct 14, 2026: the committee reports no transfer out after
  the gift of Oct 5. Where it went shows in the post-general reports, public Dec 4, 2026.
- **Across Congress: 212 of the 533 serving members (2 seats vacant), $7,145,848 in 1,316 lines, 125 Democrats, 85
  Republicans, 2 independents**, not 154 of 535, $4.6 million in 788 gifts, 89/64/1. The counted rule (no date cutoff;
  misspellings and the occupation field counted; leadership PACs and joint-committee shares; 48-hour notices; refunds netted)
  applied to every serving member through a ledger of each line read again from its filing. The third version's rule on
  the same files gives 152 members and $4,587,749 (`research/employee_gift_rates.csv`, row `old_basis`).
- **AnthroPAC: 81 of the 533 serving members, $195,750**, not 78 of 535 and $190,250: the Senate campaign committees of
  Hern, Husted and Moody (Hern For Senate $1,000, Husted For Senate $2,500, Moody For Florida $2,000) were not linked to
  them.
- **Mast, lobbyists at firms of the groups in the key: $0 from a lobbyist listed for the client**, not $1,000. The Kyle
  House Group lobbyist who gave $1,000 on Sep 25, 2024 is named for Open Philanthropy Action Fund only on its filings for
  the first quarter of 2023, so was not listed when he gave (the firm's own LD-1/LD-2 filings). Moolenaar's $500 from a
  Navigators Global lobbyist listed for ARI is kept.
- **The PAC of the Semiconductor Industry Association gave to 13 candidates** (its own reports, Jan 2025 to Oct 14, 2026),
  not 11 (the FEC's bulk file lags).
- **The PAC of the Information Technology Industry Council gave to 38 candidates**, not 35 (the same cause).
- **How the employees' gifts were counted.** The rule of the third version (employer beginning with the company's name,
  Jan 1, 2025 cutoff, people by name) is replaced by the counted rule above; a person is one person across lines only on
  the same name and ZIP code, or where a committee's own aggregate ties two addresses.
- **Moolenaar's rank (an open point of the first round of re-reading)** is 51, settled as above.

Added: **the base rate on lines read on file only**: 212 members, $7,062,348; 19 ledger rows ($83,500) are in doubt or
not found (`data/money/rows/reread.tsv`). The ranks do not move: 10, 51, 23.

Dropped: **"Not searched: gifts on which the employer field does not begin with Anthropic, and committees not keyed to a
member."** They are now searched: misspellings, the occupation field, leadership PACs and the shared joint committees
(Hispanic Leadership Trust Partnership and FARM Trust: none).

### Lobbying reports and bills (`data/lobbying/RECONCILE.tsv`: 379 kept, 17 corrected, 32 added)

Corrected:
- **GAIN AI Act (Moolenaar's H.R. 5885): 4 reports filed for Anthropic, not 3.** The third version's panel and table counted
  1 by bill number and 2 without one, and left out Fierce Government Relations' report (2025 Q4) that names the Senate
  bill, S. 3150, which its own `lobbying_family_reports.csv` counted. Now: 1 by H.R. 5885, 1 by S. 3150 only, 1 as Senate
  amendment 3505 with the act's name, 1 by name only; for Nvidia 3 (1 by number, 2 as the amendment). The Center for AI
  Safety Action Fund's reports name it twice.
- **Moolenaar's at-a-glance line** now gives 12 reports filed for Anthropic naming a bill of his (4 his own bill), from the
  widened search below.
- **Crawford's at-a-glance line and panel ("cosponsors both"; "reports naming other bills of his were not counted").**
  Reports filed for Anthropic name four chip-export bills he cosponsors (H.R. 6875, H.R. 5885, H.R. 3447, H.R. 8170): 12
  reports name at least one of them (9 by a House number), and none names all four. Anthropic's own report for Apr to Jun
  2026 names S. 4615, the Senate's intelligence authorization bill for fiscal 2027, before his House bill of that title
  (H.R. 9624, Jul 9, 2026) was introduced.
- **"Not searched: bills other than the two chip bills."** Searched now: all 645 bill roles of the three in the 119th
  Congress (Mast 140, Moolenaar 371, Crawford 134) and the 118th-Congress House bills the 2024 reports name.
- **`research/chip_bills.csv`: the Senate bills' cosponsors changed after the third version read them**: S. 4456 has 12
  (was 10), S. 1705 22 (21), S. 3519 7 (6).
- **`research/lobbying_filings.csv`: the registrant of seven filings is now "AQUIA GROUP INC."** (was "AQUIA GROUP, LLC"):
  the lobbying-disclosure API now gives the firm's current name; the filings are the same (f2354091-a552-400f-a3e1-6da35cf3d3cb,
  d6f37c84-ef4f-4422-bb98-419abaf28588, b1589260-954e-4ec1-a2e2-a576d12b3d2c, 7d16065c-e4c6-465e-8b1b-1dc1e0bd3105,
  342832c2-08e4-49cf-99d3-8c0a79549a6c, eae91755-71b5-4876-89fa-b65a1e0fb75a, 7c921e66-2c9a-4838-afc6-82fc4633c673).
- **Two of Anthropic's own reports for 2025 Q2 name H.R. 1** (3021d048-40e2-4dd5-9ed9-1e44b7b1219b and
  df03939f-9d1d-4d6f-8798-54d9204993d7): the third version's builder read bill numbers of three to five digits only. H.R. 1
  is not a bill of the three.

Added:
- **22 filings of 2024** (the window now starts in 2024 Q1): Anthropic's own (6), Aquia Group's for Anthropic (4), Tower 19's
  for Aquia Group on behalf of Anthropic (4), The Nickles Group's for Nvidia (4) and Tiber Creek Group's for Nvidia (4).
- **`lobbying_bill_reports.csv`: anthropic, H.R. 1** (one report, its own, 2025 Q2), for the cause above.
- **Four cosponsors who joined the Senate bills after the third version read them**: Sen. Blunt Rochester (S. 1705, Nov 16,
  2026; S. 3519, Nov 18; S. 4456, Nov 19) and Sen. Curtis (S. 4456, Nov 19). (`research/chip_bill_backers.csv` is no longer
  kept: see the building changes below; the counts are in `chip_bills.csv`.)
- **Mast's State Department bill, H.R. 5300**, is named by the Center for AI Safety Action Fund (2025 Q3) and by Kyle House
  Group for Open Philanthropy Action Fund (2025 Q3, Q4); his committee ordered it reported 27–24 on Sep 18, 2025.
- **Nvidia's firm The Nickles Group named H.R. 8315 (118th Congress), the ENFORCE Act**, in its reports for 2024 Q2 and Q3;
  Moolenaar was an original cosponsor, Mast a cosponsor.
- **Anthropic's own report for Jul to Sep 2026 names H.R. 9340, the Ratepayer Protection Act**, which Moolenaar cosponsored on
  Sep 2, 2026; Nvidia's reports name H.R. 2683, the Remote Access Security Act (Moolenaar an original cosponsor), in 5 reports.
- **The Chip Security Act (H.R. 3447) and the MATCH Act (H.R. 8170)**, which Moolenaar and Crawford cosponsor, are named in 5
  reports filed for Anthropic each (the Chip Security Act in 2 of them by its Senate number S. 1705 only); the Center for AI
  Safety Action Fund names H.R. 3447 in 5 quarters.
- **"GUARD Act" in Anthropic's reports is S. 3062**, a chatbot age-verification bill, not Moolenaar's H.R. 9129 (robotics
  equipment): not counted.

The committee votes on H.R. 6875 (42–2, one abstaining), H.R. 3447 (42–0), H.R. 8170 (36–8), H.R. 2683 (51–0) and H.R. 5300
(27–24) were read from page images with no text layer and checked against the bill records; an independent reader has not
read them.

### Ads, funders, the key and what is at stake (`data/ads_key/RECONCILE.tsv`: 92 kept, 13 corrected, 6 added)

Corrected:
- **Who funds Public First Action (README bullet and key line CK09).** Anthropic is still the only donor named. The group
  said on Jun 30, 2026 it had raised more than $80 million; a spokesperson told Reuters on Aug 27 it had raised $100
  million, and told Mission Local on Oct 14 that Anthropic's $40 million is "half of its total fundraising". Its one FEC
  filing reports $0 in donations.
- **The ads as they ran, Mast and Moolenaar, and the figure's panels (CT06, CT27).** The voice-over, "not captured" in the
  third version, is now transcribed (two machine transcriptions of the saved videos agree but for single words).
- **"What the records do not show: the voice-over"** is no longer so.
- **"Not searched: ads outside Google's report."** Searched now: the political files of the 71 TV stations of the markets
  that reach the three districts, and the FEC's records of independent expenditures and electioneering communications.
  Public First Action bought TV time in Mast's market (5 West Palm Beach stations: 6 spots ordered for $7,325, 5 aired for
  $5,725, Aug 23 to 30, 2026) and in Moolenaar's (5 Grand Rapids-market stations: 5 spots for $8,410, 1 aired, Aug 16); none
  at the stations of Crawford's markets; its Arkansas TV buy names Sen. Cotton. Cable systems and radio were not searched.
- **Grant totals.** The third version said two totals followed the funder's index as read Nov 24 and the others older
  evidence sets. Every total of the key is now read from the index of Nov 30, 2026; all equal the published totals.
- **Open Philanthropy, "three records link the two" (CK10).** More records link them: Holden Karnofsky is still a director on
  its 2024 tax return, filed Nov 16, 2025, after he joined Anthropic, and Fortune describes him as the husband of
  Anthropic's president. The line now reads "These records link the two".
- **Luke Muehlhauser (CK12)**: "leads its grantmaking on 'AI governance and international policy'", in his page's words.
- **CNAS and the Long-Term Benefit Trust (CK18).** Anthropic's prospectus of Nov 19, 2026 says the trust "generally has the
  authority to elect and remove" directors "who together will constitute a majority" of the board (the third version: a
  power that will "phase in"), that one of its five seats is vacant, and that Richard Fontaine has been a trustee since
  April 2025 (announced in June).
- **Also partners (CS09): "Nvidia's own share is not given" is wrong.** The prospectus (offering price $83.00) says Nvidia
  will buy 120,481,927 Class N shares for about $10.0 billion of the $26.0 billion placement, as many as Google. On Nov 18,
  2025 Nvidia had committed to invest up to $10 billion in Anthropic, with "a deep technology partnership", which the third
  version left out. The prospectus also lists commitments of up to $120.5 billion, $44.6 billion and $41.3 billion for
  compute on Nvidia GPUs.
- **The Mast and Moolenaar ad rows (CT06, CT27)** gain the voice-over; the TV spots are new rows (CT63, CT64).

Added: Nvidia's quarterly report to Jul 26, 2026 does not name Anthropic (it names OpenAI; the next is not yet filed);
and five dated events on the timeline: Nov 18, 2025 (Nvidia commits up to $10 billion), the TV spots (Aug 2026), Nov 11,
2026 (Nvidia accepts Huang's resignation), Nov 19 (Anthropic prices its offering; Nvidia to buy about $10.0 billion) and
Nov 22 (Nvidia reinstates Huang).

### Committees, people, posts and the summons (`data/committees/RECONCILE.tsv`: 19 kept, 9 corrected, 3 added)

Corrected:
- **"Its co-founder testifying to his committee": Mast and Crawford were not "–".** On Mar 11, 2025 Mast hosted a closed
  full-committee roundtable with Anthropic's chief executive, Dario Amodei (the House Majority Leader's weekly recap);
  on Jul 21, 2026 Crawford's committee heard Ben Buchanan, whose written statement calls him "an outside advisor to AI and
  cybersecurity companies, such as Anthropic" (he is not listed with Anthropic). Moolenaar's Jun 25, 2025 hearing holds.
- **Witnesses (CT09).** The six witnesses from three groups in the key hold through Nov 2026 (94 Foreign Affairs events,
  205 listings in the House Committee Repository, and 4 participants the committee's own page lists for its closed
  roundtable of Feb 12, 2025, none from a group in the key). "Groups Open Philanthropy has funded" was wider than the key: 25 more listings are of people from other
  organisations the funder's index lists for at least one award, mostly on other subjects. The line now says "groups in
  the key" and gives the wider count as a ceiling.
- **The former Mast aide (CT10) is Julian Fleischman**, listed for Open Philanthropy Action Fund in all 8 of Kyle House
  Group's reports from 2025 Q1 to 2026 Q3, not one; his time in Mast's office is still undated.
- **David Sacks and the bill (CT13).** The post he endorsed, now saved, says the bill "is being orchestrated by a several
  notable Never Trumpers and Obama/Biden former staffers" and, separately, that Amodei gave money to Democrats and hired
  Biden staffers "to push this issue". It does not say Amodei paid for the bill: "with financial support from" is The
  Register's paraphrase. Sacks's "Correct" is dated Jan 16, 2026 (UTC), five days before the Register's report.
- **"Posts on X were searched only for Anthropic-side terms."** Nvidia's side is searched now: since Jan 2025 Mast's own
  accounts posted 14 times on Nvidia, Huang or chips (11 naming Nvidia or Huang) and reposted once (his committee's post);
  Moolenaar's posted 0 times and reposted 21 (19 of them his committee's posts); Crawford's posted 4 times (1 naming Nvidia)
  and reposted 4 (2 his committee's). The committees' accounts posted 56, 188 and 3 times. (The stream's first round gave
  Moolenaar "37 reposts", adding his committee account's own 16 reposts to his 21; its second round, of Nov 30, corrected it.)
  Among @ChinaSelect's reposts: on Oct 31, 2025, a post of Americans for Responsible Innovation urging passage of the GAIN AI
  Act, the day after the committee announced that Moolenaar "is introducing" it (new record CT80).
- **"The search responses themselves were not saved."** They are saved whole, through X's own API, in
  `data/committees/raw/xapi/`.
- **ARI on X, searched in every form.** The first search looked for Americans for Responsible Innovation by its full name and
  its president's name, Brad Carson, not by the short name ARI or its handle. A second search (Nov 30, 2026) of the chairmen's
  five accounts for ARI, @americans4ri or a repost of that account finds none since Jan 2025; run on the committees'
  accounts, the same words find exactly @ChinaSelect's repost of Oct 31, 2025, the control (rows `PO-*-ari-none`). The
  stream's reconciliation had said ARI was among the words of the first search, and "three accounts" for the five; both fixed.
- **"Crawford has the fewest records ... all of his are gifts of money ... no fellow, adviser or witness."** He still has the
  fewest, but not all are money: an outside adviser to Anthropic testified to his committee, and its open roundtable on AI
  data centres (Sep 15, 2026) had three CSIS briefers (CSIS is in the funder's index, not in the key).
- **What is at stake, "On export controls": "That is its general position, not a statement on either bill."** Anthropic has
  since spoken on Mast's bill: Axios (Sep 8, 2026), "Anthropic supports all three bills" (AI OVERWATCH, Chip Security,
  MATCH); its head of policy on X (Nov 22, 2026), "We've long championed the AI OVERWATCH Act".
- **"What the records do not show: any contact between the members themselves and Nvidia beyond the letters."** Outdated:
  Huang met Mast's committee in 2025 (Fortune, Reuters); Huang and Nvidia's general counsel agreed on Nov 17, 2026 to
  transcribed interviews on Dec 1 and Dec 2, and on Nov 23 the chairmen said both "confirmed they will appear"; Mast's posts
  of Jan 16 to 18, 2026 addressed Huang and @nvidia.

Added: the Horizon page's second fellow with Foreign Affairs (Zeena Nisar, 2023–24) is dated before Mast chaired it, so not
a tie of his; no Foreign Affairs witness was listed with Anthropic, but the Amodei roundtable (above) has no witness list;
Moolenaar named Anthropic in his hearing words (Apr 16 and Jun 25, 2026), the committees issued 79 releases on chips, AI or
Nvidia in 2025–26, and no floor passage of the three names Anthropic or Nvidia (132 Congressional Record sections). The
House's pay records now date the Select Committee's people: Saif M. Khan, Senior Advisor, May 20 to Aug 20, 2025; Aaron
Dorshow, Policy Assistant, Jun 3, 2024 to Aug 22, 2025; Isaac Harris, staff, Feb 14, 2025 to Mar 12, 2026. ARI's president
wrote to Mast and Moolenaar on Aug 7, 2025 urging hearings on whether Nvidia "took sufficient measures"; the Foreign Affairs
release of Dec 19, 2025 already listed ARI as a supporter of Mast's bill.

### Changes made in building v4 (not in the streams' reconciliations)

- **New:** `data/` (the four streams), `scripts/derive_research.py`, `scripts/build_all.py`, `scripts/build_readme.py`,
  `docs/README.template.md` (README.md is now written from it), `research/grants_paid.csv` (payments in tax returns).
- **Rewritten from the rows, same file names:** `nv13_ties.csv` (its `audit` column is replaced by `rows`, the data rows each
  record rests on; new records CT61 to CT80), `nv13_key.csv`, `nv13_stake.csv`, `nv13_events.csv`, `nv13_numbers.csv` (now
  with the data rows behind each number), `nv13_glance.csv`, `nv13_members.csv`, `evidence.tsv` (one line per data row a
  record rests on, with its copy in `data/` or its link), `employee_gifts.csv` (now the 22 counted lines to the three
  chairmen, with each line's filing and line number; the lines of every other member are in the ledger in
  `data/money/raw/fec/all_members/`), `employee_gift_rates.csv` (the counted rule and the old one), `lobbyist_gifts.csv`,
  `trade_pac_gifts.csv`, `pac_base_rates.csv` (AnthroPAC and Nvidia's PAC), `grants_cited.csv`, `lobbying_filings.csv`
  (every filing of Anthropic, Nvidia and the groups in the key, 2024 to 2026), `lobbying_bill_reports.csv`,
  `lobbying_family_reports.csv` (it now tells a Senate companion's number apart from the House bill's own),
  `chip_bills.csv`, `story_pages.tsv` (unchanged: the recount gives the same pages).
- **Removed:** `committee_keys.csv` (the third version's keying of committees to members; the counted rule replaces it, and
  a copy is kept at `data/money/raw/repo/committee_keys.csv`); `pacs_by_member.csv` and `pac_lines.csv` (the PACs of eight
  technology companies; only AnthroPAC's and Nvidia's were re-read, and they are in `pac_base_rates.csv`); with them the
  Nvidia-side record CT19 (AMD's, Google's and Microsoft's PACs' gifts to Mast), which was not re-read and is dropped;
  `chip_bill_backers.csv` (the cosponsor lists are in the bill-status records in `data/lobbying/raw/billstatus/`; the counts
  are in `chip_bills.csv`). The base rate of gifts from Nvidia employees across Congress (the fuller version's tile) was not
  recounted and is no longer given; for the three chairmen, Nvidia employees' gifts are $0, read in every report and
  notice of their committees.
- **What is at stake**, re-read: Nvidia's open models (CS02), its opposition to the GAIN AI Act (CS03) and the clash of May 1,
  2025 (CS07, CS08) are quoted as far as the stream re-read them (the third version's longer quotations, including Huang's
  of May 2, 2025 in Fortune, are not carried); Anthropic's use of others' chips is now quoted from its prospectus (CS04), and
  the prospectus's sentence on custom chips is added (CS05); a line on Nvidia's own filings (CS11) and one on the
  partnership of Nov 2025 (CS12) are new.
- **The key**: AnthroPAC's line no longer gives its registration date (not re-read); Public First Action's founders are both
  named (CK08); ARI's line adds Open Philanthropy Action Fund's payment of $2,948,728 in 2024 and the $3.0 million award to
  its sister group, the Center for Responsible Innovation (CK14); Horizon's adds that Good Ventures' next return shows no
  payment and that the Action Fund paid it $100,000 in 2022 (CK15); the Institute for Progress's and Carnegie's lines no
  longer tell the history of their corrections of Nov 24 (below), which this file keeps.
- **The figure**: the section "Said in public about his bill" is now "Said in public"; the timeline has more label rows and
  draws a TV order as a thin bar over the Google ad's; its notes give the counted rule, what is not yet public and the
  sources' dates; the status sentence is computed from the tables; the statement that Crawford's records are all gifts of
  money is gone; "any contact between the members themselves and Nvidia beyond the letters" is gone from "What the record
  does not show".
- **`scripts/`**: `fig_ties.py`, `fig_common.py`, `rows_chairmen.py`, `rows_ties.py`, `nv13_status.py`, `build_nv13.py` and
  `verify_nv13.py` are changed to read the new tables; `build_nv13.py --check` compares the page; `verify_nv13.py` now also
  recounts from the primary records. `scripts/as_built/` keeps the third version's builders as they were.

### The post of 20 cards (new in v4)

- **What.** [`cards/`](cards/) holds one post of 20 cards for social media, built by `cards/build_cards.py` from
  `data/*/rows/`; each card asserts the numbers it prints against the rows, and `--final --check` compares every card's page
  with `cards/html_sha256.tsv` and the post's order and headlines with `cards/story_post.tsv`. [`matrix/`](matrix/) is the
  completeness matrix the build refuses on: 366 rows, 122 kinds of check for each of the three chairmen, none open. Card 18
  sets Nvidia's side beside Anthropic's, counted the same way; the figure does not draw it (the README's "What the figure
  leaves out" gives the same result).
- **First readings** (a story reader and a number reader, on all 20 cards; each found both faults planted in its copy).
  Done: every chairman's section runs in the same order (the gifts in order, his bills and the lobbying, his committee);
  Crawford's two cards are one; the lead's headline states a finding; Megaspeed and Alice Huang are introduced from the
  Times report's own passages, and a card sentence of the third version, that Huang was "the target of a Chinese spy
  plot", is gone as a statement of the cards' own (no saved passage says it; the Times headline is still quoted as its
  headline); "the groups this post follows" is defined once, on card 4; the ads' voice-over is quoted with the sentence
  before "won't let that happen" (the ads stream's row of the voice-over was lengthened to carry it); card 6 says why the
  FEC shows $0 from Anthropic to Public First Action; card 3 says the prospectus does not say whether the $10 billion
  purchase is the commitment of Nov 2025. The number reader read all six Foreign Affairs vote tallies from page images of
  the committee's vote records: all six match.
- **Found while building.** The count of Crawford's committee's reposts took in his reposts of Mast's committee (4, not 2):
  each count now takes only the chairman's own committee's account.
- **Second readings** (a story reader on all 20 cards, a number reader on the 12 that changed; each found both faults
  planted in its copy), and the look at each card, worked in on Nov 30 (third round of the cards; 17 cards changed):
  - Card 2: the deck no longer says on its own account that Alice Huang was gathering information for China; it quotes
    the Times sentence whole: "U.S. officials did not believe the Nvidia executive knew that Ms. Huang was gathering
    information for the Chinese."
  - Cards 7, 10 and 14: the vote markers are labelled as Foreign Affairs votes (Mast's committee), in the legend and on
    the marker, and the build asserts that every vote drawn is a Foreign Affairs vote; bills are named before their
    numbers.
  - Card 8: one finding in the headline (Anthropic's lobbyists named the AI chip-export bill in 8 reports, Nvidia's in 6);
    the note no longer says the groups' three reports came "before the AI bill existed": they cover periods in 2025 and
    name only H.R. 5300 (two were filed in 2025; the third, for Oct to Dec 2025, on Jan 20, 2026, after the AI bill,
    H.R. 6875, was introduced on Dec 18, 2025).
  - Card 1: the House split, 150 members who received something and 283 who received nothing, now has its own row
    (`data/money/rows/base_rates.tsv`, BAS005), and the card asserts against it.
  - Card 15: "in 12 reports"; the one Anthropic report counted for H.R. 9624 named its Senate version (S. 4615), marked on
    the table; "intelligence authorization bill"; the note adds that lobbyists at Nvidia's firms gave Mast $13,625 and
    Moolenaar $2,875.
  - Wording and layout: card 4 draws the Long-Term Benefit Trust's tie to Anthropic as a dashed line, not a money arrow;
    card 9 keeps the closed roundtable apart from the hearing listings; card 17's headline holds one finding and the card
    gains a row on Nvidia's chief before each committee; cards 7, 10 and 14 point to card 19; the refrain on motive is on
    cards 1, 18 and 19 only; card 20 ends on a closing line; labels on the timelines sit on paper so the dashed lines do
    not cross them; card 19's labels stay inside its panel.
  - Kept: the counts of reports naming a bill take only reports that name it outright; a report that names it only as "a
    portion of" a larger bill is marked not decidable and left out (counted in, Moolenaar's would be 13 and 13, not 12 and
    12, and Crawford's 12 and 13). Card 5's frame of Mast's ad is cut at "Skip", as the saved frame is.
- **Third readings** (a story reader on all 20 cards, a number reader on the 17 that changed; each found both faults
  planted in its copy). The number reader found every number new in the third round right. The README said the
  chairmen wrote on Nov 5; the first letter is dated Nov 4 and was released on Nov 5 (the committees' release), and the
  README now says so. The story reader's findings went into the fourth round:
  - Who gave to more than one chairman is counted the same way on cards 7, 10 and 14, over all of each chairman's givers
    (card 10 had counted only those who gave in its window, and read against cards 7 and 19); card 1 adds that the
    gifts came from 11 different people, two of whom gave to all three.
  - Card 17's headline no longer reads against the lead: "Beyond the gifts and the lobbying, two more ties reach all
    three chairmen". ARI's PAC is introduced on card 4, and its gifts are drawn on the three gift timelines before card 17
    counts them.
  - Card 16 names the two 2026 hearings behind Moolenaar's remarks, so they are not taken for the June 25, 2025 hearing.
  - Card 2 names Jensen Huang where the two Huangs could be confused, quotes the first letter's own words on Alice
    Huang, and gives the first letter as dated Nov 4 and released Nov 5; card 15 dates the report that named S. 4615 by
    its period (April to June 2026) and the House bill by its introduction (July 9, 2026).
  - Card 17 gives no dates for people whose dates are not on record and counts every followed group's witness listings;
    card 15 gains a note on Crawford's committee (the testimony of an adviser to Anthropic, a briefing that names no
    company, no listing for Nvidia); the decks of cards 7, 9 and 14 are cut to one finding, with the detail in notes;
    card 4 defines "the groups this post follows" at body size and describes Public First Action; card 6 words the FEC
    report plainly and quotes the group's own description of its donors; each action fund's tie to Open Philanthropy is
    said where it first appears; card 18's reading key is out of its deck; ARI's letter of Aug 7, 2025 is told in full
    once (card 9).
- **Fourth readings** (a story reader on all 20 cards, a number reader on the 19 that changed; each found both faults
  planted in its copy). The number reader found every number new in the fourth round right; three labels still dated the
  first letter by its release, and one count of a lobbyist's reports counted an amended filing as a report of its own.
  The story reader found no major fault besides the planted ones. Its findings, and faults that three story readers in a
  row had found, went into a fifth round, which changed the post's order and structure:
  - The card on the people who gave to more than one chairman (two gave $70,000 of the $134,250) moves from 19th to 7th,
    before the chairmen's sections it explains; every reference to another card's number is now computed by the build.
  - On each chairman's timeline the row that carries the Foreign Affairs votes is named for what it holds, and its legend
    says the votes are Foreign Affairs votes, Mast's committee, where the chip bills sit.
  - The bill table's columns and groups are explained once, on Mast's bills card; the later cards point back to it.
    Crawford's card keeps to one subject (the lobbyists' gifts, with what lobbyists at Nvidia's firms gave the other
    two), with short notes on his bills and his committee.
  - The timing charts carry the line that a record shows a date, not a motive; the online ad and the TV spots are keyed
    apart; the first letter is dated Nov 4 on every card; a lobbyist's "8 reports" are 8 filings over 7 quarters, one an
    amendment; the card on who paid for the ads says Public First Action filed no FEC report on the ads naming Mast or
    Moolenaar.
- **Fifth readings** (a story reader on all 20 cards, a number reader on the 18 that changed; each found both faults
  planted in its copy). The number reader found every number new in the fifth round right and every reference to another
  card pointing at the right card. The story reader found no major fault besides the planted ones; most of its findings
  were a card stating a tie without the counterweight a later card holds. A sixth round worked them in:
  - Each deck carries its own counterweight: the lead says Anthropic's and Nvidia's lobbyists named bills each chairman
    backs; Crawford's gift card says the $35,000 went in two gifts to his joint fundraising committee, which still held it
    on Oct 14; his lobbying card says only the $3,500 came from a lobbyist on the firm's Anthropic filings and that a
    lobbyist at a firm Nvidia hired gave him $1,000; the card on what the chairmen said gives Moolenaar's two 2026 hearing
    remarks; the side-by-side card adds the lobbying reports for each side (8 and 6, 12 and 12, 12 and 12) and marks the
    adviser's tie as his own description; the closing card's "not shown" list adds Huang's closed meeting with Mast's
    committee and Crawford's industry briefing.
  - "The groups this post follows" is one set, defined on card 4 (with the two action funds; Public First Action is on
    Anthropic's side), and used by that label on every card; Crawford's card gains a bill table like the others'; the
    counting rule (every bill a chairman sponsors or cosponsors) is the same for all three and asserted.
  - Post dates are X's, in UTC, and the card says so; David Sacks's reply of Jan 16 (UTC) is given as 7:31 p.m. Eastern on
    Jan 15.
  - In the lobbying data (`data/lobbying/rows/reports.tsv`), the sentence of 21 reports said "names N bill number(s), of
    them the chairmen's ..." also of bills a report reached only by name, by a Senate number or as a portion of another
    bill (for example, a report naming only H.R. 8595 was said to name H.R. 22 and H.R. 7296, which reach it only as
    portions of H.R. 8595, not decidable). The sentence now lists under "of them" only the chairmen's bills among the numbers
    named, and words the rest by their route. No count changes, and no row id moved.
- **Sixth readings** (a story reader on all 20 cards, a number reader on the 19 that changed and on the corrected lobbying
  sentences; each found both faults planted in its copy). The number reader found every number new in the sixth round,
  and every corrected lobbying sentence, right. The story reader found one real error, in the version published on Nov 30
  at 06:15 UTC: card 19's headline said money tied to Anthropic "reached the three" at $143,750, and the lead's totals
  count gifts to the chairmen's joint fundraising committees in full, but $38,000 of it was not on the chairmen's own
  committees' reports by Oct 14 ($35,000 still held by Crawford's joint committee; $3,000 of the $17,000 given through
  Mast's). A seventh round corrected it and worked in the rest:
  - No card says the money "reached" the chairmen; totals that include joint-committee money say it went to the three or
    their joint fundraising committees, and the lead, the givers card and the money card give the $38,000 not passed on,
    computed from the rows.
  - The card on the people who gave to more than one chairman is now 4th, right after the two companies' rivalry; the
    groups are named by their funder ("the policy groups Open Philanthropy funds") on every card, and the two action
    funds by name where they are a table row; each mark means one thing across the post.
  - Card 3 says Nvidia was answering Anthropic's case about chip smuggling; Moolenaar's bill card says no record gives
    Anthropic's position on the GAIN AI Act; Mast's bill card says none of ARI's 35 current lobbying reports names a bill
    of the three; the money card says why Nvidia's employees are not counted across Congress (the House-wide ledger holds
    Anthropic's lines only).
- **Seventh readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). Real faults in the version of Nov 30, 06:52 UTC: card 19's deck said "$38,000 of that went to joint fundraising
  committees", where $52,000 went through them and $38,000 of it was not on the chairmen's own reports; card 17 dated a
  quotation of Mast's post of Jan 19 as Jan 16. An eighth round corrected both and changed the structure again:
  - Crawford's section has two cards like the others': his bills and the lobbying (with the report counts in the
    headline), and the lobbyists' gifts with his committee; the card on who paid for the ads is now a panel of the ads
    card, so the post stays at 20.
  - Crawford's committee card says the witness list gives Ben Buchanan under Johns Hopkins SAIS; the gift cards say what
    each window falls near only from the dated rows on their own timelines; the side-by-side card adds a row for anyone
    tied to Nvidia on each committee or staff (a new committees row, PP-nvidia-lobbyists); Mast's bill card says no record
    gives Nvidia's position on the AI OVERWATCH Act, attributes Anthropic's support to Axios, and says Mast's
    cosponsorship of the 2024 ENFORCE Act falls outside the window of 2025 to 2026.
- **Local paths.** The releases of Nov 30 carried the local folder of the congress pack on the machine that built them (a
  path on its data disk) in six files of `data/` (the money and ads streams' saved-copy notes, one row's source, a tool's
  constant). The release copy now writes that folder as `<congress-pack>`, as it writes the home folder as `~/`, and the
  push refuses any path on that disk.
- **Eighth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). Real faults in the version of Nov 30, 07:28 UTC, corrected in a ninth round: the lead said "both companies'
  lobbyists named the chairmen's own bills", which does not hold for Crawford (it now says bills each chairman backs);
  Crawford's committee card counted 3 witness listings from other organizations Open Philanthropy has given to, where the
  row gives 4 (Buchanan's own listing, under Johns Hopkins); the money card filed the employees' own gifts under "money
  tied to Anthropic" (it now names the parts); the gift cards said no event of the chairman's falls in the window, which
  holds only for the events their timelines draw (they now say so); the bills tables showed only Foreign Affairs votes,
  so Crawford's own bill showed none, though his committee passed it by voice vote on Jul 20, 2026 (each bill's own
  committee vote is now shown); the money card gives Nvidia's PAC's rows their own end date, Sep 30, 2026.
  - Also: Crawford's bills card shows only what differs from Moolenaar's (the same 12 and 12 reports, and the one report
    on his own bill); the resignation of Nov 11 is said to come without a reason in Nvidia's filing; the MATCH Act and Ben
    Buchanan are introduced where they first appear; the joint fundraising committee is defined once.
- **Ninth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). The number reader found every number right; the story reader found every teaser, card reference, total and day
  count consistent, and no structural fault. A tenth round worked in the wording it asked for:
  - The lead says the board reinstated Huang on Nov 22; headline totals that include money given through joint
    fundraising committees say so (the lead: to the three chairmen and their joint fundraising committees; Crawford's
    gift card: all $35,000 to his joint committee); the money card's headline keeps the employees' own $134,250 apart.
  - Each term (ARI, CRI, the action funds, why the chip bills' votes are in Foreign Affairs, the joint fundraising
    committee) is spelled out once, on the card where it first appears, and the build checks it; references to another
    card point at the card that prints what they cite.
  - The summons card says Nvidia's 8-K of Nov 12 gives no reason for the resignation of Nov 11 (a new row, AK-EV-2026-11-11-reason,
    in `data/ads_key/`) and that no record here says whether Alice and Jensen Huang are related; Moolenaar's people card
    names Good Ventures where a group was paid by it, not Open Philanthropy.
- **Tenth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). The number reader found every number right. An eleventh round worked in what the two asked for:
  - Crawford's gifts card names every gift that falls within three days of an event it draws: AnthroPAC's $1,000 on
    July 7, 2026, two days before he introduced the Intelligence Authorization Act (H.R. 9624), and an employee's $3,500
    on July 22, 2026, a day after Ben Buchanan testified at his committee and two days after the committee approved that
    bill by voice vote; that vote of July 20 is now drawn on his timeline. Mast's and Moolenaar's cards have no gift that
    close to an event they draw.
  - The meetings card marks Nvidia's chief before Moolenaar's and Crawford's committees "?", not "none found": a closed
    meeting would leave no witness listing, so the record cannot tell. A note says what each mark rests on.
  - The $52,000 given through joint fundraising committees is named by its parts (Mast's $17,000, Crawford's $35,000)
    where it is printed; the lead gives Nvidia's side by the same count ($22,000, card 19).
  - The number reader noted that "Nvidia's filing gives no reason" for the resignation of Nov 11 rested on the 8-K alone,
    while the 8-K attaches a press release (Exhibit 99.1, dated Nov 12). That release, and the one filed with the 8-K of
    Nov 23, are now saved in `data/ads_key/raw/sec/`. The Nov 12 release gives no reason either, and the row
    (AK-EV-2026-11-11-reason) now searches both files. The Nov 23 release gives the board's own grounds for reinstating
    Huang: it was "satisfied with respect to Mr. Huang’s candor", and input from senior U.S. officials left it confident
    that his reinstatement "poses no national security risk"; its committee's investigation goes on. The summons card now
    says so (new row AK-EV-2026-11-22-grounds); it no longer lists Mast's chip-license data of Nov 19.
  - Also: the rivals card says what Anthropic's blog post described, as NBC News reported it (new row AK-ST-CS07-BLOG);
    the card on what the three said gives the subjects of the China committee account's five posts naming Anthropic; Ben
    Buchanan is introduced once, on Crawford's gifts card.
- **Eleventh readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). A twelfth round worked in what the two asked for, and made three of the post's own rules into checks the build
  runs on every card, each tested on planted bad lines: Nvidia's side ($22,000) is never printed without Anthropic's side
  counted the same way ($143,750); no card says "Anthropic's side gave" for money that includes employees' own gifts; no
  lobbying card says a lobbyist pressed or pushed a position.
  - The lead had put "Nvidia's side, same count: $22,000" under the employees' $134,250, which is not the same count; it
    now gives $143,750 with AnthroPAC and lobbyists at Anthropic's firms against Nvidia's $22,000 (card 19).
  - Moolenaar and his committee's ranking member wrote to Huang on Apr 16, 2025 about Nvidia chips used by DeepSeek; that
    letter is now drawn on his timeline, and the chairmen's letter of Nov 4, 2026 is called their first joint letter.
  - Card 3 dated Anthropic's reply to Nvidia May 1, 2025, "the same day"; the saved Fortune page that carries it was
    published May 2, 2025 and does not say when the spokesperson spoke. The row (AK-ST-CS08) and the card now give the
    publication date.
  - The summons card's note on the reinstatement now attributes the words correctly: after input from senior U.S.
    officials, the board judged that Huang "poses no national security risk".
  - Crawford's bills card no longer reprints Moolenaar's table: one row for the four bills they share (the same 12 and 12
    reports), one for his own bill; its note says that the one Anthropic report naming his own bill (by its Senate number)
    also names shared bills.
  - The lobbying rows had called a quarter's second report "a later amendment"; both filings are typed as quarterly
    reports, so the rows (LB-RP137, LB-RP171, LB-RP222) and cards 8 and 9 now say "one quarter's report filed twice".
  - Also: gift-timeline decks keep the finding, with day counts in the note below; the joint fundraising committee is
    defined on the lead; one ad colour key on cards 6, 7 and 10; card 18's headline gives one finding; card 19's headline
    names the parts of each side's money.
- **The figure's letter dates.** Its subtitle said the chairmen "signed the letters of Nov 5 and Nov 12, 2026", and its
  timeline said on Nov 5 "The three ask Huang to brief them". The first letter is dated Nov 4 and was released Nov 5
  (rows SU-20261104-letter-pdf and SU-20261105-letter), as the cards and this README say: the subtitle now reads "the
  letters dated Nov 4 and Nov 12, 2026 (the first released Nov 5)", the timeline "Released: their letter of Nov 4 asking
  Huang to brief them", and `scripts/derive_research.py` asserts both dates from the rows.
- **Twelfth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). The story reader found no real major fault for the first time; a thirteenth round worked in the moderate points
  of both readers:
  - The lead says that every gift reported so far (FEC reports to Oct 14) came before the Times report of Oct 29 that the
    letters followed; the dates come from the rows. It names Anthropic's own PAC (AnthroPAC) where it first appears.
  - Mast's bills card had said he "cosponsors none of the bills counted for Moolenaar and Crawford", true to the letter
    but misleading: both of them cosponsor his AI OVERWATCH Act, so its reports count for them too; the card now says so.
  - Crawford's two cards follow the others: his bills and his committee on one card, the lobbyists' gifts on the next.
  - The givers who gave to more than one chairman are described once, on the givers card; each chairman's timeline
    points to it. Open Philanthropy is introduced as a grant-maker before the map of who is who.
  - The summons card's note now gives the board's words with their subject: it said it was confident his reinstatement
    "poses no national security risk". Crawford's card says the Anthropic report naming his own bill is one of the three
    Anthropic reports for April to June 2026 that name a bill of his (of 10 Anthropic filed that quarter).
  - Timeline markers stay on their dates, and each bill's marks are named in a key on Moolenaar's and Crawford's cards.
- **Thirteenth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). A fourteenth round worked in what the two asked for:
  - Moolenaar's committee card paraphrased Jack Clark as saying "the government should control powerful AI" by export
    controls. His written statement says "the U.S. government should control the proliferation of powerful AI systems by
    maintaining and strengthening export controls of advanced semiconductors to China". The card, the figure and the two
    rows that carried the shortening (TS-moolenaar-clark-hearing, AK-ST-CS06) now quote his whole clause.
  - A new build check: every span in quotation marks on any card must appear word for word in the rows, tested on a
    planted altered quote. It found one more: card 8 quoted "high-risk actors", where the bill's title reads "Covered
    High-Risk Actors"; the card now quotes the title.
  - The summons card quotes Nvidia's release whole: the board was "satisfied with respect to Mr. Huang's candor and
    ability to lead NVIDIA" and had "input from senior levels of the United States government".
  - Mast's bills card had said he "cosponsors none of their other bills"; he has a role on 31 other bills of theirs. It
    now says that none of their other bills that a report names is one he sponsors or cosponsors.
  - The lead scopes its negative ("no record here links them"), names Anthropic and Nvidia in the clash line, gives the
    ranks' period, and says "lobbyists at firms it hired" on both sides, as card 19 now does; card 19 adds that none of the
    three trade groups read lists Anthropic and not Nvidia. The posts card says the 4,279 posts searched include reposts.
- **Fourteenth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy; the story reader found no real major fault). A fifteenth round worked in what the two asked for:
  - The summons card quoted the Times as saying "U.S. officials did not believe the Nvidia executive knew" of the
    intelligence gathering, without the sentence's opening, "When Mr. Trump was initially briefed on the intelligence last
    year,", and without the next sentence: "It is unclear whether intelligence officials have since updated their
    assessment, but some senior officials inside the Trump administration doubt that Mr. Huang could have remained
    unaware". The card now quotes both whole, as this README and the figure already did; the committees row behind it
    (SU-nyt-knew, link LK-NYT-KNEW) carries the whole sentence.
  - A new build check refuses a headline that states two findings (a second clause after a semicolon, unless it is the
    other side of the same comparison) or repeats its card's pull quote; headlines are held to four lines. Moolenaar's
    committee card, the meetings card, Crawford's bills card and the posts card got one-finding headlines; the meetings
    card no longer sets a self-described adviser level with Anthropic's chief executive and co-founder.
  - The list of the policy groups Open Philanthropy funds, which decides several counts, is now on the who-is-who card
    where they first appear, with FAI and Horizon spelled out; Horizon's funder is named as Good Ventures, Open
    Philanthropy's related foundation.
  - Smaller wording from the rows: "employer or job" for the gift lines (the FEC lines give employer or occupation); Nvidia's
    spokesperson "as NBC News reported"; the seven buyers in Anthropic's private placement "are to buy"; Clark "then its
    head of policy".
- **Fifteenth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy; the story reader found no real major fault, the second in a row). A sixteenth round made one rule hold for every
  chairman:
  - Each chairman's gift card now ends with both sides for him, counted as card 19 counts them: Mast $59,500 from
    Anthropic's side against $18,125 from Nvidia's ($13,625 from lobbyists at firms Nvidia hired, $4,500 from two trade
    groups' PACs); Moolenaar $31,750 against $2,875; Crawford $52,500 against $1,000. The sums are checked against card 19's
    totals, and the build's like-for-like check now covers each chairman's figures too.
  - The check for gifts within three days of a drawn event is stated with its result on all three gift cards: none for
    Mast or Moolenaar, two for Crawford (named as before).
  - The summons card quotes the Times's second sentence to its end ("... of what they had concluded was her
    intelligence-gathering role for China"), so the officials' conclusion is attributed to them; the saved text had lost the
    hyphen the printed page breaks at a line end, and the row now keeps it.
  - The who-is-who card keeps the prospectus's "generally" (the trust generally can elect a majority of the board); the
    posts card scopes its ARI search to the chairmen's five accounts and points to the committee account's repost of ARI
    (card 11); Moolenaar's card dates the Ratepayer bill's committee vote (July 21, 2026) and his sign-on (Sept. 2, 2026).
- **Sixteenth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy; no real major from the story reader, the third in a row). A seventeenth round:
  - The posts card had said a search of the chairmen's accounts "finds none naming ARI"; that search looked for ARI's full
    name and its president's name only, not the short name or ARI's handle, the form of the one ARI repost by Moolenaar's
    committee account. The card now says what was searched and what was not, and names the five accounts.
  - The check for gifts within three days of a drawn event now runs over every mark a gift card draws, Anthropic's included:
    Crawford's July 22 gift is listed against the four events it falls near; Mast's and Moolenaar's cards still have none.
  - Each gift card's note is in two parts, timing and money, with both sides for the chairman in one sentence.
  - The ads card gives Reuters's indirect speech as Reuters's words, not as the spokesperson's; Crawford's bills card leads with
    what is new for him; the people card says the four "have held posts both at" the committee and the groups.
- **After the sixteenth readings, a gap filled:** the posts card now states the result of the second X search: none of the five
  accounts named ARI by full name, short name or handle, or its president; the same words find the one ARI repost by
  Moolenaar's committee account. The closing card's counts rise by the three new records (2,791; X's API 348).
- **Seventeenth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). The story reader found a real major, the first since the thirteenth readings. An eighteenth round:
  - Crawford's bills card had said "One Anthropic lobbying report named Crawford's own bill". That report (April to June 2026)
    named the Senate's intelligence authorization, S. 4615, before Crawford introduced the House bill, H.R. 9624, on July 9.
    The card now says so, and its headline is the one finding the record states most directly: none of the 82 witness listings
    at his committee came from Anthropic, Nvidia or a group Open Philanthropy funds. A new build check refuses "his own bill"
    for a report unless it named that bill by its own number in a quarter ending on or after its introduction.
  - The card had also said both companies' lobbyists "each named the four chip bills he cosponsors"; Nvidia's reports name
    three of them (never the MATCH Act). It now says "one or more of the four", and that Nvidia's never named the MATCH Act.
  - Crawford's gift card tied the first such lobbying report (July 19, naming the AI OVERWATCH Act) to his committee's approval
    of a different bill with "that bill". Each event now names its own bill and date; the builder refuses "that bill".
  - The Moolenaar bills card quotes ARI's reposted post in its own words (national security experts "are calling on Congress");
    the closing card counts the four records read from news relays as news reports (34); the who-is-who card prints "the nine
    policy groups" and names both circles instead of "both sides"; smaller fixes on ten other cards.
- **Eighteenth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). The number reader found no other fault; the story reader no other major. A nineteenth round:
  - Fairness: the lead card and the side-by-side money card now say how much of each side's money from lobbyists at hired firms
    came from lobbyists the firm named for that company: $3,500 of Anthropic's $6,000 and $4,125 of Nvidia's $17,500. A build
    check refuses one side's share printed without the other's.
  - Crawford's bills card now leads with what its table draws (12 reports each, the same 12 as for Moolenaar) and lists his own
    bill, H.R. 9624, which no report names by its own number; the Senate counterpart is explained once, in a footnote.
  - The side-by-side card names each tie at its own strength: Anthropic's chief executive met Mast's committee, a co-founder
    testified at Moolenaar's, and a self-described outside adviser testified at Crawford's (drawn in a lighter tint), and it says
    no witness listing at Crawford's committee came from Anthropic.
  - Smaller fixes on seven other cards (a person's later post no longer dated where the record gives no start; card references
    pointing where the subject is printed; the timelines' labels no longer crossed by event lines).
- **Nineteenth readings** (a story reader and a number reader, both on all 20 cards). The number reader found both faults
  planted in its copy and no other wrong number. The story reader found one of its two plants and missed the other (Nvidia's
  side left out of the lead card's comparison, a fault the build refuses in the published cards). A twentieth round:
  - Correction: the posts card, the figure and the README said Moolenaar named Anthropic at two 2026 hearings "on Chinese labs
    copying American AI models". The hearings were titled "China's Campaign to Steal America's AI Edge" (Apr 16, 2026) and
    "China's Economic Espionage and Subnational Influence in the United States" (Jun 25, 2026); he raised distillation attacks
    at both. The rows now carry each title, checked against the saved release and transcript. Found from the story reader's
    doubt about the dates, which hold.
  - The people card no longer places Dorshow's 2024 internship at "Moolenaar's committee": the Speaker named Moolenaar chairman
    on Mar 25, 2024 (release saved), after the internship began.
  - The lead card gives each side's total and then its parts in one form, so no part reads as a total; the named-lobbyist
    shares stay on the side-by-side money card.
  - The side-by-side card's people row names the kinds of post it counts, matching the committee cards; the Moolenaar gift card
    dates a gift drawn below the window; the Mast gift card calls the window's $52,000 by that name; smaller fixes on seven
    other cards.
- **Twentieth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its copy;
  the number reader read every committee vote tally from the vote pages again, all matching). A twenty-first round:
  - The ads card now comes before the who-is-who card, which opens by saying why Open Philanthropy belongs (the group behind the
    ads shares its president with ARI, a group Open Philanthropy funds); Crawford's lobbyists'-gifts card now follows his gift
    card. Card references and teasers are computed, so they follow the new order. Both changes were asked for by two readers in
    a row.
  - "Appearing before his committee" is kept for hearings: the cards name Mast's March 2025 meeting with Anthropic's chief
    executive as a closed roundtable, and Huang's as a closed meeting.
  - The gift cards name whose hired lobbyists gave $4,500 to Mast and $1,500 to Moolenaar (firms hired by the policy groups
    Open Philanthropy funds, on neither company's side); the lead card prints AnthroPAC's $3,500 so its parts add to $143,750.
  - The joint-committee money is given by its parts (Mast's $17,000, Crawford's $35,000), so "$52,000" means only Mast's window;
    a build check holds it.
  - The ads card keeps only the spokesperson's words inside quotation marks; the Crawford bills card says the report covers a
    quarter that ended before he introduced H.R. 9624 (it was posted July 20); one term for each thing across the cards.
- **Twenty-first readings** (a story reader and a number reader, both on all 20 cards). The number reader found both faults
  planted in its copy; the story reader found one and missed the other (the posts card's search period stretched to "never"). A
  twenty-second round, which also extended the design note:
  - Correction: the Mast gift card said his $4,500 from the groups' side came from lobbyists at firms hired by the policy groups;
    $1,000 of it came through a firm hired by Open Philanthropy Action Fund. The gift cards now name each hiring client with its
    amount, summed by the build.
  - "Lobbyists at firms it hired" included some gifts from those firms' own PACs: the cards now say "lobbyists and PACs of firms
    it hired" and give the PAC parts (Nvidia's side $3,500, the groups' $3,500, Anthropic's none).
  - The side-by-side money card draws each side's total on one scale above its table, and its label says the sides are counted
    alike for the three (Nvidia's employees were not counted across Congress, as its footnote says).
  - The lead card says the joint-committee money went to those committees and that $38,000 of it was not on the chairmen's own
    reports by Oct. 14.
  - New build checks, each with a planted control: one printed term per concept; no typed description of a hearing's subject;
    no typed card numbers; no reporter's clause inside a speaker's quotation marks.
- **Twenty-second readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). A twenty-third round:
  - Correction: two of Moolenaar's letters were summarised beyond their words. The letter of Apr 16, 2025 is about the potential
    use by DeepSeek of export-controlled chips, not "chips used by DeepSeek"; the letter of Jan 28, 2026 is about Nvidia's
    technical support to DeepSeek, which it says is now in the Chinese military's systems, not "products used by ... the Chinese
    military". The rows now take each letter's subject from its saved text.
  - Crawford's lobbyists'-gifts card credited $3,500 of a firm's PAC money to its lobbyists; it now says "lobbyists and PACs",
    and a build check refuses the old form.
  - Crawford's gift card now states in its deck, as Mast's and Moolenaar's do, that two smaller gifts fell within three days of
    events drawn on it; Mast's ads are dated Aug.-Sept. 2026 on the side-by-side card; the Mast bills chart says the action
    funds' three reports name H.R. 5300, not the chip bill.
  - The posts card's period ("since Jan. 2025") is built from the search's own start date.
  - Smaller fixes and shorter headlines on the lead, givers, bills and closing cards; Anthropic's statement on its first gift
    to Public First Action now sits on the ads card.
- **Twenty-third readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). A twenty-fourth round:
  - The lead card now defines a side once with all its parts: Nvidia's $22,000 includes $4,500 from two trade groups' PACs,
    which the card had left out of its list while saying both sides were counted the same way. It also says that no record
    shows either company directing a gift.
  - Moolenaar's sentence of Apr 16, 2026 on the posts card is now cited to the hearing transcript, where he says it in his own
    opening turn, and no longer only to his statement as prepared for delivery.
  - The ads card's "Reuters wrote" now rests on a saved copy that carries Reuters' dateline (SRN News); the copy saved before
    named Reuters only in an image address.
  - The three gift cards say "no other event" falls within three days of a gift, name the three-day test, and date the
    nearest pair beyond it; narrow window bands are drawn wide enough to see; AnthroPAC is drawn in Anthropic's colour; the
    New York Times has its own mark on the summons card; the closing card asks whose money paid for the ads; plainer wording on
    the Crawford bills card and the side-by-side card.
  - The README now opens with the 20 cards, in order, instead of the wide figure, which it links.
- **Twenty-fourth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). A twenty-fifth round:
  - Correction: the Crawford bills card's headline of the version before said no lobbying report named his own bill, and its
    table printed none, while the rows count one: an Anthropic report for April to June 2026 named the Senate's bill of the
    same title, S. 4615, before he introduced his House bill on July 9, 2026, and the cards count a same-title Senate bill for
    every other bill. The headline now says no report for Anthropic or Nvidia named his bill by its number and one Anthropic
    report named its Senate counterpart; the table prints the row's count; a build check refuses the old forms.
  - The Mast committee card dates its count of his former aide's filings (all 8 from the first quarter of 2025 to the third
    of 2026); his firm filed more for the action fund over 2024 to 2026.
  - The lead card says why Anthropic is the subject: now Nvidia's partner, it clashed with Nvidia over chip exports. Shorter
    captions on the card of people tied to more than one group.
- **Internet Archive captures of the linked pages.** News reports and organisations' pages are linked, not copied; for each
  linked web address, `data/links_archive/links_archive.tsv` now gives the Archive's capture closest to the time the page was
  read, from its capture index, with the answers saved whole and the table rebuilt and checked by `scripts/links_archive.py`
  (a tenth step of `build_all.py`). A "none" is written only when a control page known to be captured came back with a
  capture. The captures were not compared with the copies read for these records.
- **Twenty-fifth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy). A twenty-sixth round:
  - Correction (one rule for all three): Mast's gift timeline drew only his AI OVERWATCH Act, while Moolenaar's and Crawford's
    drew every bill of theirs a lobbying report names. Mast's State Department bill, H.R. 5300 (introduced Sept. 11, 2025;
    Foreign Affairs 27-24 on Sept. 17), is now drawn, and the rule is stated in the same words on all three cards and computed
    by one function; the three-day test, run again, still finds no gift within three days of an event drawn on his card.
  - The side-by-side card notes that one of Moolenaar's two former staff tied to the groups began as a minority-staff intern
    (card 13), and its headline says what its table shows.
  - Crawford's bills card leads with the 12 reports each from Anthropic and Nvidia and gives the own-bill fact in its deck;
    the groups' side is defined where it is first used; a shorter timing paragraph on Crawford's gift card; Mast's post is
    quoted to the end of its sentence; Moolenaar's hearing of June 25, 2026 is marked a year to the day after Jack Clark's
    testimony; plainer wording on the ads card's "$0".
- **Twenty-sixth readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy; the story reader found no other fault of fact, fairness or quotation). A twenty-seventh round:
  - Correction (scope): the gift timelines' note said they draw every bill of the chairman's that a lobbying report names;
    that holds for the reports of 2025-26 only, the period the bills cards count. Mast and Moolenaar both cosponsored the
    ENFORCE Act (H.R. 8315) in 2024, which two Nvidia reports of 2024 name; the Mast bills card said so and the Moolenaar bills
    card did not. Both now say it, by one rule (Crawford did not cosponsor it), and the notes give the period.
  - The lead card says Nvidia is to invest in Anthropic (its commitment of Nov. 18, 2025) where it said "partner"; the
    side-by-side card's headline says in words what its table shows; Crawford's bills-and-committee card leads with its
    committee finding and points to card 11 for the 12 reports; glosses for DeepSeek and the H20; the summons card names the
    three committees plainly; the nine policy groups in body type; lighter money paragraphs on the three gift cards.
- **Twenty-seventh readings** (a story reader and a number reader, both on all 20 cards; each found both faults planted in its
  copy; the story reader found no other fault of fact, fairness or quotation, and the number reader no other wrong number).
  With the twenty-sixth, that is two story readers in a row without such a fault, so the readings stop under the rule set
  before them.
- **After the last reading:** the cards said the policy groups were ones Open Philanthropy "funds"; some of its awards to them
  ended years ago (the Future of Life Institute's last in 2020; the Center for AI Safety's an exit grant in 2023), so the cards
  now say "has funded", on 14 cards, and the build refuses the present tense. No number, row or other word changed.
- **Left as they are:** points of clarity the twenty-sixth and twenty-seventh story readers both raised, because a change made
  after the readings would not be read: Crawford's bills-and-committee card leads with its committee finding while its first
  figure is the lobbying table; the side-by-side card's headline and deck are long; the lead card's small print is dense; the
  headline of the card on Moolenaar's committee's people runs to four lines; Crawford's lobbyists' card repeats figures given on
  his gift card and the side-by-side count.

## Second correction of Nov 24, 2026: the Carnegie Endowment's awards, read again from the funder's grants index

- **What was wrong.** The key said of the Carnegie Endowment for International Peace: "$2.4M in awards, 2015–26, for
  several subjects: three of the seven are for research on AI (2022 and 2025)." That was the sum of seven awards
  ($2,391,504) in the funder's grant records as the builder's evidence set read them on Sep 16, 2026. The funder's
  grants index as read on Nov 24, 2026 lists the same seven, unchanged, and an eighth: $5,975,000, titled "Research and
  Programming Support", dated Jan 14, 2026, which the index shows as published on Sep 17, 2026, the day after those
  records were read. The index files it under its focus area "Navigating Transformative AI"; its title names no
  subject. The eight come to $8,366,504, and the index lists no other award to the Endowment.
- **What was done.** The line now reads: "$8.4M in awards, 2015–26, by the funder's grants index as read Nov 24, 2026,
  for several subjects: the index files four of the eight under its focus area "Navigating Transformative AI" (2022,
  2025, 2025 and 2026). The largest, $5,975,000 in 2026, filed there, is titled "Research and Programming Support", a
  title that names no subject. The index dates it Jan 14, 2026 and shows it published on Sep 17, 2026, after the
  records this line had cited were checked on Sep 16, 2026; this line read $2.4M, from the other seven, until Nov 24."
  It cites each award's record in the replies that the search service of the funder's grants page gave on Nov 24,
  2026 (`research/evidence.tsv` links the index and gives the sha256 of each saved reply; where a record's highlight
  block lies between its fields, the passage runs through it) and, for what it read before, the evidence set's seven
  rows with the time each was checked. `research/grants_cited.csv` lists the eight awards as the index gives them, and
  a new column, `focus_area`, gives an award's focus areas wherever its cited passage gives them. `scripts/verify_nv13.py`
  checks each award against its cited record, and the count, years, title and dates the line gives; the status
  sentence and the figure's source note now name both lines that follow the index of Nov 24. The line's `audit` cell
  still reads "report part E": part E of the second audit's report noted that Carnegie's awards span subjects beyond
  AI, and the line still says so.
- **What the line no longer says.** "Three of the seven are for research on AI" counted the awards' titles. The line
  now gives what the index files under its AI focus area: four of the eight, the three of 2022 and 2025 and the eighth.
- **The archive file.** The funder's downloadable grants archive (saved Nov 24, 2026; see the entry below) lists five of
  the eight: not the award of Jul 2025 ("Frontier AI and Geopolitics Research"), the award of Mar 2026 ("Mirror Biology
  Policy Working Group") or the eighth. The line follows the index.
- **How it was found.** By the builder, on Nov 24, 2026, while making the correction below: it compared every total the
  key draws from the funder's index with the index as read that day. The others are unchanged: Americans for
  Responsible Innovation, the Center for AI Safety, CNAS, the Foundation for American Innovation and the Future of Life
  Institute. Horizon's line rests on a foundation's tax filing, not on the index.
- **Not read independently.** The builder of this figure is a model made by Anthropic. No independent reader has read
  the correction; it was checked by script only. This correction changed no other line of the key or the panels, no
  count and no tie; in the figure, only this line, the source note and the status sentence.

## Correction of Nov 24, 2026: the Institute for Progress's awards, read again from the funder's grants index

- **What was wrong.** The key said of the Institute for Progress: "$12.0M in awards, 2021–26." That was the sum of the
  three awards to it in a copy of Open Philanthropy's public grants index (the funder is now called Coefficient Giving)
  saved on Sep 11, 2026, as the builder's evidence set records them: $1,615,000 in 2021, $9,341,660 in 2023 and
  $1,000,000 in 2026. The index as read on Nov 24, 2026 gives the award of 2026, the same record ("General Support",
  published in the index on Jul 31, 2026), as $10,500,000, awarded on Jul 13, 2026; the earlier copy dated it Jun 9,
  2026. The other two awards are the same in both copies, and the index of Nov 24 lists no other award to the
  Institute. The index changed that award between the two readings; it does not say why.
- **What was done.** The line now reads: "$21.5M in awards, 2021–26, by the funder's grants index as read Nov 24, 2026:
  $1,615,000 in 2021, $9,341,660 in 2023 and $10,500,000 in 2026. A copy of the index saved Sep 11, 2026 gave the award
  of 2026, the same record, as $1,000,000, and this line read $12.0M until Nov 24: the index changed that award between
  the two readings." It cites each award's record in the replies that the search service of the funder's grants page
  gave on Nov 24, 2026 (`research/evidence.tsv` links the index, https://coefficientgiving.org/grants/, and gives the
  sha256 of each saved reply) and, for what it read before, the evidence set's row of Sep 11.
  `research/grants_cited.csv` now lists the three awards as the index gives them on Nov 24, with the address the index
  gives for each award. The figure's source note says that this total follows the copy of Nov 24 (with Carnegie's,
  since the second correction of that day, above); the other grant totals in the key are as the evidence sets recorded
  them. `scripts/verify_nv13.py` checks each of the three awards
  against its cited record, and the status sentence against the line.
- **A second record that differs.** The funder's downloadable grants archive
  (https://coefficientgiving.org/wp-content/uploads/Coefficient-Giving-Grants-Archive.csv, saved Nov 24, 2026, sha256
  `915b7988a89dc47d85fc5d66a336c479351eef9b465357466940004538d36cf2`) gives the award of 2021 as $2,215,000, with the
  note "The grant amount was updated on September 19, 2022", where the index gives $1,615,000; and it lists no award of
  2026 to the Institute. The line follows the index, as before.
- **How it was found.** The companion map figure ("Fifteen days, mapped") drew the same total. It was found out of date
  there and corrected on Nov 24, 2026 from the same saved replies, and this line was corrected from them the same day.
- **The status sentence** now also says that a reading of the companion map figure read the counts of the correction of
  Nov 17 (below), as that entry said it would once the figure next changed.
- **Not read independently.** The builder of this figure, which made this correction, is a model made by Anthropic. No
  independent reader has read the correction; it was checked by script only. This correction changed no other line of
  the key or the panels, no count and no tie; in the figure, only this line, the source note and the status sentence.

## Correction of Nov 17, 2026: lobbying reports that name the GAIN AI Act without a bill number

- **What was wrong.** The count of lobbying reports that name a chairman's chip bill read bill numbers only. A report
  that named a measure as an amendment to another bill, or by its name alone, was in no count, for either company. Four
  reports name the GAIN AI Act that way, two filed for each company. Anthropic's own report for the third quarter of
  2025 names Senate amendment 3505 to the defense authorization bill for fiscal 2026, with the act's name; a firm's
  report for Anthropic for the fourth quarter of 2025 gives the act's name alone. Nvidia's own reports for the third and
  fourth quarters of 2025 name "S.A. 3505", without the act's name. The amendment's text, as Congress.gov prints it,
  carries "GAIN AI Act of 2025" as its short title; Sen. Banks submitted it on Aug 1, 2025, and Moolenaar introduced
  H.R. 5885 on Oct 31, 2025.
- **How it was found.** By the builder, on Nov 17, 2026, reading pages that another working session of this project had
  saved from the Senate's lobbying records. Its first check searched the two companies' reports for the act's name and
  found only Anthropic's two; it recorded that Nvidia had none. A second search, for amendment numbers, found Nvidia's
  two before anything was published. The audits had been given the count by bill number.
- **What was done.** One rule for both companies: a report counts for a measure when its text gives a bill number of the
  measure, or the number of a Senate amendment whose official text carries the measure, or the measure's name. The
  three bases are counted apart in a new table, `research/lobbying_family_reports.csv`, and
  `research/lobbying_filings.csv` says for each report which measures it names and how (column `chip_measures`). The
  count by bill number does not change: `research/lobbying_bill_reports.csv` is the same file, byte for byte.
  Moolenaar's panel still says that H.R. 5885 is named in 1 report filed for Anthropic and 1 filed for Nvidia, and now
  adds that 2 more filed for each company name the act without a bill number, and how each does. The at-a-glance table
  says the same. For the other four measures no report of either company falls outside the count by bill number, so
  Mast's line on H.R. 6875 does not change. The script's window (reports of 2025 and 2026) is now written in its code.
- **A second amendment, looked up afterwards.** One Anthropic report, for the third quarter of 2026, names Senate
  amendment 6561 to the defense authorization bill for fiscal 2027. When this correction was first published its text
  had not been found, and this file said so. It is in the Congressional Record of July 13, 2026 (pages S3749 and
  S3750): an amendment by Sen. Schiff, for himself and Sen. Banks, headed "Collaboration on adversarial threats and AI
  security risks". It would make it no violation of the antitrust laws for companies, for the exclusive purpose of
  addressing security risks of artificial intelligence that it defines, to share information about those risks, or,
  with prior written notice to the Attorney General that details the risk and the restriction, to coordinate
  "delaying or otherwise limiting the release, deployment, use, development, training, testing, or evaluation of
  artificial intelligence". A company that receives information must use it for that purpose and keep internal
  controls; the clause on sharing excludes price-fixing and the sharing of markets; the exemption is a defence the
  company must prove, and the Attorney General may seek an injunction. (As first corrected, this entry left those
  conditions out and so told the exemption too broadly: a further reading of the map figure found that on Nov 17.)
  The same report names a bill of the same title by the same two senators (S. 5105). A lobbying report
  names measures and no position: whether Anthropic supported, opposed or sought changes to either cannot be read
  from it. Neither carries any of the five chip-export measures, and neither is counted for one. (Until Nov 17 this
  entry described the amendment only as being "on sharing information about security risks": the builder of this
  figure is a model made by Anthropic, a reading of the companion map figure found that its lines softened Anthropic,
  and on rereading the builder found this description too mild. The map figure now gives the amendment's text on a
  line between Anthropic and Sen. Banks.)
- **What is not counted.** An amendment is recognised only when a report gives its number: a report that describes a
  provision in its own words, without the act's name, a bill number or an amendment number, is not counted for any
  measure.
- **Read independently, in part.** The thirtieth reading of the companion map figure (another company's model,
  Nov 17) read this correction's counts and found its seven checks of this figure ok. It read them before the second
  amendment's text was found; the thirty-first reading read that text for the map figure. The status sentence on the
  figure itself said, until Nov 24, that no independent reader had read the correction: it was older than those
  readings, and it was updated when the figure next changed (Nov 24, 2026).

## Third correction of Nov 16, 2026: the counts of saved pages naming each chairman, again

- **What was wrong.** This figure counted each saved page from the text first taken from it, even where the companion
  figure had since taken the article's text again from the saved HTML because the first extraction had missed it. The
  companion figure's thirteenth reading (its repository, `audit2/`, files `n-...`, `n-findings13.csv`) found that two
  posts of one site name all three chairmen in the post's own summary and were not counted here. Separately, that
  reading found live pages whose saved HTML holds entries the text lacked; one such entry, on one page, names Mast.
- **What was done.** This figure now reads the same text as the companion figure for every page, and the live entry is
  added to the text read (a new file beside the saved page; nothing was replaced). The panels now say: Mast named on 93
  of the 1,086 saved pages (was 90), Moolenaar 81 (79), Crawford 74 (72). `research/story_pages.tsv` marks the three
  pages. No other number and no tie in this figure changes.
- **The second correction, read.** The companion figure's twelfth reading (`audit2/`, files `m-...`, `m-findings13.csv`)
  read the table, the caption and the counts as they then stood (90, 79, 72) and found them right for the text this
  figure then read.
- **Not yet read independently.** The three counts as they now stand.
- **A limit.** A page is counted when its text names the chairman anywhere; on a live page or a round-up that can be in
  an entry about something else. A passage the extraction lost is found only by the searches described here and below.

## Second correction of Nov 16, 2026: the counts of saved pages naming each chairman

- **What was wrong.** While answering the next reading of the companion figure, every saved page's HTML was searched for a
  member's name that the text taken from it lacks. Two pages name the chairmen only in a part of the piece that the
  extraction had left out: a timeline table that lists the three chairmen's letter, and a photo caption that names Mast.
- **What was done.** The table and the caption were added to the text read for those two pages (new files beside the saved
  pages; nothing was replaced). The panels now say: Mast named on 90 of the 1,086 saved pages (was 88), Moolenaar 79 (78),
  Crawford 72 (71). `research/story_pages.tsv` marks the two pages.
- **The first correction, read.** The companion figure's eleventh reading (its repository, `audit2/`, files `l-...`,
  `l-findings13.csv`) read the correction below: all 31 lines of `research/lobbyist_gifts.csv`, the reworded line, the
  labels and the three counts of pages as they then stood (88, 78, 71). It found nothing to change, and judged the $4,500
  fair under this figure's rule and the window of Jan 2024 to Jun 2026 plainly stated.
- **Read since.** The companion figure's twelfth reading read the table, the caption and these counts and found them right
  for the text then read; see the third correction above for what the reading after it found.
- **A limit.** The search finds a lost passage only when it names a member whose name is searched. Other tables and
  captions can still be missing from a page's text.

## Correction of Nov 16, 2026: one line of committee money worded as a lobbyist's gift; one count of pages

- **What was wrong.** Two things, both found by an independent reading of the companion figure "Fifteen days, mapped",
  which is built from the same tables (its tenth reading, in that figure's repository under `audit2/`, files `k-...`).
  First, Mast's panel said "$1,000 from a lobbyist there" for a contribution of Feb 16, 2024 at a firm registered for
  the Future of Life Institute. The lobbyist's contribution report lists that $1,000 under a campaign committee that
  carries the lobbyist's own name: it is the committee's money, not the lobbyist's own. The builder had never read who
  made each contribution in a lobbyist's report. Second, the count of saved news pages naming Crawford searched for
  "Rick Crawford" and a title before the surname; two pages give his legal given name, Eric, and were missed.
- **What was done.** Every line of `research/lobbyist_gifts.csv` now says whose money it is (`own_money`, and
  `contributor` where it is not the lobbyist's own), by one rule for all three sides: a line is a lobbyist's own money
  only when the report says SELF or gives the filer's own name and nothing else. Of the 31 lines, 23 are a lobbyist's
  own, 7 are a firm's or a group's PAC, as they were already labelled, and this one is a campaign committee's. Its name
  is not printed, because it would name the lobbyist. The table keeps its window, gifts dated Jan 2024 to Jun 2026; the
  companion figure's table reads the same reports back to 2020. Mast's panel now says what the line is; the at-a-glance row is
  headed "Gifts reported by lobbyists and PACs of their firms"; the notes say that one line is a campaign committee's
  contribution. Crawford's panel says 71 of the 1,086 saved pages (was 69); the other two chairmen's counts were
  checked against a wider search of every name form and did not change.
- **What moved.** No sum: the $4,500 on that row for Mast counted the line before and counts it now, under the rule the
  notes give (a gift counts if a lobbyist's or a firm's report names the chairman and the firm was registered for the
  client that day). What changed is what the line is said to be. No line on Anthropic's own side changed.
- **Not yet read independently.** These two corrections were checked by script only.

## Correction of Nov 15, 2026: the count across all 535 members, after every joint committee's statement was read

- **What was wrong.** On Nov 14 the rule for joint fundraising committees (a committee is tied to a member only when that
  member is the one sitting member among the participants its statement of organisation lists) was applied to the joint
  committees that had no tie before. An independent audit of a companion figure found that 44 joint committees tied
  earlier, by the FEC's own link or by an earlier review, had never been read against their statements, and that 13 more
  committees held gifts only in the FEC's API pages and were in no table.
- **What was done.** The statements of all 57 were pulled from the FEC, with the sponsors of 88 leadership PACs, and every
  such committee is now judged from its own statement. Mast Victory Committee was one of the 44: its statement lists
  three participants and one sitting member, so the $17,000 counted for Mast stands. Four committees no longer count for
  any member (one is shared by at least 15 sitting members; two list a participant that is not in the FEC's committee
  list; one filed its statement on paper, which could not be read) and nine enter the count.
- **What moved in this figure.** No chairman's line and not the title's sum ($113,000). The comparison across all 535
  sitting members did: gifts from people who gave Anthropic as employer now reach 154 members and $4,623,749 (was 151
  and $4,529,249), 89 Democrats, 64 Republicans and 1 independent (was 87, 63 and 1). By dollars Mast is 38th of the 154
  (was 36th of 151), Crawford 39th (was 37th) and Moolenaar joint 69th (was joint 66th). Nvidia's figures did not change.
- The note on where the gift lines come from now says 80 lines are taken from the FEC's API because its bulk file does
  not hold them yet (it said 51): the gifts to the 13 committees found only in the API pages are among them.
- `research/employee_gift_rates.csv` now gives, for each company, the number and the sum of negative receipt lines
  (refunds and chargebacks) on the same committees. They are not taken off the sums. The line-by-line list and the table
  of joint committees are published with the companion figure, not here.

## Correction of Nov 14, 2026: gifts to a joint fundraising committee had been missed

- **Crawford's line and the title's sum were too low.** The table that ties committees to members had been built from the
  FEC's committee-to-candidate links, and most joint fundraising committees have none. Crawford Victory Committee, a joint
  committee whose statement of organisation lists Crawford for Congress, his leadership PAC and the NRCC, received $35,000
  on Oct 5, 2026 from one person who gave Anthropic as employer (two lines, $20,000 and $15,000). It is now counted:
  Crawford's line rose from $7,000 from one person to $42,000 from two people, and the sum for the three chairmen from
  $78,000 to $113,000. The line says that a joint committee's money is shared with its other participants and that the
  records do not show how much of it reached the campaign. Mast's and Moolenaar's lines did not change.
- **The counts across Congress changed with it.** The statement of organisation of each of 58 joint committees and the FEC
  record of each of 49 leadership PACs was read. A joint committee is tied to a member only when that member is the one
  sitting member among its participants; nine are attributed to no one. Members with a gift from someone who gave
  Anthropic as employer rose from 134 to 151 of 535 ($3,481,696 to $4,529,249), and the three chairmen's ranks among them
  were recomputed. The same rule applied to Nvidia's employees moved its count from 63 to 65 members.
- The builder found this itself while pulling October's lines for another figure. The corrected version was checked by
  script only; no auditor has read it.

## The published figure (Nov 14, 2026): the ties to Anthropic

- **Nvidia's side is no longer drawn.** The version the audits read set the same records for Nvidia beside Anthropic's
  in every panel, on the timeline and in the title. The published figure is about the ties to Anthropic, so those parts
  were taken out of the drawing: the title names no sum for Nvidia, neither the $0 from its employees nor the $17,500 from
  lobbyists and PACs at its firms. One sentence in the notes says what was left out and gives the three results, and the
  rows stay in the tables. This version was checked by script only.

## Version 3, corrected after the second and third audits (Nov 14, 2026)

- **A gift on Nvidia's side had been missed, and is now counted.** The second audit recounted every lobbyist's gift from
  the Senate's files and found one the builder's rule had dropped: $500 to Mast on Nov 19, 2025 from a lobbyist at a firm
  registered for Nvidia, with the honoree written "MastForCongress". The rule looked for the surname as a separate word.
  It now also accepts a surname that runs straight into "for Congress" (and still refuses Masto and Masters). The sum for
  Nvidia's firms rose from $17,000 to $17,500, Mast's from $13,125 to $13,625, and the title, table, timeline and panel
  were corrected. The title now says "lobbyists and PACs", since the sum includes a firm's own PAC.
- **Each company's own account was added where the other's had been given.** Nvidia's stated reason for opposing the
  Senate's bill, the whole of its "tall tales" remark, its reply to the Times and the report's statement that officials at
  first "did not believe the Nvidia executive knew"; Anthropic's statement that the policies it backs are not for its own
  benefit, and that its chip work is a design team inside a "diversified hardware stack". Quotations the auditor found cut
  short were restored.
- **Three records the auditor found in sources already cited were added:** Mast's committee naming ARI among his bill's
  backers; ARI calling the Senate's version of Moolenaar's bill a "major win"; and Fortune's report that Huang addressed a
  meeting of Mast's committee in 2025.
- **Who funds Public First Action is now stated from the records:** Anthropic is the only donor they identify; the group
  says it has raised more than $80 million and names no donor; its one FEC filing shows no donations; and Anthropic's
  chief executive gave $1 million of his own to a separate super PAC with a similar name.
- **The timeline's marks were redrawn** so that equal dollars take equal areas whatever the shape, and three gifts dated
  2024, which had fallen off the left edge, are now announced in their rows instead.
- **The layout is now two columns.** The first half of the figure (what is at stake, who is who, the table, the timeline)
  is on the left and the second half (each chairman's records, how common the ties are, the notes) is on the right, under
  one title. Nothing else changed with it except four phrases that pointed "below". This was done after the audits; the
  words and the marks are those the audits read.
- **Limits were tightened:** the share of a campaign's receipts is "for scale" where part of the money went to a joint
  committee; Crawford's "no report" lines are bounded to the two bills searched; the letter of Nov 12 mentions a talk with
  Nvidia's staff, and the list of what the record does not show now says so.

## Version 3 as first built (Nov 13, 2026)

- **Lobbyists' own gifts are now counted for both companies by one rule, and the result changed the picture.** Version 2
  said of Nvidia "none on file" under each chairman. That was true of Nvidia's employees and of its PAC, and it was all
  that had been searched. The contribution reports lobbyists file with the Senate were then pulled for all three chairmen
  (2024 to 2026) and read the same way for Nvidia's firms, Anthropic's firms and the firms of the groups in the key.
  Lobbyists and a PAC at firms registered for Nvidia gave the three chairmen more than lobbyists at Anthropic's firms did.
  The title, the at-a-glance table, the timeline and each panel now say so.
- **Crawford gained two records on Anthropic's side** from the same search: gifts in April 2026 from lobbyists at two firms
  then registered for Anthropic.
- **Trade groups were searched.** The PACs of two trade groups that list Nvidia as a member, and not Anthropic, gave Mast
  money; TechNet, which lists both companies, gave none of the three anything. A first reading of TechNet's list took one
  page of five and would have said Nvidia was absent; the whole list was then read.
- **What is at stake is stated.** A band at the top says what each company makes, that each is moving into the other's
  business, where the two have clashed in public over chip export limits, and that Nvidia agreed to buy Anthropic stock.
  Each line is a quotation or a dated record.
- **One shared timeline** replaces three separate strips, with the three chairmen on one scale.
- **An at-a-glance table** puts the three side by side by kind of record.
- **Scale.** Each chairman's campaign receipts are given, and the employees' gifts as a share of them.
- **The ads.** Each of the two ad entries has two versions; both were captured and show the same words. Two frames of each ad
  are in the figure. Google's totals are stated for the entry, not for one video.
- **The hearing.** Jack Clark's written statement and the transcript of the Jun 25, 2025 hearing are now cited, so the
  figure says he testified and quotes what he asked for.
- **Applied from the first audit** (all 21 row findings and 30 figure findings; `audit/DISPOSITIONS.csv`): a firm's
  registration for Anthropic took effect Feb 11, 2026, not in March; "no client directed it" was removed, because a
  lobbyist's report does not show that; witnesses "were listed", since a witness list does not show who appeared; grant
  totals say when an award was an exit grant or for another subject; the foundation that paid Horizon and its fiscal year
  are named; the trust is described in Anthropic's own words as independent; party counts include independents; tied
  ranks are shown as ties; the title says the gifts went to committees; negatives say what was searched and for which
  dates; "every documented tie" became "every tie found, in the records searched".

## Version 2 (Nov 13, 2026)

- **A key was added: "Who is who".** The first draft named groups (Americans for Responsible Innovation, Horizon, the
  Institute for Progress, others) without saying how each connects to Anthropic. The key states each link once, each
  from a cited record, and the panels sort their statements by that link.
- **The ads were found.** The first draft said of Public First Action's announced advertisements: "No saved record shows the
  ad or that it ran." That was wrong. Google's political-ads report, already saved in the builder's evidence, lists a
  30-second video aimed at Rep. Moolenaar's district (Aug 5 to 25, 2026) and one aimed at the 38 zip-code areas of Rep.
  Mast's district (Aug 19 to Sep 2, 2026). Both were opened and played; the words on screen name each chairman. The line
  was replaced by the record.
- **Statements name the firm and the client.** "Lobbyists whose firms had clients in the network" became the firm, the
  client it was registered for at the time, and the date. The lobbyist is not named.
- **The search that found nothing is described exactly:** eleven search terms, the member's official X account, posts since
  January 2025, searched Sep 16, 2026.
- **Each bill is described in its official title's words.**

## Corrections to the count of employees' gifts (all before version 1 was shown)

- **16 recovered lines became 9.** Nine gifts to Banks for Senate were first reported with Anthropic as the donor's employer;
  the committee's amended report leaves that field empty. They are counted from the earlier capture and marked. An early
  run counted 16 such lines: six were duplicates (the FEC's bulk file drops cents, so 143.56 there is 143, and the
  comparison was to the cent) and one went to a committee the counting rule does not tie to a member.
- **Totals rose when the second source was finished.** The first totals for Anthropic (130 members, $3.04 million) were
  quoted before the FEC API had been read to the end. The API holds lines the weekly bulk file lacks. The finished count is
  in the README.
- **One committee rule for every line.** An early run tied a party committee, and a PAC that is not a leadership PAC, to
  single members. The rule now admits only a member's campaign committee, a joint fundraising committee linked to that
  one candidate, or a joint or leadership committee the evidence set had already tied to the member.
- **People are counted by name, not by name and zip code.** One donor with two zip codes was counted twice in an early run.

## Not changed

- Donors and lobbyists are not named, here or in the figure.
- Quoted passages longer than a sentence or two are not copied from sources that are not official records.
