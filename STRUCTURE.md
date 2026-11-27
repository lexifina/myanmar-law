# Structure

| Folder | What it holds |
| --- | --- |
| `constitution/` | The Constitution of the Republic of the Union of Myanmar (2008) |
| `acts/<year>/india-act-NNN-<slug>/` | An India Act in force in Myanmar, by its year and number, e.g. `acts/1860/india-act-045-penal-code/`, `acts/1898/india-act-005-code-of-criminal-procedure/` |
| `acts/<year>/burma-act-NNN-<slug>/` | A Burma Act (1897 to 1947), e.g. `acts/1927/burma-act-011-water-power-act/` |
| `acts/<year>/NNN-<slug>/` | A law since independence (Union of Burma Acts, Revolutionary Council, Pyithu Hluttaw, SLORC, SPDC, Pyidaungsu Hluttaw and later laws, each labelled by the authority that issued it as published), by year and number, e.g. `acts/2017/029-myanmar-companies-law/` |
| `subsidiary/<year>/NNN-<slug>/` | Rules, regulations, notifications and orders, by year and number, e.g. `subsidiary/2017/035-myanmar-investment-rules/` |
| `regions/<region>/acts/<year>/NNN-<slug>/`, `regions/<region>/subsidiary/...` | Laws and rules of a Region or State Hluttaw (Bago Region, Mon State), Burmese text, by year and number |

Each folder holds one file per section (`section-302.md`; `section-004-a.md` is section 4A; `section-002-to-003.md` is
a range the text prints as one omitted block), per chapter or part heading (`chapter-02.md`, `part-01.md`) and per
schedule (`schedule-1.md`), and a `README.md` naming the source. A Burmese text of an act sits in its folder's `my/`
subfolder (`ပုဒ်မ ၁၂` is `section-012.md`); a law held only in Burmese has a Burmese slug, e.g.
`acts/2014/057-.../my/`. No folder holds more than 1,000 entries.

## Dates

Each version is one commit, dated 12:00 Asia/Yangon on the day it took effect, which its `In-force:` trailer repeats.
`In-force-basis:` says where that day comes from:

- `last-amendment` / `consolidation`: a consolidated text, dated by the last amendment it shows (or the date its publisher
  consolidated it to). It was in force that day at the latest; the commit is credited to the publisher of the text;
- `entry-into-force`: the entry-into-force day the publisher's record gives;
- `enactment`: the day the law was enacted, used only when its own commencement clause does not leave the day to a
  notification (those are held until a day is found);
- `publication`: for an older Act printed from its gazette, the day printed with it (gazette or signing date), when the
  record gives no separate day of commencement;
- `publisher-record` (repeals): the repeal date the publisher's record prints;
- `edition` (with `Date-basis: edition`): a text printed in an undated consolidated edition (The Burma Code, Volume XII,
  1958 edition: the Code of Civil Procedure and the Evidence Act), dated by the edition's date of publication; in force
  that day at the latest.

Before 1970, which git cannot store, a commit is dated 1 January 1970 plus one second per commit, with the real day in
its subject and `In-force:` trailer. No date in this repository is the day we downloaded anything.

## Sources and text

Every commit names its source (`Source:`) and, for a copy held by someone other than the issuing authority,
`Source-status: secondary copy (...)`. `Text-source:` says whether the words are the PDF's own text layer or the
publisher's OCR layer; we run no OCR of our own.

Burmese texts: the Pyidaungsu Hluttaw's PDFs (and many copies of them) are set in Unicode fonts (Pyidaungsu, Myanmar3)
but their ToUnicode maps give many glyphs the wrong character. Those texts are read by glyph id from the fonts embedded
in the PDF (the glyph names, cmap and GSUB substitutions of the font itself) and put back into Unicode storage order:
`Text-source: glyph-id conversion`. A text is used only when at least 98% of its Burmese characters form well-formed
syllables, almost no glyph is left unexplained, and, for the Hluttaw's own PDFs, the decoded title matches the
Hluttaw's Unicode title to at least 98%. The same check applies to the PDFs of the Ministry of Information (often the
state newspaper's page: the law is cut out from its title to its signature block) and of Region and State Hluttaws.
Their number and day come from the decoded text itself. Texts in legacy fonts (Zawgyi, Win Innwa) are still held.
