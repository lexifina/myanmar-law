# Myanmar: law history in git

<picture>
<source media="(prefers-color-scheme: dark)" srcset="data/effort-dark.svg">
<img alt="Myanmar law in this repository: what it holds, changes by the year they took effect, completeness against the official sources, and the correctness of what is held" src="data/effort-light.svg" width="880">
</picture>

The law of Myanmar as a git history: one file per section (and per schedule, chapter, Part or Division heading), one commit per version on the day it took effect, and the act that made each change as the commit's author. `git blame` names the source behind every line; `git log` lists every change to a section; picking a date gives the text in force that day.

Part of [lexifina/global-law](https://github.com/lexifina/global-law), one git history for every country's law: this is Myanmar's national law, which global-law reads at `myanmar/national/acts/`.

**What is in it now:** the Constitution of 2008; 1271 acts and laws, from the India Acts still in force (among them the Penal Code, the Code of Criminal Procedure and the Contract Act) through Burma Acts, Union laws and laws since 1988 (among them the Companies Law 2017, the Farmland Law and labour and investment laws); and 92 rules, regulations and notifications. [`STRUCTURE.md`](STRUCTURE.md) gives the layout; every commit names its source.

Each act is a folder with one file per provision (`constitution/section-001.md` is section 1 of the Constitution; `acts/1860/india-act-045-penal-code/section-302.md` is section 302 of the Penal Code, punishment for murder). Each folder's `README.md` lists its provisions and names its source.

The text is in English, as the sources print it, and in Burmese, the authoritative language, for 196 laws (in each act's `my/` folder: the Pyidaungsu Hluttaw's own PDFs, read by glyph id because their text layers map glyphs to the wrong characters; see STRUCTURE.md). The Constitution is the official English version printed by the Ministry of Information in September 2008. Burmese PDFs in legacy fonts (Zawgyi, Win Innwa) are still held. Laws made after February 2021 are labelled by the authority that issued them, as published.

## Questions as git commands

| Question | Command |
| --- | --- |
| Every change to section 1 of the Constitution | `git log -p --word-diff -- constitution/section-001.md` |
| Which source wrote each line of section 1? | `git blame constitution/section-001.md` |
| Every version of the Constitution, with the day each took effect | `git log --format="%h %(trailers:key=In-force,valueonly,separator=) %an" -- constitution ':!*/README.md'` |
| Section 1 as in force on 1 January 2026 | `python tools/on.py 2026-01-01 constitution section-001` |

**Outside git**, we also host this record publicly, for free:

- **[Ask Claude about Myanmar law](https://global-law.lexifina.com/v1/try_claude?country=myanmar)**: opens Claude with a first question ready.
- **[Ask ChatGPT](https://global-law.lexifina.com/v1/try_chatgpt?country=myanmar)**: the same question in ChatGPT.
- **[Search Myanmar law on our site](https://lexifina.com/law?country=myanmar&q=citizen)**: a search for "citizen", with each provision's text and its versions, no account needed.
- **[Developer REST API](https://global-law.lexifina.com/v1/search_law?query=citizen&jurisdiction=myanmar)**: the same search as JSON, with no key. See the [documentation here](https://lexifina.com/api/global-law).

Both assistants read the record through the free Global law connector (MCP, `https://global-law.lexifina.com/mcp`); the first time, the chat gives you the link that adds it. Ask in English.

**Host it yourself easily.** All it takes is git and Python, and the tools run on your machine:

```sh
git clone --depth 1 https://github.com/lexifina/global-law && cd global-law
python3 tools/countries.py add myanmar/national/acts
python3 tools/law.py show 2026-01-01 myanmar/national/acts/constitution/section-001.md
```

Opened in Claude Code, Cursor, VS Code or Codex, the clone also starts a local MCP server with the same tools ([MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md)).

## Dates

Each commit is dated at noon, Asia/Yangon, on the day the version took effect, and carries it in its `In-force:` trailer:

- the Constitution, 31 January 2011, the day the first session of the Pyidaungsu Hluttaw convened, which section 441 makes its day of operation (it was adopted by referendum on 29 May 2008);
- the Companies Law, 1 August 2018, its commencement under President Notification 48/2018 (it was signed on 6 December 2017);
- the Penal Code and the Contract Act, whose texts give no such day: the Penal Code from its last amendment shown, 25 March 2019 (Law No. 10/2019), and the Contract Act from the day its PDF was made, 4 June 2018 (the Act came into force on 1 September 1872).

The Companies Law and the other laws taken as enacted are credited to the law that made them (for example `Pyidaungsu Hluttaw Law No. 29/2017`). A consolidated text (the Penal Code, the Code of Criminal Procedure and others "as amended to" a date) is dated by the last amendment it shows and credited to the publisher of the text; the `In-force-basis:` trailer says which rule gave the day.

## How it is checked

- `tools/check_repo.py` reads every version back from git on the day it took effect, and on the day before, and compares it file by file with the corpus it was built from; it also checks that every commit's trailers parse, that `main` has no merge commits and that no commit date goes backwards or lies in the future.
- The text is read from each PDF's text layer (no OCR) by a deterministic parser; `tools/build.py` writes the history from the corpus, and the same corpus always gives the same commit hashes.
- [`REPRODUCE.md`](REPRODUCE.md) gives the corpus and builder hashes and every decision made by hand; its Checks section reads "Not yet run for this build".
- [vulnerabilities/](vulnerabilities/): possible drafting mistakes in this law, found by global-law's detectors and checked by hand. Not run yet.

## What it does not show

- **Most earlier versions.** Most acts have one version: the text as enacted or as last consolidated. The suspension of parts of the Constitution in February 2021 and later proclamations are not here.
- **All of the law.** Laws whose texts are only scans, only in legacy-font Burmese, or have no reliable date are held back (listed in `REPRODUCE.md`); there is no case law.
- **The Myanmar text**, which section 452 makes the basis of the Constitution's interpretation.
- **Texts from their publisher.** The Myanmar Law Information System (mlis.gov.mm) and the Union Attorney General's Office do not answer from our network, so most texts are copies held by WIPO Lex, the Myanmar Law Library, FAOLEX and other libraries, marked `Source-status: secondary copy` in each commit; the Burmese texts of the Pyidaungsu Hluttaw's laws come from the Hluttaw itself.
- **Drawings.** The State Flag and State Seal in sections 437 and 438 are not included.

## Sources

| Source | Kind | Past versions | Notes |
| --- | --- | --- | --- |
| [Online Burma/Myanmar Library](https://www.burmalibrary.org/en/constitution-of-the-republic-of-the-union-of-myanmar-2008-english) | Constitution (2008), official English version, Ministry of Information printing | no | A copy held by the library |
| [UNODC SHERLOC](https://sherloc.unodc.org/cld/uploads/res/document/mmr/1861/myanmar_penal_code_html/The_Penal_Code_incorporating_amendments_to_25_March_2019.pdf) | Penal Code, Myanmar Law Information System text amended to 25 March 2019 | no | A copy of the official text; marginal notes follow the section number |
| [Myanmar Law Library](https://www.myanmar-law-library.org/IMG/pdf/the_contract_act.pdf) | Contract Act, Burma Code text | no | Sections 76 to 123 and 239 to 266 shown as repealed |
| [Directorate of Investment and Company Administration](https://www.myco.dica.gov.mm/documentation/mm/MCL.en-US.pdf) | Myanmar Companies Law, official English text | no | The Law as signed; later amendments are not recorded |
| [WIPO Lex](https://www.wipo.int/wipolex/en/members/profile/MM) | Myanmar Law Information System texts: Code of Criminal Procedure, investment, IP, media and other laws | some | Copies of the official texts; some PDFs carry the publisher's OCR layer |
| [Myanmar Law Library](https://www.myanmar-law-library.org/law-library/laws-and-regulations/) | India and Burma Acts, Union of Burma Acts and laws since 1988 | some | CC BY-SA 4.0; texts carry their amendment and repeal dates |
| [FAOLEX](https://faolex.fao.org) | Land, farmland, forest, fisheries, environment, water and other laws and rules | no | FAO; non-commercial reuse with acknowledgement |
| [Pyidaungsu Hluttaw](https://pyidaungsu.hluttaw.mm/governance/laws/third) | Pyidaungsu Hluttaw laws 2011 to 2020 and 2026, Burmese text as enacted | yes | State legal texts; read by glyph id (see STRUCTURE.md) |

## Licence

See [`LICENSE`](LICENSE). The texts are state legal texts, and no licence is stated for them by the issuing authorities; files derived from the Myanmar Law Library are shared under CC BY-SA 4.0, as it requires. Lexifina's arrangement, tables, commit messages and tools are dedicated to the public domain under CC0 1.0.

No AI model wrote, translated or corrected legal text; the scripts were written by an AI model (see [`REPRODUCE.md`](REPRODUCE.md)).

## Visualisations

- [visualisations/](visualisations/): charts drawn from this repository. Not drawn yet.

## More

From [lexifina/global-law](https://github.com/lexifina/global-law):

- [FEATURES.md](https://github.com/lexifina/global-law/blob/main/FEATURES.md): every feature, and what every corpus must support (`git blame`, `law.py`, the MCP tools)
- [FAQ.md](https://github.com/lexifina/global-law/blob/main/FAQ.md): questions and answers · [CONTRIBUTING.md](https://github.com/lexifina/global-law/blob/main/CONTRIBUTING.md): proposing changes · [MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md): the MCP server · [REPRODUCE.md](https://github.com/lexifina/global-law/blob/main/REPRODUCE.md): how it was built · [CHANGELOG.md](https://github.com/lexifina/global-law/blob/main/CHANGELOG.md)
- [FRESHNESS.md](https://github.com/lexifina/global-law/blob/main/FRESHNESS.md): how current each corpus is · [Monitoring](https://github.com/lexifina/global-law/tree/main/monitoring): whether updates are running · [WATCHING.md](https://github.com/lexifina/global-law/blob/main/WATCHING.md): how each official source is watched for changes
- [performance/](https://github.com/lexifina/global-law/tree/main/performance): how fast the tools are, measured
- [visualisations/](https://github.com/lexifina/global-law/tree/main/visualisations): charts and bridges across the world's law
- [Vulnerabilities](https://github.com/lexifina/global-law/tree/main/vulnerabilities): mistakes in legislation as published
