# The three chairmen who summoned Huang: the records that tie them to Anthropic

<!-- This file is written by scripts/build_readme.py from docs/README.template.md: edit the template, not README.md. Every number below is filled from research/. -->

**Status: draft, fourth version (Nov 30, 2026).** Every record behind the post of 20 cards, the figure and the tables
was read again from its source on Nov 29 to 30, 2026. The official ones (FEC filings, lobbying reports, bill records,
House records, tax returns, Google's ad report, TV stations' political files, the funder's grants index) are saved whole
in [`data/`](data/), and one command rebuilds every table, the figure, the cards and this file from them and checks the
result: see [Rebuild everything](#rebuild-everything). The fourth version corrects several statements of the third; each
correction, and its cause, is in [`CHANGES.md`](CHANGES.md). Three independent audits read the third version. In the
fourth, the rows are checked by script, and the cards have been read twenty-seven times for their story and twenty-seven times for
their numbers (see [The audits](#the-audits)), until two story readers in a row found no fault of fact, fairness or quotation; the fixes the readings asked for are in this version. A tie is a record with a date. Nothing here says why anyone acted.

## The post: 20 cards

The records are told as one post of 20 cards, made for social media: who summoned Huang and what is at stake between the
two companies, the people who gave to more than one chairman, who is who, and the ads and who paid for them; then each
chairman in turn (the gifts in order, his bills and the lobbying, his committee); then the three side by side, every side
counted the same way, and what the records do not show. Each card opens full size (1,290 pixels wide) when clicked.

{{CARDS:images}}

[`cards/build_cards.py`](cards/build_cards.py) builds every card from the rows in `data/`, and each card checks the numbers
it prints against those rows as it is built. With `--final --check` it stops unless every card's page is the one recorded
in `cards/html_sha256.tsv` and the post's order and headlines are those in `cards/story_post.tsv`, and unless the
completeness matrix in [`matrix/`](matrix/) has no open row: for each chairman, each kind of record searched for, and
whether it was found, found absent, not yet public or not decidable. The cards in order:

{{TABLE:cards}}

## The figure

The same records are also drawn as one wide timeline, 12,000 pixels wide:
[PNG](figures/nv13-three-chairmen.png) (open it and zoom in), [HTML](figures/nv13-three-chairmen.html) (point at a mark on
the timeline to read it) and [JPG](figures/nv13-three-chairmen.jpg).

## What this is

In letters dated Nov 4 (released Nov 5) and Nov 12, 2026, the chairmen of three House committees wrote to Jensen Huang, the founder of Nvidia: Brian Mast
(Foreign Affairs), John Moolenaar (the Select Committee on the Chinese Communist Party) and Rick Crawford (Intelligence).
The first letter asked him to brief the committees; the second asked for a transcribed interview on Dec 1, 2026 and said a
subpoena would follow otherwise. On Nov 17 the three announced that Huang and Nvidia's general counsel had "voluntarily
agreed to appear" for transcribed interviews on Dec 1 and Dec 2; Nvidia's board had accepted Huang's resignation on Nov 11
and reinstated him on Nov 22, and on Nov 23 the chairmen said both "confirmed they will appear". {{KEY:times}} {{KEY:times_more}}

{{KEY:article}}

This repository sets out, for each of the three chairmen, every tie to Anthropic, or to a group linked to it, found in the
records searched, and how common each tie is across Congress. It holds the figure, the tables it is drawn from, the
primary records those tables are rebuilt from, a link and a passage for every other source, and scripts that rebuild and
check it all. The same search was run on Nvidia's side; the figure does not draw it, and
[What the figure leaves out](#what-the-figure-leaves-out) gives its result.

## The short version

{{TABLE:short}}

- **Ads.** Public First Action, to which Anthropic gave $40 million in 2026, ran video ads naming Mast and Moolenaar on
  Google and bought TV spots in their districts' markets. On screen: "backing legislation to put export controls on
  advanced chips" and "tell him to keep fighting to keep advanced chips from going to our enemies". Its Arkansas ads name
  Sen. Tom Cotton, not Crawford.
- **Employees' own money.** People who gave Anthropic as employer or occupation gave committees of the three chairmen
  {{M:emp:anthropic:three}} ({{N:emp_people:anthropic:three}} people); {{M:emp:anthropic:three:window}} of it is dated Apr 29 to
  May 20, 2026. Of those people, {{W:emp_people:anthropic:more_than_one}} gave to more than one of the three and
  {{W:emp_people:anthropic:all_three}} to all three.
- **Lobbyists' own money.** Lobbyists at firms then registered to lobby for Anthropic gave {{M:lob:anthropic:three}}, all of
  it to Crawford; lobbyists and a PAC at firms registered for groups Open Philanthropy has funded gave {{M:lob:network:three}}.
- **Lobbying.** Reports filed for Anthropic name Mast's AI OVERWATCH Act ({{N:lobby:anthropic:mast:own_bill}} reports),
  Moolenaar's GAIN AI Act ({{N:lobby:anthropic:moolenaar:own_bill}}) and chip-export bills Moolenaar and Crawford cosponsor.
- **In person.** Anthropic's chief executive met Mast's committee at a closed roundtable (Mar 11, 2025); its co-founder
  testified to Moolenaar's (Jun 25, 2025); an outside adviser to Anthropic testified to Crawford's (Jul 21, 2026).
- **Public support.** ARI, a group Open Philanthropy has funded, is named among the backers of Mast's bill in his
  committee's releases, called the Senate's version of Moolenaar's bill a "major win", and asked Mast and Moolenaar in
  Aug 2025 to hold hearings to "examine whether Nvidia took sufficient measures to prevent or report" chip smuggling.
  Axios reported in Sep 2026 that Anthropic supports Mast's bill, and Anthropic's head of policy said so in Nov 2026.
- **Crawford has the fewest records** of the three: {{N:glance:held:aside:crawford}} of the table's {{N:glance:lines:aside}}
  lines hold a record for him, against {{N:glance:held:aside:mast}} for Mast and {{N:glance:held:aside:moolenaar}} for
  Moolenaar. These count kinds of record, not their weight.

## What is at stake between the two companies

{{TABLE:stake}}

## What the records show, in more detail

**Employees' own gifts.** A gift is the donor's own money, not the company's; the FEC line shows the employer and
occupation the donor wrote down.

{{TABLE:employees}}

- Mast: {{TIE:CT01}}
- Moolenaar: {{TIE:CT21}}
- Crawford: {{TIE:CT40}}

These gifts are common. {{N:rate:anthropic:members}} of the {{N:rate:anthropic:serving}} serving members of Congress have
received a gift from someone who gave Anthropic as employer or occupation ({{M:rate:anthropic:usd}} in
{{C:rate:anthropic:lines}} lines; {{N:rate:anthropic:parties}}), counted by the same rule.

**Lobbyists' own gifts.** Each is reported by the lobbyist, or by the firm for its PAC. The reports do not show whether a
client asked for it. In brackets: the part given by lobbyists listed for that client in the quarter of the gift.

{{TABLE:lobbyists}}

- Crawford, Anthropic's firms: {{TIE:CT43}}
- Mast, firms of groups in the key: {{TIE:CT11}}
- Moolenaar, firms of groups in the key: {{TIE:CT33}}

**Trade groups' PACs.** {{TIE:CT52}}

**AnthroPAC.** Anthropic's political committee has paid committees of {{N:pac:anthropic:members}} of the
{{N:rate:anthropic:serving}} serving members ({{M:pac:anthropic:usd}}, its reports through Oct 14, 2026); among the three,
Mast ({{M:anthropac:mast:usd}}, {{D:anthropac:mast:date}}) and Crawford ({{M:anthropac:crawford:usd}}, {{D:anthropac:crawford:date}}), and nothing to
Moolenaar.

**Lobbying on their bills.**

- Mast: {{TIE:CT03}}
- Moolenaar: {{TIE:CT24}} {{TIE:CT68}}
- Crawford: {{TIE:CT42}}

**The ads as they ran.**

- Mast: {{TIE:CT06}} {{TIE:CT63}}
- Moolenaar: {{TIE:CT27}} {{TIE:CT64}}
- Crawford: {{TIE:CT51}}

The frames are in [`sources/ads/`](sources/ads/) and [`research/nv13_frames/`](research/nv13_frames/); the station files
and Google's report are in [`data/ads_key/raw/`](data/ads_key/raw/). Public First Action's announcement of Jul 17, 2026 of ads
"highlighting the strong records of 12 Republican members of Congress" lists {{N:pfa_page_members}} House Republicans; Mast and
Moolenaar are among them, Crawford is not.

**Who funds the group that ran them.** {{KEY:pfa_donors}} {{KEY:pfa_ceo}}

**In person.**

- Mast: {{TIE:CT61}}
- Moolenaar: {{TIE:CT23}}
- Crawford: {{TIE:CT74}}

**Public support for the bills.**

- Mast's bill: {{TIE:CT58}}
- Moolenaar's bill: {{TIE:CT60}}
- Both: {{TIE:CT65}}

**Groups Open Philanthropy, or its related foundation, has funded.** ARI's PAC gave to all three (to Moolenaar through a
joint fundraising committee); its PACs gave to {{N:ari_pac_candidates}} candidates in all ({{M:ari_pac_usd}}, Feb 2025 to
Oct 14, 2026). The panels give, for Mast, a Horizon fellow with his committee (CT08), six witnesses from groups in the key
(CT09), a former aide who lobbies for Open Philanthropy Action Fund (CT10) and reports for two such groups naming his State
Department bill (CT67); for Moolenaar, a Horizon fellow (CT29), an Institute for Progress fellow paid as his committee's
senior adviser (CT30), two former committee staff now at such groups (CT31, CT32), reports filed for the Center for AI
Safety Action Fund naming his bills (CT70) and his committee's repost of ARI's call to pass his GAIN AI Act (CT80). Each is worded in `research/nv13_ties.csv` and sourced in `research/evidence.tsv`.

**Said in public.**

- Mast's committee: {{TIE:CT12}}
- On Mast's bill: {{TIE:CT13}}
- Anthropic on Mast's bill: {{TIE:CT62}}
- Moolenaar: {{TIE:CT69}}

**Looked for and not found.** For each of the three chairmen, the panels record: {{TIE:CT20}}

## Who is who: how each group connects to Anthropic

Each line rests on the rows named in `research/nv13_key.csv`; their sources are in `research/evidence.tsv`.

{{TABLE:key}}

No record here shows Anthropic directing Open Philanthropy or any of these groups, or any of them directing a member of
Congress. A grant total is what was awarded over the years given; it does not show money still flowing. Every total
follows the funder's grants index as read on Nov 30, 2026 (`data/ads_key/raw/grants_index/`, with the reading of Nov 24
kept beside it).

## What the records do not show

- Any contact between these members and Anthropic about Huang, or why any of them signed the letters.
- What was said at the closed roundtable with Anthropic's chief executive (Mar 11, 2025) or at Huang's meeting with Mast's
  committee in 2025, whose date the records do not give.
- Why any donor or lobbyist gave, or whether a client asked a lobbyist to give.
- Which offices a lobbying report's lobbyists visited, or what they asked for.
- Which of Public First Action's donors paid for the ads. Anthropic says its money to the group cannot be used to influence
  any candidate's election; the ads ask viewers to call the congressman and do not ask for a vote.
- That a grant came with any instruction, or that a past award means money still flows.
- Who on a witness list appeared, except where a transcript is cited.
- Anything about the truth of the reports on Huang. This repository is not about them.

Not finding a record is not proof that nothing happened.

**Not yet public:** the FEC's post-general reports, Oct 15 to Nov 23, 2026 (public Dec 4, 2026; they will show where the
money given to the Crawford Victory Committee in October went); lobbyists' contribution reports for Jul to Dec 2026 (due Jan 30, 2027); lobbying
reports for Oct to Dec 2026 (due Jan 20, 2027).

**Not searched:** trade groups other than the three whose member lists were read (the Semiconductor Industry Association,
the Information Technology Industry Council, TechNet); cable systems and radio.

## What the figure leaves out

The same search was run on Nvidia's side, by the same rules. The figure does not draw it: its subject is the ties to
Anthropic. Its notes say so, and the rows are in the tables (the rows of `research/nv13_ties.csv` with section `nvidia`, the
`nvidia` lines of `research/nv13_glance.csv`, and the Nvidia-side lines of `research/lobbyist_gifts.csv` and
`research/trade_pac_gifts.csv`).

{{TABLE:nvidia}}

- **Lobbyists and PACs at firms registered to lobby for Nvidia:** {{M:lob:nvidia:three}} to the three (Mast
  {{M:lob:nvidia:mast:total}}, Moolenaar {{M:lob:nvidia:moolenaar:total}}, Crawford {{M:lob:nvidia:crawford:total}}), against
  {{M:lob:anthropic:three}} from lobbyists at Anthropic's firms; {{M:lob:nvidia:mast:window}} of Mast's is dated Nov 17 to
  Dec 31, 2025.
- **Lobbying:** Mast: {{TIE:CT16}} Moolenaar: {{TIE:CT36}}
- **In person:** {{TIE:CT59}} {{TIE:CT78}}
- **Posts:** Mast: {{TIE:CT75}}

## Rebuild everything

```
python3 scripts/build_all.py --check     # rebuild every table and the figure's page from data/ and compare with the committed files
python3 scripts/build_all.py             # rebuild them, write them, and check them (the PNG and JPG need playwright)
```

It needs Python 3.10 or later and pillow (`pip install pillow`); the full build also needs `pip install playwright` and
`playwright install chromium`. It runs, in order, and stops at the first failure:

1. the four streams' builders, each with `--check`: each rebuilds its `rows/` from its `raw/`, checks every file of `raw/`
   against `raw/MANIFEST.sha256`, and compares the rows byte for byte;
2. `scripts/links_archive.py --check data/links_archive data/*/raw`, which rebuilds the table of Internet Archive captures
   of the linked pages from its saved answers and compares it;
3. `scripts/derive_research.py`, which writes every table in `research/` from `data/*/rows/`;
4. `scripts/build_nv13.py`, which draws the figure from `research/`;
5. `scripts/build_readme.py`, which writes this file from `docs/README.template.md` and `research/`;
6. `scripts/verify_nv13.py`, which checks the figure against the tables and recounts the tables a second way from the
   primary records (each employee's gift on its committee's FEC filing, each lobbyist's gift on its LD-203 item, the
   reports naming each chip bill in the Senate's lobbying-disclosure answers, each grant in the funder's index, the ads in
   Google's report and the Census Bureau's table, and every passage that has a copy in `data/`);
7. `cards/build_cards.py --final --check`, when the `cards/` folder is present: it builds the 20 cards' pages from
   `data/*/rows/` (each card asserts its numbers against the rows), refuses while `matrix/gap_matrix.tsv` has an open row,
   and compares each page with `cards/html_sha256.tsv` and the post's order and headlines with `cards/story_post.tsv`.

What each data folder holds (each has its own `REPORT.md` and `RECONCILE.tsv`, which gives the disposition of every
statement the third version made in its scope):

| Folder | What | Builder |
|---|---|---|
| `data/money/` | the committees' own FEC filings for the three chairmen, AnthroPAC, Nvidia's PAC, ARI's PACs, three trade groups' PACs, Public First and Public First Action; the FEC bulk and API lines and the ledger of every serving member's lines behind the base rate; lobbyists' contribution reports (LD-203) and the firms' registrations | `build_money.py` |
| `data/lobbying/` | every lobbying filing for Anthropic, Nvidia and the groups in the key, 2024 to 2026, from the Senate's lobbying-disclosure API; govinfo's bill-status records of every bill the three sponsored or cosponsored; the Congressional Record texts of the Senate amendments; the Foreign Affairs Committee's vote records | `build_lobbying.py` |
| `data/ads_key/` | Google's political-ads report; the political files of 71 TV stations; the Census Bureau's district-to-ZIP table; the FEC's records of outside spending; Anthropic's prospectus and Nvidia's filings; tax returns (Form 990 and 990-PF); the funder's grants index | `build_ads_key.py` |
| `data/committees/` | the House Committee Repository's events and witness lists; hearing transcripts and statements; the committees' releases and letters; the House's statements of disbursements (pay records); Congressional Record sections; posts on X saved through X's own API; the page list behind the news counts | `build_committees.py` |

Public records are saved whole, names and all, as filed. News reports and organisations' pages are not copied: each
stream's `raw/links.tsv` gives the address, the passage relied on and when it was read. `raw/links.tsv` and
`raw/MANIFEST.sha256` also name the path of the builder's own saved copy on its machine; those paths are not in this
repository. For each linked web address, [`data/links_archive/links_archive.tsv`](data/links_archive/links_archive.tsv)
gives the Internet Archive's capture closest to the time the page was read, from the Archive's capture index (its answers
are saved whole in `data/links_archive/answers/`), with the capture's status code (some captures are of a redirect or an
error page); or it says that the index holds none, that the index refused the query, or that the link is not a web
address. A "none" is written only when a control address, a page known to be captured, was asked the same way and came
back with a capture. A capture is the Archive's copy at its own time: it was not compared with the copy read for these
records.

## How the employees' gifts were counted

1. **The rule.** An FEC line counts if it is from an individual whose employer or occupation names the company (a word
   within two letters of ANTHROPIC, within one of NVIDIA), it is in the latest version of its report, it is not a memo
   line, and the receiving committee is his campaign committee, his leadership PAC or his own joint fundraising committee
   (the gross gift); a joint committee shared with other candidates counts only as the share his committees report.
   48-hour notices count until a report covers them; refunds to the same person are netted; there is no date cutoff.
2. **The people.** One person across lines only on the same name and ZIP code; lines at two places join only when a record
   ties them (the receiving committee's own aggregate). Otherwise two people. The tables give people by number; their
   names are in the filings in `data/money/raw/`.
3. **Rank and share.** The rank is within the chamber over every serving member, those with nothing included: 1 + the
   number of House members with more ({{N:house_members}} serving on the House Clerk's list of Nov 3, 2026). The share is
   the part the campaign committee itself reported (its own lines and the joint committee's transfers to it) over its
   total receipts, Jan 1, 2025 to Oct 14, 2026.
4. **Across Congress.** The same rule applied to every serving member, through a ledger of every line re-read from its
   filing (`data/money/raw/fec/all_members/`); `data/money/rows/reread.tsv` lists the lines that ledger could not point to a
   filing for, and how each was re-read.

## How the lobbyists' gifts were counted

1. **The files.** Every contribution report (form LD-203) with an item whose honoree is Mast, Moolenaar or Crawford,
   filing years 2024 to 2026, and every lobbying registration and report of the firms; reports for the second half of 2026
   are not yet due.
2. **The rule.** An item counts if it names the chairman and the firm had a lobbying registration for the client on the
   day of the gift. Three sides are read the same way: Nvidia's firms, Anthropic's firms, and firms registered for the
   groups in the key.
3. **Listed or not.** A lobbyist is "listed" for a client when a filing of that firm for the client names him or her for
   the quarter of the gift. A gift by another lobbyist at the firm, or by the firm's PAC, is counted and marked as such.
   ARI's own PAC is counted as its PAC, not as a lobbyist's gift.

## The audits

Three audits by a model from another maker (GPT-6.1 Sol, run through Codex with no network access) read the second and
third versions of the figure and their rows against the saved originals; their briefs, reports, findings and the
disposition of every finding are in [`audit/`](audit/). They read records of the third version; the fourth version
re-read every record from its source, and where it found the third version wrong it says so in `CHANGES.md`. This fourth
version has been checked by script only (`scripts/verify_nv13.py`); its rows have not been read by an independent reader.

The 20 cards were read in twenty-seven rounds, each time by readers new to them: Claude, the model that drafted them, in fresh
sessions given only the cards and the rows. In each round a story reader judged whether each card, and the post as a
whole, reads clearly and fairly, and a number reader looked up the row behind every number printed (the committee vote
tallies from page images of the vote records). Each reader's copy held two faults planted on purpose; fifty-two of the fifty-four
readers found both of theirs. The nineteenth and twenty-first story readers each found one of their two and missed a fault of
the same kind, a narrowed scope or a missing side in a headline or lead (Nvidia's side left out of the lead card's comparison;
the posts card's search period stretched to "never"); the build refuses the first in the cards as published, and builds the
second's period from the search's own start date. The findings of all twenty-seven rounds are worked into the cards, as [`CHANGES.md`](CHANGES.md) lists.
The readings stopped by a rule set before them: they end when two story readers in a row find no fault of fact, fairness or
quotation beyond the planted ones, and the twenty-sixth and twenty-seventh did; the twenty-seventh number reader found no wrong
number beyond its plants. One change came after the last reading: the cards now say the policy groups are ones Open
Philanthropy "has funded", not "funds", because some of its awards to them ended years ago (the build refuses the present
tense); nothing else on the cards changed. Points of clarity the last two story readers both raised are listed in
`CHANGES.md` and were left as they were, since no reader would read a change made after them. No reader from another maker has read the cards.

## What is in this repository

| Path | What |
|---|---|
| `figures/` | the figure as .png, .jpg, .html |
| `cards/` | the post of 20 cards: the code that builds them from `data/`, the cards as .png (`cards/png/`), and the records its check compares (`html_sha256.tsv`, `story_post.tsv`) |
| `matrix/` | the completeness matrix: each chairman by each kind of record searched for, with its status (`gap_matrix.tsv`, `gap_matrix_summary.tsv`, `kinds.tsv`, `units.tsv`) |
| `data/<stream>/raw/` | the primary records, saved whole, with `MANIFEST.sha256` (sha256, size, source address, time read) and `links.tsv` (pages linked and quoted, not copied) |
| `data/links_archive/` | the Internet Archive capture closest to each linked page's reading time (`links_archive.tsv`), from the Archive's capture index, with its saved answers; built by `scripts/links_archive.py` |
| `data/<stream>/rows/` | one row per record found or searched for, rebuilt from `raw/` by the stream's builder; `REPORT.md` and `RECONCILE.tsv` beside it |
| `research/nv13_ties.csv` | the records in the three panels, as worded in the figure, and the rows of section `nvidia` from the same search of Nvidia's side, which the figure does not draw |
| `research/nv13_key.csv`, `grants_cited.csv`, `grants_paid.csv` | the key's lines, the awards behind its totals, and the payments in tax returns |
| `research/nv13_stake.csv`, `nv13_events.csv` | the lines on what is at stake, and the dated events on the timeline |
| `research/nv13_numbers.csv`, `nv13_glance.csv`, `nv13_members.csv` | every number computed for the figure, the at-a-glance table, and the chairmen's header lines |
| `research/employee_gifts.csv`, `employee_gift_rates.csv` | every counted gift line to the three, with its filing and line; the counts across Congress |
| `research/lobbyist_gifts.csv`, `trade_pac_gifts.csv`, `pac_base_rates.csv` | the lobbyists' gifts, the trade groups' PACs' gifts, AnthroPAC's and Nvidia's PAC's reach |
| `research/lobbying_filings.csv`, `lobbying_bill_reports.csv`, `lobbying_family_reports.csv`, `chip_bills.csv` | every lobbying filing read; the reports naming each bill number; for each chip-export measure, how each report names it; the chip-export bills |
| `research/evidence.tsv` | for every row of the figure, each data row it rests on, with its source, locator, passage, and its copy in `data/` or its link |
| `research/story_pages.tsv` | the 1,086 saved news pages behind "named on N pages", and which name each chairman |
| `research/nv13_frames/`, `sources/` | the four ad frames the figure shows; the third version's copies of sources, kept as they were |
| `scripts/` | `build_all.py` and the scripts it runs; `as_built/` holds the third version's builder scripts, which need its evidence sets |
| `docs/README.template.md` | the text of this file, with the placeholders `scripts/build_readme.py` fills from `research/` |
| `audit/`, `CHANGES.md` | the three audits of the third version, and what changed between versions with every error found on the way |

Links to lda.senate.gov in saved files open under lda.gov with the same path: the Senate's lobbying-disclosure site no longer
answers at its old address (December 22, 2026).

## Who made this

The figure, the cards, the tables, the scripts and this file were drafted with Claude, a model made by Anthropic, working at the
direction of the repository's owner. Anthropic is the subject of the figure. For that reason every statement is tied to
a record a reader can open, the primary records are in the repository with the code that rebuilds every number from
them, the third version was audited by another company's model, the same search was run on Nvidia's side and its result
is stated above, and the corrections made on the way are listed in [`CHANGES.md`](CHANGES.md).
