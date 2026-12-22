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

[![Card 1 of 20: Anthropic’s employees gave $134,250 to the three chairmen who summoned Jensen Huang and to their fundraising committees](cards/png/01-lead_three-all.png)](cards/png/01-lead_three-all.png)

[![Card 2 of 20: Three chairmen gave Jensen Huang a choice: an interview, or a subpoena](cards/png/02-summons-all.png)](cards/png/02-summons-all.png)

[![Card 3 of 20: Anthropic and Nvidia clashed over chip exports in 2025, and do business together](cards/png/03-rivals-all.png)](cards/png/03-rivals-all.png)

[![Card 4 of 20: Two people gave to all three chairmen: $49,000 and $21,000](cards/png/04-givers-all.png)](cards/png/04-givers-all.png)

[![Card 5 of 20: A group Anthropic funds ran ads praising Mast and Moolenaar for backing export controls on AI chips](cards/png/05-the_ads-all.png)](cards/png/05-the_ads-all.png)

[![Card 6 of 20: Five people have had a role or a stake in both circles: Open Philanthropy’s and Anthropic’s](cards/png/06-circle-all.png)](cards/png/06-circle-all.png)

[![Card 7 of 20: $52,000 of the $57,000 from Anthropic’s employees came in 13 days, April 29–May 11, 2026](cards/png/07-in_order-mast.png)](cards/png/07-in_order-mast.png)

[![Card 8 of 20: Anthropic’s lobbyists named Mast’s AI chip-export bill in 8 reports; Nvidia’s named it in 6](cards/png/08-bill_lobbying-mast.png)](cards/png/08-bill_lobbying-mast.png)

[![Card 9 of 20: Anthropic’s and Nvidia’s chiefs met Mast’s committee only in private: none of its 209 witness listings came from either company](cards/png/09-committee-mast.png)](cards/png/09-committee-mast.png)

[![Card 10 of 20: $21,000 of the $31,750 from Anthropic’s employees came in 5 days, May 16–20, 2026](cards/png/10-in_order-moolenaar.png)](cards/png/10-in_order-moolenaar.png)

[![Card 11 of 20: Anthropic’s and Nvidia’s lobbyists each named bills Moolenaar sponsors or cosponsors in 12 reports](cards/png/11-bill_lobbying-moolenaar.png)](cards/png/11-bill_lobbying-moolenaar.png)

[![Card 12 of 20: Anthropic co-founder Jack Clark testified before Moolenaar’s committee, with Moolenaar presiding](cards/png/12-committee-moolenaar.png)](cards/png/12-committee-moolenaar.png)

[![Card 13 of 20: Four people have held posts both at Moolenaar’s committee and at groups Open Philanthropy or Good Ventures has funded](cards/png/13-people-moolenaar.png)](cards/png/13-people-moolenaar.png)

[![Card 14 of 20: $35,000 of the $45,500 from Anthropic’s employees went to his joint fundraising committee on a single day, Oct. 5, 2026](cards/png/14-in_order-crawford.png)](cards/png/14-in_order-crawford.png)

[![Card 15 of 20: Only Crawford got gifts from lobbyists at firms Anthropic hired: $6,000, in April 2026](cards/png/15-lobby_committee-crawford.png)](cards/png/15-lobby_committee-crawford.png)

[![Card 16 of 20: No witness listed at Crawford’s committee since Jan. 2025 came from Anthropic or Nvidia, though one says he advises Anthropic](cards/png/16-bill_lobbying-crawford.png)](cards/png/16-bill_lobbying-crawford.png)

[![Card 17 of 20: On their own five X accounts, the three chairmen never named Anthropic in 4,279 posts and reposts since Jan. 2025](cards/png/17-said-all.png)](cards/png/17-said-all.png)

[![Card 18 of 20: The ads, ARI’s letter and people tied to the groups involve only Mast and Moolenaar, while lobbying reports and ARI’s PAC involve all three](cards/png/18-meets-all.png)](cards/png/18-meets-all.png)

[![Card 19 of 20: $143,750 from Anthropic’s employees, PAC and lobbyists at firms it hired, to the three and their fundraising committees; $22,000 from Nvidia’s side](cards/png/19-every_side_three-all.png)](cards/png/19-every_side_three-all.png)

[![Card 20 of 20: The Dec. 1–2 interviews and three sets of filings due by Feb. 2, 2027 could change what these cards show](cards/png/20-closing-all.png)](cards/png/20-closing-all.png)

[`cards/build_cards.py`](cards/build_cards.py) builds every card from the rows in `data/`, and each card checks the numbers
it prints against those rows as it is built. With `--final --check` it stops unless every card's page is the one recorded
in `cards/html_sha256.tsv` and the post's order and headlines are those in `cards/story_post.tsv`, and unless the
completeness matrix in [`matrix/`](matrix/) has no open row: for each chairman, each kind of record searched for, and
whether it was found, found absent, not yet public or not decidable. The cards in order:

