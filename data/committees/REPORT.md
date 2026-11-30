# H4 committees, people, posts, statements, summons, news: report (saved by the project from the helper's reply, 2026-11-30)

The helper (inline Opus, agent ac97aa7eb7fd6bf16) could not write this file itself (the harness refuses report .md files from helpers).

`python3 -I build_committees.py --check` exits 0 (846 rows in 7 tables; a control with one changed byte exits 1). DONE written.
All 50 passages in raw/links.tsv were found in their saved copies. raw/ holds 1,100 official files (56 MB), listed in
raw/MANIFEST.sha256. Every repo statement in scope has a line in RECONCILE.tsv: 31 lines (20 kept, 9 corrected, 2 added).

## Corrected (cause)
1. CT13, Sacks: the post he endorsed (saved through X's API) says the AI OVERWATCH Act is "orchestrated by ... Never Trumpers
   and Obama/Biden former staffers". Separately it says Amodei gave money to Democrats and hired Biden staffers "to push this
   issue". It never says Amodei paid for the bill; that is The Register's paraphrase. Sacks's "Correct" is dated Jan 16, 2026
   UTC, five days before The Register's report.
2. "Its co-founder testifying" is wrong for Mast and Crawford. On Mar 11, 2025 Mast hosted a closed full-committee roundtable
   with Dario Amodei (House Majority Leader's weekly recap, an official House page). On Jul 21, 2026 Crawford's committee heard
   Ben Buchanan, whose written statement calls him "an outside advisor to ... Anthropic" (not listed with Anthropic).
3. CT09: the 6 witnesses from the key's groups hold through Nov 2026 (94 Foreign Affairs events, 205 witness listings). But
   "groups Open Philanthropy has funded" is wider than the key: another 25 Foreign Affairs listings (3 for Moolenaar, 4 for
   Crawford) come from organisations in the funder's grants index, mostly with awards on unrelated subjects.
4. CT10: the former Mast aide is Julian Fleischman; he appears in all 8 Open Philanthropy Action Fund reports Q1 2025 to Q3
   2026, not one. His time in Mast's office is still undated.
5. Stake table: Anthropic did speak on Mast's bill. Axios (Sep 8, 2026): "Anthropic supports all three bills"; its policy head
   on X (Nov 22, 2026): "We've long championed the AI OVERWATCH Act ...".
6. Now outdated: "no contact with Nvidia beyond the letters", "X searched only for Anthropic terms", "responses not saved", and
   Crawford's "no fellow, adviser or witness" (Buchanan, plus a CSIS roundtable on Sep 15, 2026).

## New, best first
- The summons: Huang and general counsel Tim Teter "voluntarily agreed" on Nov 17 to transcribed interviews on Dec 1 and Dec 2.
  On Nov 23, after Huang's reinstatement, the chairmen said both "confirmed they will appear". The committees' releases (newest
  Nov 24) announce no subpoena. ABC (Nov 29) says Huang will be questioned "this week".
- ARI: its president wrote to Mast and Moolenaar on Aug 7, 2025 urging hearings on whether Nvidia "took sufficient measures".
  The Foreign Affairs release of Dec 19, 2025 already listed ARI as a supporter of the bill.
- House pay records date the Select Committee people: Saif M. Khan, Senior Advisor, May 20 to Aug 20, 2025; Aaron Dorshow,
  Policy Assistant, Jun 3, 2024 to Aug 22, 2025; Isaac Harris, committee staff Feb 14, 2025 to Mar 12, 2026, then head of the
  Center for AI Safety's new institute.
- Nvidia's side: a Brownstein lobbyist for Nvidia lists "Intern, House Foreign Affairs Committee" as a past post; Reuters
  confirms Nvidia executives held a closed-door meeting with Foreign Affairs (May 2025); on Jan 16-18, 2026 Mast's posts
  addressed Huang and @nvidia and tagged @WallStreetMav, the author of the post Sacks endorsed.
- X since Jan 2025: no post by the three on Anthropic-side words, out of 4,279 posts by their five accounts (a control of three
  other members found 11). A second search (Nov 30, 2026) for ARI's short name and handle (@americans4ri), reposts of it
  included, also found none; the same words on the committees' accounts find @ChinaSelect's one repost of ARI (Oct 31, 2025),
  the control. On Nvidia and chips: Mast's own accounts posted 14 times (11 naming Nvidia or Huang), Moolenaar's 0 (21 reposts,
  19 of them his committee's posts), Crawford's 4.
- Moolenaar named Anthropic in hearing remarks (Apr 16 and Jun 25, 2026). No floor passage by the three names Anthropic or
  Nvidia (132 Congressional Record sections read).
- News count: 93, 81 and 74 of 1,086 hold page for page. Of the 16,743 story pages saved after Nov 12, 600, 465 and 351 name
  them.

## Open gaps
- What was said at the closed Amodei roundtable; which event was the third roundtable of that series.
- The exact date of the 2025 Nvidia meeting; who attended Intelligence's industry briefing of Jul 29, 2025.
- Fleischman's dates in Mast's office need House pay records before 2024.
- Whether the Dec 1-2 interviews happen.
- The Nov 17 Kessler letter and Nov 19 licence documents exist only as Scribd embeds and were not saved.

Register line C390 added (register check: missing 0). The reason for the X pulls is logged in work/x_pull_log.txt.
Files: RECONCILE.tsv, build_committees.py, rows/, raw/MANIFEST.sha256, raw/links.tsv, DONE.

---

# Round 2 (fixes after the card build; saved by the project from the helper's reply)

`python3 -I build_committees.py --check` exits 0: 847 rows (testimony 25, witnesses 337, people 11, posts 340, statements 106,
summons 22, news_pages 6). Builder before these edits: session scratchpad build_committees.before-coordfix.py.

## Fixed
1. Post summaries: each `PO-<unit>-nvidia-summary` row now gives five numbers: the member's own posts, his own reposts, how many
   of those reposts are his committee's (matched by post id among the committee account's saved posts; @committeeonccp is the
   same account under its old handle, author id 1619059471484948480), and the committee account's posts and reposts.

   | Chairman | Own posts | Own reposts (his committee's) | Committee account posts | Committee account reposts |
   |---|---|---|---|---|
   | Mast | 14 (11 naming Nvidia or Huang) | 1 (1) | @HouseForeignGOP 56 | 8 |
   | Moolenaar | 0 | 21 (19) | @ChinaSelect 188 | 16 |
   | Crawford | 4 (1 naming Nvidia) | 4 (2) | @HouseIntel 3 | 0 |

   The earlier "37 reposts" for Moolenaar added @ChinaSelect's own 16 reposts to his 21. Ten off-subject matches ("Jensen
   Beach", fundraising "chip in") are stated separately.
2. `PO-mast-tags-wallstreetmav` is now kind `post_note`; its locator points at `PO-nvidia-2012667571384779079`. A plain count
   of Mast's own `post` rows is 14.
   New note row `PO-moolenaar-reposts-ari` (kind post_note, side network, not counted as a post): on Oct 31, 2025 @ChinaSelect
   reposted a post by Americans for Responsible Innovation (@americans4ri) urging passage of the GAIN AI Act, the day after the
   committee's release of Oct 30, 2025 said Moolenaar "is introducing" the bill (passage checked in the build).
3. `TS-mast-events`: 205 witness listings in the House Committee Repository plus 4 participants the committee's own page lists
   for the closed roundtable of Feb 12, 2025 = 209 rows in witnesses.tsv. None of the 4 is from a group in the key; the RAND
   participant (Jeff Alstott) is among the 25 listings from organisations in the funder's grants index
   (`TS-mast-index-witnesses`); the other three are former officials with no organisation named.
4. Quoting: no cell begins with a straight double quote and none holds a tab or line break (asserted when written); two posts
   that open with a quote mark are written with U+201C. A default csv reader and a QUOTE_NONE reader read all 7 tables and
   RECONCILE.tsv the same (tested). RECONCILE.tsv still 31 lines; its X line carries the corrected numbers and the ARI repost.

## Still open (from the helper)
- What was said at the closed Amodei roundtable; which event was the series' third roundtable.
- The date of the 2025 Nvidia meeting with House Foreign Affairs; who attended Intelligence's industry briefing of Jul 29, 2025.
- Fleischman's dates in Mast's office (pay records before 2024).
- Whether the Dec 1-2 interviews take place.
- Not saved: the Nov 17 Kessler letter and Nov 19 licence documents (Scribd only); Mast's Hudson Institute remarks of Jun 25, 2026.

## Round 8 of the cards (2026-11-30): one new row
- `PP-nvidia-lobbyists` (people.tsv, appended; no other row id moved): the same covered-position scan, read for Nvidia's 42 filings of
  2025-26, finds one lobbyist whose past post names a committee of the three ("Intern, House Foreign Affairs Committee", Mast's;
  row PP-mast-nvidia-lobbyist-intern) and none naming Moolenaar, Crawford, their offices, the Select Committee or the Intelligence
  Committee. It lets the side-by-side card check Nvidia's side for all three chairmen (story reader 7 #12). `--check` exit 0.
