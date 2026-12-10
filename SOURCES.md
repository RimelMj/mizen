# Sources

Documents used by Mizen (RAG assistant on Tunisian investment regulations).
Raw files are not committed (see `.gitignore`); download them from the URLs
below into `data/raw/` and use the "Local file" names.

All files accessed on 2026-12-09.

| # | Title | Lang | Type | Date of text | Source | Local file | Terms of reuse | Use |
|---|-------|------|------|--------------|--------|------------|----------------|-----|
| 1 | Loi n° 2016-71 du 30 septembre 2016, portant loi de l'investissement (JORT n° 82, 7 oct. 2016, pp. 3083-3089) | FR | Law | 2016-09-30 | https://www.wipo.int/wipolex/fr/legislation/details/20083 (WIPO Lex, file `tn080fr.pdf`) | `loi_2016_71_fr.pdf` | To verify | Ingest |
| 2 | Loi n° 2016-71 portant loi de l'investissement (same text as #1, JORT extract) | FR | Law | 2016-09-30 | TO FILL (original download page) | `loi_2016_71_fr_jort.pdf` | To verify | Skip (duplicate of #1) |
| 3 | قانون عدد 71 لسنة 2016 مؤرخ في 30 سبتمبر 2016 يتعلق بقانون الاستثمار (JORT n° 82, pp. 3379-3384) | AR | Law | 2016-09-30 | https://www.wipo.int/wipolex/ar/legislation/details/20083 (WIPO Lex) | `loi_2016_71_ar.pdf` | To verify | Ingest |
| 4 | Full JORT n° 82 of 7 October 2016, Arabic edition (contains law 2016-71 plus unrelated decisions) | AR | Gazette issue | 2016-10-07 | TO FILL | `jort_82_2016_ar_full.pdf` | To verify | Skip (law already in #3; rest is unrelated) |
| 5 | Investment Law 2016, Law n° 71-2016 dated 30th September 2016 (non-official English translation, Invest in Tunisia) | EN | Translation | 2016-09-30 | https://www.wipo.int/wipolex/en/legislation/details/20083 (file `tn080en.pdf`) | `loi_2016_71_en_unofficial.pdf` | To verify | Ingest as "unofficial translation" only |
| 6 | Loi n° 2017-8 du 14 février 2017, portant refonte du dispositif des avantages fiscaux (JORT n° 15, 21 fév. 2017, pp. 771-784) | FR | Law | 2017-02-14 | https://jibaya.tn/ar/docs/loi-2017-8-portant-refonte-du-dispositif-des-avantages-fiscaux/ | `loi_2017_8_fr.pdf` | To verify | Ingest |
| 7 | قانون عدد 8 لسنة 2017 مؤرخ في 14 فيفري 2017 يتعلق بمراجعة منظومة الامتيازات الجبائية (JORT n° 15, pp. 604-615) | AR | Law | 2017-02-14 | https://jibaya.tn/ar/docs/loi-2017-8-portant-refonte-du-dispositif-des-avantages-fiscaux/ | `loi_2017_8_ar.pdf` | To verify | Ingest |
| 8 | Décret gouvernemental n° 2017-390 du 9 mars 2017, portant création, organisation et modalités de fonctionnement d'une unité de gestion par objectifs pour la réalisation du projet de révision des autorisations de l'exercice des activités économiques et fixant la nomenclature d'activités tunisienne (JORT n° 25, 28 March 2017) | FR | Decree | 2017-03-09 | https://www.finances.gov.tn/sites/default/files/reglementaire_fr/decret_2017_390francais.pdf | `decret_2017_390_fr.pdf` | To verify | Ingest pages 1-4 (FR) |
| 9 | أمر حكومي عدد 390 لسنة 2017 مؤرخ في 9 مارس 2017 | AR | Decree | 2017-03-09 | https://www.cmf.tn/sites/default/files/pdfs/reglementation/textes-reference/dec2017-390_090317_ar.pdf | `decret_2017_390_ar.pdf` | To verify | 1-3 (AR); annex skipped |
| 10 | Guide de l'investisseur, Chapitre 1 « Climat des affaires » (OTE) | FR | Guide (non-binding) | Undated (cites texts up to 2021) | https://ote.nat.tn/wp-content/uploads/2026/05/guide-investre-chapitre-1.pdf | `guide_ote_ch1_fr.pdf` | To verify | Ingest as "guide", not law |

## Notes

- **Binding versions:** for Law 2016-71, the Arabic and French versions
  prevail over any translation (per the WIPO Lex page). The English file is
  an unofficial translation and differs from the official text in places
  (for example, article 29 is truncated), so it must never be cited as the law.
- **Duplicates:** #1 and #2 contain the same French text. Ingest only one so
  the index doesn't return the same article twice.
- **Guide (#10):** informational only, not a legal source. It contains figures
  (minimum wages, utility tariffs) that are likely outdated, and some of its
  tables are images, so they won't be extracted as text. Consider ingesting
  only sections 1.1 to 1.5 (legal framework, company forms, taxation, labor law).
- **Gazette issue (#4):** also contains subscription pages and unrelated
  appointments and competition notices, which would add noise to retrieval.
- **File names:** renamed to ASCII for easier scripting. Original download
  names: `tn080fr.pdf` (#1), `Loi-n_-2016-71-portant-loi-de-linvestissement.pdf`
  (#2), `قانون-عدد-71-لسنة-2016-يتعلق-بقانون-الاستثمار.pdf` (#3), `AAA.pdf` (#4),
  `tn080en.pdf` (#5), `Loi2017_8.pdf` (#6),
  `قانون-مراجعة-منظومة-الامتيازات-الجبائية.pdf` (#7),
  `decret_2017_390francais.pdf` (#9, check), `dec2017-390_090317_ar.pdf` (#8, check),
  `guide-investre-chapitre-1.pdf` (#10).