| Card | Whose | Headline |
|---|---|---|
| [1](cards/png/01-lead_three-all.png) | All three | Anthropic’s employees gave $134,250 to the three chairmen who summoned Jensen Huang and to their fundraising committees |
| [2](cards/png/02-summons-all.png) | All three | Three chairmen gave Jensen Huang a choice: an interview, or a subpoena |
| [3](cards/png/03-rivals-all.png) | All three | Anthropic and Nvidia clashed over chip exports in 2025, and do business together |
| [4](cards/png/04-givers-all.png) | All three | Two people gave to all three chairmen: $49,000 and $21,000 |
| [5](cards/png/05-the_ads-all.png) | All three | A group Anthropic funds ran ads praising Mast and Moolenaar for backing export controls on AI chips |
| [6](cards/png/06-circle-all.png) | All three | Five people have had a role or a stake in both circles: Open Philanthropy’s and Anthropic’s |
| [7](cards/png/07-in_order-mast.png) | Mast | $52,000 of the $57,000 from Anthropic’s employees came in 13 days, April 29–May 11, 2026 |
| [8](cards/png/08-bill_lobbying-mast.png) | Mast | Anthropic’s lobbyists named Mast’s AI chip-export bill in 8 reports; Nvidia’s named it in 6 |
| [9](cards/png/09-committee-mast.png) | Mast | Anthropic’s and Nvidia’s chiefs met Mast’s committee only in private: none of its 209 witness listings came from either company |
| [10](cards/png/10-in_order-moolenaar.png) | Moolenaar | $21,000 of the $31,750 from Anthropic’s employees came in 5 days, May 16–20, 2026 |
| [11](cards/png/11-bill_lobbying-moolenaar.png) | Moolenaar | Anthropic’s and Nvidia’s lobbyists each named bills Moolenaar sponsors or cosponsors in 12 reports |
| [12](cards/png/12-committee-moolenaar.png) | Moolenaar | Anthropic co-founder Jack Clark testified before Moolenaar’s committee, with Moolenaar presiding |
| [13](cards/png/13-people-moolenaar.png) | Moolenaar | Four people have held posts both at Moolenaar’s committee and at groups Open Philanthropy or Good Ventures has funded |
| [14](cards/png/14-in_order-crawford.png) | Crawford | $35,000 of the $45,500 from Anthropic’s employees went to his joint fundraising committee on a single day, Oct. 5, 2026 |
| [15](cards/png/15-lobby_committee-crawford.png) | Crawford | Only Crawford got gifts from lobbyists at firms Anthropic hired: $6,000, in April 2026 |
| [16](cards/png/16-bill_lobbying-crawford.png) | Crawford | No witness listed at Crawford’s committee since Jan. 2025 came from Anthropic or Nvidia, though one says he advises Anthropic |
| [17](cards/png/17-said-all.png) | All three | On their own five X accounts, the three chairmen never named Anthropic in 4,279 posts and reposts since Jan. 2025 |
| [18](cards/png/18-meets-all.png) | All three | The ads, ARI’s letter and people tied to the groups involve only Mast and Moolenaar, while lobbying reports and ARI’s PAC involve all three |
| [19](cards/png/19-every_side_three-all.png) | All three | $143,750 from Anthropic’s employees, PAC and lobbyists at firms it hired, to the three and their fundraising committees; $22,000 from Nvidia’s side |
| [20](cards/png/20-closing-all.png) | All three | The Dec. 1–2 interviews and three sets of filings due by Feb. 2, 2027 could change what these cards show |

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
and reinstated him on Nov 22, and on Nov 23 the chairmen said both "confirmed they will appear". The letters followed a New York Times report of Oct 29, 2026, headlined "Nvidia Chief, Jensen Huang, Is Seen as Target of Chinese Spy Plot"; Nvidia told the Times his meetings with a customer's executive were "not unusual or unexpected". The Times report also carries Nvidia's statement that such customers receive "zero information relevant to national security" and that it had "investigated and debunked" claims that the customer was smuggling chips, and says that when the president was first briefed, "U.S. officials did not believe the Nvidia executive knew" of the intelligence gathering the report describes. It adds: "It is unclear whether intelligence officials have since updated their assessment, but some senior officials inside the Trump administration doubt that Mr. Huang could have remained unaware".

An article on X on Nov 12, 2026 alleged that "Anthropic's people overlap with the think tanks, ex-officials and forums behind this coverage."

