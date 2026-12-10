# ပြည်ထောင်စုသမ္မတမြန်မာနိုင်ငံတော် ဖွဲ့စည်းပုံအခြေခံဥပဒေ (၂၀၀၈ ခုနှစ်) — Burmese text

The Constitution of the Republic of the Union of Myanmar (2008) in Burmese, the language of its official text:
the preamble (`preamble.md`), sections 1-457 (`section-NNN.md`) and Schedules 1-5 (`schedule-N.md`), named like
the English files in `constitution/`. Chapter and section headings are not part of the files, as in the English.

Version: as amended to 26 March 2020, the text in force on 2026-12-10.

| In force | Instrument | Provisions |
| --- | --- | --- |
| 2011-01-31 | The Constitution, as enacted (in operation from the first sitting of the Pyidaungsu Hluttaw, s. 441) | all |
| 2015-07-22 | Pyidaungsu Hluttaw Law No. 45/2015 (s. 436(b)), [record](https://pyidaungsu.hluttaw.mm/law-details/laws/338) | Schedule 2 items 1-8, Schedule 5 items 20-39 added |
| 2020-03-26 | Pyidaungsu Hluttaw Law No. 3/2020 (s. 436(b)), [record](https://pyidaungsu.hluttaw.mm/law-details/laws/21) | s. 262(a)(1) and s. 344 replaced |

No later amendment: the Pyidaungsu Hluttaw's list of laws (first, second and third Hluttaw, to 2026) has no other
law amending the Constitution, and none was made during the state of emergency (February 2021 to July 2025).

## Source

- Text as enacted: the official Burmese and English edition printed by the Printing and Publishing Enterprise,
  Ministry of Information, September 2008, as published by the Pyidaungsu Hluttaw: <https://data.pyidaungsu.hluttaw.mm/uploads/pdf/constitution-2008.pdf>
  (retrieved 2026-12-10; sha256 `ba80d283d37a4ec0b999606a3dc8a5047a53846e5b82cdd36c39bfadbce6bc89`). Its Burmese is set in the Win Innwa font encoding and was
  converted to Unicode by a fixed table (`tools/constitution/append.py`); nothing else is corrected.
- Amendments: the Burmese text of the two amending laws as held in `acts/2015/045-.../my/` and `acts/2020/003-.../my/`
  (read from the Pyidaungsu Hluttaw's PDFs).
- Check: 383 of 457 sections are identical, whitespace aside, to the Government's consolidated Burmese
  text (amended to 22.07.2015 and 26.03.2020) as carried by WIPO Lex (<https://www.wipo.int/wipolex/en/legislation/details/20215>); the others differ by typing
  slips in that copy, by punctuation, or by headings it runs into the text.

## English (`constitution/`)

The English files are the Ministry of Information's 2008 translation. Their 2015 and 2020 changes come from
reputable unofficial translations: Schedule 2 and Schedule 5 items added in 2015 from the Comparative Constitutions
Project's "Myanmar's Constitution of 2008 with Amendments through 2015" (<https://www.constituteproject.org/constitution/Myanmar_2015>, sha256 `d254c29ee9ad3d12f9af6fb9922f62190d692006267f95f748b8de21afbea018`), and
s. 262(a)(i) from International IDEA's translation of the proposal the Hluttaw approved in March 2020 (<https://constitutionnet.org/sites/default/files/2020-03/Myanmar%202008%20Constitution%20Amendment%20Proposals%20and%20Voting%20Results%20of%20Union%20Parliament_436%20B_Eng.pdf>,
sha256 `73a55541ee4acf99e1a33f594e3ba11692d51057aee503ba4982096351c73a18`). The English of s. 344 is unchanged: the 2020 law replaced only the Burmese word for
"disabled" (မသန်မစွမ်း, now မသန်စွမ်း).

Reproduce: `python -X utf8 tools/constitution/append.py --repo . --dry-run --verify`.