This repository sets out, for each of the three chairmen, every tie to Anthropic, or to a group linked to it, found in the
records searched, and how common each tie is across Congress. It holds the figure, the tables it is drawn from, the
primary records those tables are rebuilt from, a link and a passage for every other source, and scripts that rebuild and
check it all. The same search was run on Nvidia's side; the figure does not draw it, and
[What the figure leaves out](#what-the-figure-leaves-out) gives its result.

## The short version

| Whose | Record | Rep. Brian Mast | Rep. John Moolenaar | Rep. Rick Crawford |
|---|---|---|---|---|
| Anthropic | Its employees' own gifts | $57,000 · 7 people | $31,750 · 6 people | $45,500 · 3 people |
| Anthropic | AnthroPAC, its political committee | $2,500 | – | $1,000 |
| Anthropic | Its lobbying reports naming a bill of his | 8 (his own bill) | 12 (4 his own bill) | 12 (bills he cosponsors) |
| Anthropic | Anthropic, or an adviser to it, before his committee | its CEO, closed roundtable, Mar 11, 2025 | its co-founder testified, Jun 25, 2025 | an outside adviser to it testified, Jul 21, 2026 |
| Anthropic | Gifts from lobbyists at its firms | – | – | $6,000 |
| Anthropic | PACs of trade groups that list it and not Nvidia | – (none found) | – (none found) | – (none found) |
| Public First Action (funded by Anthropic) | An ad naming him on Google, by Public First Action | Aug 19 to Sep 2, 2026 | Aug 5–25, 2026 | – (its Arkansas ads name Sen. Cotton) |
| Public First Action (funded by Anthropic) | Its TV spots in his market (station files) | 5 of 6 aired, Aug 2026 | 1 of 5 aired, Aug 2026 | – (none at his markets' stations) |
| Groups Open Philanthropy has funded | ARI's PAC | $2,500 | $2,500 (to a joint committee) | $1,000 |
| Groups Open Philanthropy has funded | Fellows, advisers and former staff | 2 records | 4 records | – |
| Groups Open Philanthropy has funded | Witnesses listed for his committee's hearings | 6 people | – | – |
| Groups Open Philanthropy has funded | Gifts reported by lobbyists and PACs of their firms | $4,500 | $1,500 | – |
| Groups Open Philanthropy has funded | Their lobbying reports naming a bill of his | 3 (State Department bill) | 5 (chip bills) | 5 (chip bills) |
| Groups Open Philanthropy has funded | ARI's public support for a bill of his | his bill (Dec 2025, Jan 2026) | the Senate version (Sep 2025) | – |
| Groups Open Philanthropy has funded | ARI's letter to him on Nvidia | Aug 7, 2025 | Aug 7, 2025 | – |

- **Ads.** Public First Action, to which Anthropic gave $40 million in 2026, ran video ads naming Mast and Moolenaar on
  Google and bought TV spots in their districts' markets. On screen: "backing legislation to put export controls on
  advanced chips" and "tell him to keep fighting to keep advanced chips from going to our enemies". Its Arkansas ads name
  Sen. Tom Cotton, not Crawford.
- **Employees' own money.** People who gave Anthropic as employer or occupation gave committees of the three chairmen
  $134,250 (11 people); $76,000 of it is dated Apr 29 to
  May 20, 2026. Of those people, three gave to more than one of the three and
  two to all three.
- **Lobbyists' own money.** Lobbyists at firms then registered to lobby for Anthropic gave $6,000, all of
  it to Crawford; lobbyists and a PAC at firms registered for groups Open Philanthropy has funded gave $6,000.
- **Lobbying.** Reports filed for Anthropic name Mast's AI OVERWATCH Act (8 reports),
  Moolenaar's GAIN AI Act (4) and chip-export bills Moolenaar and Crawford cosponsor.
- **In person.** Anthropic's chief executive met Mast's committee at a closed roundtable (Mar 11, 2025); its co-founder
  testified to Moolenaar's (Jun 25, 2025); an outside adviser to Anthropic testified to Crawford's (Jul 21, 2026).
- **Public support.** ARI, a group Open Philanthropy has funded, is named among the backers of Mast's bill in his
  committee's releases, called the Senate's version of Moolenaar's bill a "major win", and asked Mast and Moolenaar in
  Aug 2025 to hold hearings to "examine whether Nvidia took sufficient measures to prevent or report" chip smuggling.
  Axios reported in Sep 2026 that Anthropic supports Mast's bill, and Anthropic's head of policy said so in Nov 2026.
- **Crawford has the fewest records** of the three: 7 of the table's 15
  lines hold a record for him, against 13 for Mast and 11 for
  Moolenaar. These count kinds of record, not their weight.

## What is at stake between the two companies

| | | |
|---|---|---|
| Nvidia | Chips | It sells AI chips, and two of the chairmen have bills on their export. Mast's has passed his committee and no further (latest action Jan 21, 2026); Moolenaar's has not left committee. Mast, in his committee's release of Jan 21, 2026: "Companies like Nvidia are requesting to sell millions of advanced AI chips, which are the cutting edge of warfare, to Chinese military companies like Alibaba and Tencent." |
| &nbsp; | Now also AI models | Nvidia also releases open AI models: "NVIDIA is the first to release a collection of state-of-the-art open models, training datasets and reinforcement learning environments and libraries" (Dec 15, 2025). |
| &nbsp; | On the Senate's bill | TechSpot, Sep 4, 2025: "Nvidia has since posted a statement opposing the GAIN AI Act." |
| &nbsp; | Its own filings | Nvidia's latest quarterly report (quarter to Jul 26, 2026, filed Aug 26, 2026) does not name Anthropic. It names OpenAI. Its report for the quarter to Oct 25, 2026 was not yet filed on Nov 30, 2026. |
| Anthropic | AI models | Anthropic runs its Claude models on other companies' chips; its prospectus of Nov 19, 2026: "We train and serve Claude natively across four major chip families (AWS Trainium, Google TPUs, NVIDIA GPUs, and AMD GPUs)". |
| &nbsp; | Now also a chip-design team | In Aug 2026 its spokesperson confirmed "that the company was building an in-house silicon team to design custom chips for Claude". The prospectus says it depends on "third-party chip design and services companies" for "certain custom accelerator platforms". No record found describes finished chips or chips for sale. |
| &nbsp; | On export controls | Anthropic asks for tighter limits on chip exports: its co-founder's written statement to Moolenaar's committee, Jun 25, 2025, says "the U.S. government should control the proliferation of powerful AI systems by maintaining and strengthening export controls of advanced semiconductors to China". That was its general position, not a statement on either House bill. Since then it has spoken on Mast's: Axios reported on Sep 8, 2026 that "Anthropic supports all three bills" (the AI OVERWATCH, Chip Security and MATCH Acts) and is ending its membership in ITI over them, and its head of policy posted on Nov 22, 2026: "We’ve long championed the AI OVERWATCH Act, the MATCH Act, and the Chip Security Act, and we urge Congress to swiftly pass them." |
| &nbsp; | Its own account | Announcing its first gift to Public First Action: "Nor are they for the benefit of Anthropic as an AI developer". That is the company's statement; no record here tests it. |
| Both | May 1, 2025 | An Nvidia spokesperson said American firms should "rise to the challenge, rather than tell tall tales" about chip smuggling, and: "America cannot manipulate regulators to capture victory in AI." |
| &nbsp; | &nbsp; | Anthropic's spokesperson told Fortune (published May 2, 2025): "National security is bigger than the interest of any single company." The article does not say when the spokesperson spoke. |
| &nbsp; | Partners since Nov 2025 | Nov 18, 2025: "NVIDIA and Microsoft are committing to invest up to $10 billion and up to $5 billion respectively in Anthropic"; Anthropic and Nvidia announced "a deep technology partnership", and CNBC reported Anthropic's commitment to buy up to one gigawatt of compute on Nvidia systems. |
| &nbsp; | Also shareholders | Anthropic's prospectus of Nov 19, 2026 (offering price $83.00): seven companies are to buy $26.0 billion of its Class N stock at that price in a private placement, and "NVIDIA Corporation (“NVIDIA”) will purchase 120,481,927 shares of our Class N common stock for approximately $10.0 billion", as many as Google. The prospectus also names "Our strategic partnership with NVIDIA" and commitments to spend up to $120.5 billion (SpaceXAI), up to about $44.6 billion (Nscale) and about $41.3 billion (Lambda) for compute powered by NVIDIA GPUs. |

## What the records show, in more detail

**Employees' own gifts.** A gift is the donor's own money, not the company's; the FEC line shows the employer and
occupation the donor wrote down.

| Chairman | From people who gave Anthropic as employer or occupation | People | Lines | Dates | The part his campaign committee itself reported, as a share of its receipts (Jan 1, 2025 to Oct 14, 2026) | Rank in the House by these dollars |
|---|---|---|---|---|---|---|
| Rep. Brian Mast | $57,000 | 7 | 10 | Oct 6, 2025 to May 11, 2026 | $49,000, 0.96% of $5,097,731.89 | 10th of 433 |
| Rep. John Moolenaar | $31,750 | 6 | 7 | Sep 29, 2025 to Oct 14, 2026 | $31,750, 1.53% of $2,068,418.39 | 51st of 433 |
| Rep. Rick Crawford | $45,500 | 3 | 5 | Sep 11, 2025 to Oct 5, 2026 | $10,500, 0.92% of $1,135,655.28 | 23rd of 433 |

- Mast: $57,000 from seven people who gave Anthropic as employer or occupation, in 10 contributions to committees of his own: $5,000 on Oct 6, 2025 and $52,000 on Apr 29 to May 11, 2026. $17,000 of it went to Mast Victory Committee, a joint fundraising committee; by the reports of the committees it pays, $9,000 of that reached his campaign, $5,000 his leadership PAC, Valor PAC, and $3,000 neither (the joint committee also paid the party's House committee). On 4 of the lines (two people's) the company's name is in the occupation field and the job in the employer field. Their own money, not the company's. For scale, the $49,000 his campaign committee itself reported is 0.96% of the $5,097,731.89 it reported raising from Jan 1, 2025 to Oct 14, 2026.
- Moolenaar: $31,750 from six people who gave Anthropic as employer or occupation, in 7 contributions to committees of his own: $4,000 on Sep 29, 2025, $3,000 on Apr 29, 2026, $21,000 on May 16–20, 2026 and $3,750 on Oct 6–14, 2026. Their own money, not the company's. For scale, the $31,750 his campaign committee itself reported is 1.53% of the $2,068,418.39 it reported raising from Jan 1, 2025 to Oct 14, 2026.
- Crawford: $45,500 from three people who gave Anthropic as employer or occupation, in 5 contributions to committees of his own: $7,000 on Sep 11, 2025, $3,500 on Jul 22, 2026 and $35,000 on Oct 5, 2026. $35,000 of it went to Crawford Victory Committee, a joint fundraising committee, on Oct 5, 2026; its reports through Oct 14, 2026 show no transfer out since, so none of it had reached his campaign by then (its next report is public Dec 4, 2026). On 1 line the name is misspelt "ANTRHOPIC". Their own money, not the company's. For scale, the $10,500 his campaign committee itself reported is 0.92% of the $1,135,655.28 it reported raising from Jan 1, 2025 to Oct 14, 2026.

These gifts are common. 212 of the 533 serving members of Congress have
received a gift from someone who gave Anthropic as employer or occupation ($7.1M in
1,316 lines; 125 Democrats, 85 Republicans, 2 independents), counted by the same rule.

**Lobbyists' own gifts.** Each is reported by the lobbyist, or by the firm for its PAC. The reports do not show whether a
client asked for it. In brackets: the part given by lobbyists listed for that client in the quarter of the gift.

| Firms then registered to lobby for | Rep. Brian Mast | Rep. John Moolenaar | Rep. Rick Crawford | All three |
|---|---|---|---|---|
| Anthropic | $0 ($0) | $0 ($0) | $6,000 ($3,500) | $6,000 |
| groups Open Philanthropy has funded | $4,500 ($0) | $1,500 ($500) | $0 ($0) | $6,000 |

- Crawford, Anthropic's firms: $6,000 in two gifts, Apr 15–30, 2026, reported by lobbyists, or the PAC, of firms then registered to lobby for Anthropic. Navigators Global (registered for Anthropic since Feb 2026): $3,500 from a lobbyist listed there for Anthropic, on Apr 15, 2026, to Rural America Counts PAC, his leadership PAC, with him named as honoree. Ballard Partners (registered for Anthropic since Mar 2026): $2,500 from a lobbyist not listed for Anthropic at the time, on Apr 30, 2026. Each is reported as a contribution; the reports do not show whether a client asked for it.
- Mast, firms of groups in the key: $4,500 in three gifts, Feb 16, 2024 to Sep 24, 2025, reported by lobbyists, or the PAC, of firms then registered to lobby for one of these groups. Dentons (registered for the Future of Life Institute since Aug 2023): $1,000 that a lobbyist there lists in a contribution report under another contributor's name (not the lobbyist's own money), on Feb 16, 2024; $2,500 from the firm's own PAC, on Sep 24, 2025. Kyle House Group (registered for Open Philanthropy Action Fund since Mar 2023): $1,000 from a lobbyist not listed for Open Philanthropy Action Fund at the time, on Sep 25, 2024. Each is reported as a contribution; the reports do not show whether a client asked for it.
- Moolenaar, firms of groups in the key: $1,500 in two gifts, Jun 28, 2024 to Mar 3, 2026, reported by lobbyists, or the PAC, of firms then registered to lobby for one of these groups. Navigators Global (registered for Americans for Responsible Innovation (ARI) from Feb 2024 to Sep 2024): $500 from a lobbyist listed there for Americans for Responsible Innovation (ARI), on Jun 28, 2024. Dentons (registered for the Future of Life Institute since Aug 2023): $1,000 from the firm's own PAC, on Mar 3, 2026. Each is reported as a contribution; the reports do not show whether a client asked for it.

**Trade groups' PACs.** Of three trade groups whose member lists were read, none lists Anthropic and not Nvidia. TechNet lists both (107 members); its PAC gave none of the three anything (its reports through Nov 23, 2026).

**AnthroPAC.** Anthropic's political committee has paid committees of 81 of the
533 serving members ($195,750, its reports through Oct 14, 2026); among the three,
Mast ($2,500, Jul 7, 2026) and Crawford ($1,000, Jul 7, 2026), and nothing to
Moolenaar.

**Lobbying on their bills.**

- Mast: H.R. 6875, the AI OVERWATCH Act, which he sponsors (introduced Dec 18, 2025), is named by its number in 8 lobbying reports filed for Anthropic (3 its own, 5 by its firms), 2026 Q1 to 2026 Q3, and in 6 filed for Nvidia. Its official title: "To require the Under Secretary of Commerce for Industry and Security to require a license for the export, reexport, or in-country transfer of certain integrated circuits, and for other purposes." A report names a bill; it does not say which office was contacted or what was asked.
- Moolenaar: H.R. 5885, the GAIN AI Act, which he sponsors (introduced Oct 31, 2025), is named in 4 lobbying reports filed for Anthropic, 2025 Q3 to 2025 Q4. One gives its number; one gives only the number of its Senate companion, S. 3150; one gives Senate amendment 3505 to the defense authorization bill for fiscal 2026, whose text carries the act's name, with that name; and one gives the act's name alone. Of 3 filed for Nvidia, one gives its number and two the amendment's number alone. Sen. Banks submitted the amendment on Aug 1, 2025. Its official title: "To require entities seeking a license to export advanced artificial intelligence chips to countries of concern to certify that United States persons have priority in acquiring those chips." A report names a bill; it does not say which office was contacted or what was asked. Reports filed for Anthropic also name bills he cosponsors: H.R. 6875, the AI OVERWATCH Act (8); H.R. 3447, the Chip Security Act (5, 2 of them by its Senate number S. 1705 only); H.R. 8170, the MATCH Act (5); H.R. 9340, the Ratepayer Protection Act (1). 12 reports filed for Anthropic name at least one bill of his, sponsored or cosponsored, against 12 filed for Nvidia (H.R. 5885, the GAIN AI Act (3); H.R. 6875, the AI OVERWATCH Act (6); H.R. 3447, the Chip Security Act (11); H.R. 2683, the Remote Access Security Act (5)).
- Crawford: He sponsors no bill that a report names by its number. Reports filed for Anthropic name four chip-export bills he cosponsors: H.R. 6875, the AI OVERWATCH Act (original cosponsor, Dec 18, 2025; 8); H.R. 3447, the Chip Security Act (original cosponsor, May 15, 2025; 5); H.R. 5885, the GAIN AI Act (cosponsor since Nov 18, 2025; 4); H.R. 8170, the MATCH Act (cosponsor since Apr 21, 2026; 5). 12 reports name at least one of them (9 by a House bill's number), and none names all four; 12 filed for Nvidia do. Anthropic's own report for 2026 Q2 names S. 4615, the Senate's intelligence authorization bill for fiscal 2027, before his House bill of that title, H.R. 9624, was introduced on Jul 9, 2026.

**The ads as they ran.**

- Mast: Google's political-ads report lists a 30-second video by Public First Action shown from Aug 19 to Sep 2, 2026, aimed at 38 Florida zip codes, which are the 38 zip-code areas the Census Bureau's table relates to his district (FL-21); eleven of them also reach into another district. Google gives 800,000 to 900,000 showings and $20,000 to $25,000 spent. On screen: "Congressman Brian Mast backing legislation to put export controls on advanced chips" and "Call Congressman Brian Mast. Tell him to keep fighting to keep advanced chips from going to our enemies." The voice-over, in two machine transcriptions of the saved video: "But in the wrong hands, our achievements become a weapon for China, for Russia, or worse. Congressman Brian Mast won't let that happen. He's backing legislation to put export controls on the advanced chips that power AI"; it ends by asking viewers to call him and tell him to "keep fighting to keep advanced chips out of the wrong hands" (the two transcriptions differ on single words there). Public First Action also bought broadcast TV time in his district's market, which Google's report does not cover: the political files of 5 stations hold its orders for 6 thirty-second spots, $7,325, to run Aug 19 to Sep 1, 2026; the invoices filed there show 5 of them aired, $5,725, Aug 23 to Aug 30. WPBF's issue-ad form filed for the group and WPTV-TV's own disclosure form name him (US House, FL-21); the group's own forms mark the federal-candidate block N/A and give the issue as artificial intelligence.
- Moolenaar: Google's political-ads report lists a 30-second video by Public First Action shown from Aug 5 to Aug 25, 2026, aimed at his district (MI-2). Google gives 900,000 to 1,000,000 showings and $25,000 to $30,000 spent. On screen: "Congressman John Moolenaar backing legislation to put export controls on advanced chips" and "Call Congressman John Moolenaar. Tell him to keep fighting to keep advanced chips from going to our enemies." The voice-over, in two machine transcriptions of the saved video: "But in the wrong hands, our achievements become a weapon for China, for Russia, or worse. Congressman John Moolenaar won't let that happen. He's backing legislation to put export controls on the advanced chips that power AI"; it ends by asking viewers to call him and tell him to "keep fighting to keep advanced chips out of the wrong hands" (the two transcriptions differ on single words there, and both misspell his name). Public First Action also bought broadcast TV time in his district's market, which Google's report does not cover: the political files of 5 stations hold its orders for 5 thirty-second spots, $8,410, to run Aug 5 to Aug 18, 2026; the invoices filed there show 1 of them aired, $1,250, on Aug 16. WXMI's own disclosure form names him (US House); the group's own forms mark the federal-candidate block N/A and give the issue as artificial intelligence.
- Crawford: An ad by Public First Action naming him: Google's report lists two entries by the group aimed at Arkansas (statewide, Jul 11 to 25, 2026), and both name Sen. Tom Cotton; the political files of the 13 TV stations of the Jonesboro and Memphis markets hold no folder of the group; its Arkansas TV buy (567 spots, $379,985 ordered at Little Rock stations) names Cotton on every form; the FEC holds no outside spending naming him by the group; and he is not on its announcement of Jul 17, 2026.

The frames are in [`sources/ads/`](sources/ads/) and [`research/nv13_frames/`](research/nv13_frames/); the station files
and Google's report are in [`data/ads_key/raw/`](data/ads_key/raw/). Public First Action's announcement of Jul 17, 2026 of ads
"highlighting the strong records of 12 Republican members of Congress" lists 11 House Republicans; Mast and
Moolenaar are among them, Crawford is not.

**Who funds the group that ran them.** Anthropic is the only donor named in any record or report found. On Jun 30, 2026 the group said it had raised more than $80 million; a spokesperson told Reuters on Aug 27 that it had raised $100 million, from "a broad coalition of donors", and told Mission Local on Oct 14 that Anthropic's $40 million is "half of its total fundraising". The FEC lists one filing by the group, a notice of spending on an ad in Mar 2026: it reports $0 in donations and names no donor. No IRS record of the group was found. Anthropic's chief executive, Dario Amodei, gave $1,000,000 of his own on May 4, 2026 to Public First, a super PAC: a separate committee, to which the group itself gave $1,000,000 on Feb 24, 2026. Five other people who gave Anthropic as employer gave that committee $2,154,900 in Jun 2026. None of this identifies a donor to the group, and the ads shown in the panels are the group's.

**In person.**

- Mast: On Mar 11, 2025 he hosted a closed full-committee roundtable with Anthropic's chief executive, Dario Amodei, "to discuss DeepSeek, export controls and the AI arms race", the House Majority Leader's weekly recap says. It was closed: no record of what was said was found.
- Moolenaar: Jack Clark, then Anthropic's co-founder and head of policy, testified to the Select Committee on the CCP on Jun 25, 2025, at its hearing "Algorithms and Authoritarians: Why U.S. AI Must Lead"; the transcript shows Moolenaar presiding. Clark's written statement says "we have a few recommendations"; the first: "the U.S. government should control the proliferation of powerful AI systems by maintaining and strengthening export controls of advanced semiconductors to China" and thanks the committee for its "ongoing work to prevent China from obtaining advanced semiconductor chips". At the hearing Moolenaar put a question to Clark on the "need to both control the exports of chips" and promote American AI abroad; the committee published Clark's written answers to its questions on Sep 18, 2025.
- Crawford: Ben Buchanan, listed as "Dmitri Alperovitch Assistant Professor, Johns Hopkins School of Advanced International Studies", testified at his committee's open hearing "25 Years After 9/11: Confronting the Next Generation of Threats" on Jul 21, 2026; his written statement describes him as "an outside advisor to AI and cybersecurity companies, such as Anthropic". He is not listed with Anthropic, and the statement does not say what the advice is.

**Public support for the bills.**

- Mast's bill: His committee's release introducing the bill (Dec 19, 2025) lists Americans for Responsible Innovation among the "Industry Groups supporting the legislation" and quotes its president, Brad Carson. Its release of Jan 21, 2026 says the bill "has received broad support from industry groups including the Foundation for Defense of Democracies Action, American Compass, Americans for Responsible Innovation, the American Security Fund and Exiger."
- Moolenaar's bill: TechSpot reported on Sep 4, 2025: "Americans for Responsible Innovation calls the GAIN AI Act a "major win" for US economic competitiveness and national security." That was the proposal then in the Senate's defence bill; Moolenaar introduced the House bill of the same name on Oct 31, 2025.
- Both: ARI's president, Brad Carson, wrote on Aug 7, 2025 to Sen. Tim Scott, Mast and Moolenaar: "I write to urge your committees to convene a hearing to investigate the large-scale smuggling of advanced AI chips into the People's Republic of China in violation of U.S. export controls, and to examine whether Nvidia took sufficient measures to prevent or report this activity." (the letter as ARI published it)

**Groups Open Philanthropy, or its related foundation, has funded.** ARI's PAC gave to all three (to Moolenaar through a
joint fundraising committee); its PACs gave to 117 candidates in all ($284,500, Feb 2025 to
Oct 14, 2026). The panels give, for Mast, a Horizon fellow with his committee (CT08), six witnesses from groups in the key
(CT09), a former aide who lobbies for Open Philanthropy Action Fund (CT10) and reports for two such groups naming his State
Department bill (CT67); for Moolenaar, a Horizon fellow (CT29), an Institute for Progress fellow paid as his committee's
senior adviser (CT30), two former committee staff now at such groups (CT31, CT32), reports filed for the Center for AI
Safety Action Fund naming his bills (CT70) and his committee's repost of ARI's call to pass his GAIN AI Act (CT80). Each is worded in `research/nv13_ties.csv` and sourced in `research/evidence.tsv`.

**Said in public.**

- Mast's committee: On the day his committee approved the bill, its release quoted him: "Companies like Nvidia are requesting to sell millions of advanced AI chips, which are the cutting edge of warfare, to Chinese military companies like Alibaba and Tencent."
- On Mast's bill: On Jan 15, 2026 an account on X wrote that the bill "is being orchestrated by a several notable Never Trumpers and Obama/Biden former staffers" and, in another sentence, that Anthropic's chief executive "has donated massive amounts of money to Democrats and has been hiring many Biden staffers to push this issue". The White House's AI adviser, David Sacks, quoted it with the one word "Correct" on Jan 16, 2026 (UTC). The Register reported on Jan 21 that he had "endorsed a post that speculated that the bill had been orchestrated by "never Trumpers" with financial support from Anthropic CEO Dario Amodei"; the post does not say Amodei paid for the bill. No record here tests either claim.
- Anthropic on Mast's bill: Axios reported on Sep 8, 2026, of his AI OVERWATCH Act, the Chip Security Act and the MATCH Act: "Anthropic supports all three bills and is ending its membership in ITI over the group's efforts to block them from passing." Anthropic's head of policy posted on Nov 22, 2026: "We’ve long championed the AI OVERWATCH Act, the MATCH Act, and the Chip Security Act, and we urge Congress to swiftly pass them."
- Moolenaar: At his committee's hearing of Apr 16, 2026 ("China’s Campaign to Steal America’s AI Edge"), raising Chinese labs' "distillation attacks" on American models in his opening statement, he said: "Anthropic, OpenAI, and Google have all verified that this is happening." At its hearing of Jun 25, 2026 ("China’s Economic Espionage and Subnational Influence in the United States"): "This week, news broke that Alibaba targeted Anthropic with a distillation attack to steal Anthropic's intellectual property." His committee's account on X posted five times on reports by Anthropic, Nov 17, 2025 to Apr 15, 2026.

**Looked for and not found.** For each of the three chairmen, the panels record: A post from his own accounts on X since Jan 2025 with any of the evidence set's eleven words (among them Anthropic, Open Philanthropy, Public First, Horizon Institute and Amodei), or Claude, Jack Clark, ARI or Brad Carson: X's own full-archive search, run Nov 30, 2026 with its responses saved, finds none among the 4,279 posts of the three chairmen's five accounts; the same words find 11 posts by three other members. Nor does any floor passage of his in the 132 Congressional Record sections read name Anthropic, Claude or Amodei.

## Who is who: how each group connects to Anthropic

Each line rests on the rows named in `research/nv13_key.csv`; their sources are in `research/evidence.tsv`.

| | |
|---|---|
| Anthropic | An AI company. It says it supports "smart export controls on AI chips". |
| Its employees | A gift from an employee is that person's own money. The FEC record shows the employer, and the occupation, the donor wrote down. |
| AnthroPAC | Anthropic's own political committee (FEC id C00946111). Its reports through Oct 14, 2026 show contributions to committees of 81 serving members. |
| Its lobbyists | Anthropic and the firms it hires report each quarter which bills they lobbied on. |
| Jack Clark | Listed as Anthropic's co-founder and head of policy on his testimony of Jun 2025. |
| Public First Action | An advocacy group. Anthropic gave it $40 million in 2026 and says the money cannot be used to influence any candidate's election. |
| &nbsp; | It was founded by two former members of Congress, Brad Carson and Chris Stewart. Carson is also the president of Americans for Responsible Innovation (ARI), by ARI's tax return for 2024, and the group's own FEC filing lists him as its president. |
| &nbsp; | Anthropic is the only donor named in any record or report found. On Jun 30, 2026 the group said it had raised more than $80 million; a spokesperson told Reuters on Aug 27 that it had raised $100 million, from "a broad coalition of donors", and told Mission Local on Oct 14 that Anthropic's $40 million is "half of its total fundraising". The FEC lists one filing by the group, a notice of spending on an ad in Mar 2026: it reports $0 in donations and names no donor. No IRS record of the group was found. |
| &nbsp; | Anthropic's chief executive, Dario Amodei, gave $1,000,000 of his own on May 4, 2026 to Public First, a super PAC: a separate committee, to which the group itself gave $1,000,000 on Feb 24, 2026. Five other people who gave Anthropic as employer gave that committee $2,154,900 in Jun 2026. None of this identifies a donor to the group, and the ads shown in the panels are the group's. |
| Open Philanthropy | A grant-maker, renamed Coefficient Giving in Nov 2025. It is a separate organisation from Anthropic, with its own tax return. These records link the two: |
| &nbsp; | Dustin Moskovitz, listed as a director on its 2024 tax return, took part in Anthropic's Series A funding round in 2021. The records do not show what he holds now. |
| &nbsp; | Luke Muehlhauser, who leads its grantmaking on "AI governance and international policy", sat on Anthropic's board until May 2024. |
| &nbsp; | Holden Karnofsky, its chief executive and then co-chief executive until 2023, joined Anthropic's staff in Jan 2025; its 2024 tax return, filed Nov 16, 2025, still lists him as a director. Fortune describes him as the husband of Anthropic's president, Daniela Amodei. |
| Americans for Responsible Innovation (ARI) | An advocacy group with its own PAC. $3.4M in awards, 2024–25. Open Philanthropy Action Fund reports paying it $2,948,728 in 2024. The funder's index also lists $3.0M (Aug 2024) to its sister group, the Center for Responsible Innovation, which shares its president and address. |
| Horizon Institute for Public Service | Places fellows in congressional offices and committees. Good Ventures Foundation, which Open Philanthropy's tax return lists as a related organisation, reported paying it $11.8M in its fiscal year ending Jun 2023, and nothing in the next; Open Philanthropy Action Fund reported $100,000 in 2022. The funder's index lists no award to it. |
| Institute for Progress | $21.5M in awards, 2021–26: $1,615,000 in 2021, $9,341,660 in 2023 and $10,500,000 in 2026. |
| Center for AI Safety | $12.5M in awards, 2022–23, the last of them a $1.9M exit grant in Oct 2023. |
| Center for a New American Security (CNAS) | $14.6M in awards, 2017–25. Its chief executive, Richard Fontaine, was announced in Jun 2025 as a member of Anthropic's Long-Term Benefit Trust; Anthropic's prospectus of Nov 19, 2026 says he has been a trustee since April 2025, that the trust has five seats, one of them vacant, and that it "generally has the authority to elect and remove" directors "who together will constitute a majority" of the board. Set majorities of the stockholders can change its terms without the trustees' votes. |
| Carnegie Endowment for International Peace | $8.4M in awards, 2015–26, for several subjects: the index files four of the eight under its focus area "Navigating Transformative AI" (2022, 2025, 2025 and 2026). The largest, $5,975,000 in 2026, is titled "Research and Programming Support", a title that names no subject; the index posted it on Sep 17, 2026. |
| Foundation for American Innovation | $3.7M in awards, 2023–26: $976,000 for AI policy (the 2024 award is an exit grant) and $2.7M in 2026 for energy permitting. |
| Open Philanthropy Action Fund | Listed as a related organisation on Open Philanthropy's 2024 tax return; both 2024 returns list the same president. It hires lobbying firms. |
| Future of Life Institute | $1.9M in awards, 2015–20. |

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

| Record | Rep. Brian Mast | Rep. John Moolenaar | Rep. Rick Crawford |
|---|---|---|---|
| Its employees' own gifts | $0 | $0 | $0 |
| Nvidia's PAC | $0 | $0 | $0 |
| Its lobbying reports naming a bill of his | 6 | 12 | 12 |
| Gifts from lobbyists and PACs of its firms | $13,625 | $2,875 | $1,000 |
| PACs of trade groups that list it and not Anthropic | $4,500 | – | – |
| Huang at a meeting of his committee | reported, May 2025 | – | – |
| A political ad by Nvidia (Google, TV stations) | none found | none found | none found |

- **Lobbyists and PACs at firms registered to lobby for Nvidia:** $17,500 to the three (Mast
  $13,625, Moolenaar $2,875, Crawford $1,000), against
  $6,000 from lobbyists at Anthropic's firms; $10,125 of Mast's is dated Nov 17 to
  Dec 31, 2025.
- **Lobbying:** Mast: 6 lobbying reports filed for Nvidia name his H.R. 6875 by its number (Anthropic's: 8). Nvidia's firm The Nickles Group also named the ENFORCE Act of the 118th Congress (H.R. 8315), which he cosponsored, in its reports for 2024 Q2 and Q3. Moolenaar: 3 lobbying reports filed for Nvidia name his H.R. 5885, the GAIN AI Act: one by its number and two as Senate amendment 3505 (Anthropic's: 4). 12 name at least one bill of his: H.R. 6875, the AI OVERWATCH Act (6); H.R. 3447, the Chip Security Act (11); H.R. 2683, the Remote Access Security Act (5); H.R. 5885, the GAIN AI Act (3). Nvidia's firm The Nickles Group also named the ENFORCE Act of the 118th Congress (H.R. 8315), of which he was an original cosponsor, in its reports for 2024 Q2 and Q3.
- **In person:** Fortune reported on May 2, 2025 that Huang "addressed the upcoming rules in a recent meeting with the House Foreign Affairs Committee", which Mast chairs; Reuters called it a closed-door meeting "between Nvidia executives and the U.S. House of Representatives Foreign Affairs Committee". The House Committee Repository has no event for it, and its date is not given. Zachary Marshall, listed by Brownstein Hyatt Farber Schreck as a lobbyist for Nvidia in its report for the first quarter of 2026, gives "Intern, House Foreign Affairs Committee" as a past post. The report does not date it.
- **Posts:** Mast: On Nvidia, Huang and chips, his own accounts on X posted 14 times since Jan 2025 (11 naming Nvidia or Huang) and reposted 1 time (1 of them his committee's posts); his committee's account, @HouseForeignGOP, posted 56 times and reposted 8 times (X's own search, run Nov 30, 2026).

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
   number of House members with more (433 serving on the House Clerk's list of Nov 3, 2026). The share is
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
