# CLAUDE.md — Horizon Europe Consortium Finder

## Hvad projektet er

En app, der hjælper forskere med at finde og komme ind i et Horizon Europe-konsortium.

Ejer: Mads Lykke Berggreen (GitHub: madsberggreen). Repository: https://github.com/madsberggreen/Horizon-Europe-Consortium-Finder (offentligt).

## Status

Første version deles som Claude-plugin (`plugins/research-funding`, teknisk navn `horizon-europe-consortium-finder` fra v3.0.0; mappen hedder stadig `research-funding`), som kolleger installerer fra dette repository (`.claude-plugin/marketplace.json`). Senere overvejer Mads, om det skal blive en egentlig webapp. En færdig Lovable-byggeplan ligger i Cowork-projektet `OneDrive - ViaUC\Dokumenter\Claude\Projects\Horizon Europe Automated\Lovable-Import`.

Pluginet kommer fra `plugin-src/research-funding` i samme Cowork-projekt, men **dette repository er nu den gældende version**. Ret her, ikke i Cowork-kopien.

## Data — vigtigt

- Forskerdata (CV'er, profiler, rapporter i `researchers/`) er personoplysninger og må aldrig commites. `.gitignore` blokerer `researchers/`, `themes/`, `cordis-data/` og PDF'er.
- Aktuelle kald og CORDIS-data (også publikationslisten, der bruges til "warm leads") er bygget ind i det udgivne plugin, så kernefunktionerne virker uden netværk. De ligger kun på grenene `data` og `release`, som overskrives ved hver opdatering. **Vi gemmer ikke gamle dataversioner, så læg aldrig datafiler på `main`.**
- Kaldsøgning og CORDIS-analyse må aldrig erstattes af websøgning. Rapport-scripterne kræver de verificerede filer fra `fetch_calls.py` og `analyse_cordis.py`. `provenance.py` ligger i tre skills, fordi hver skill-mappe skal virke alene. Ret alle tre kopier samtidig.
- Når version ændres, opdater `plugins/research-funding/.claude-plugin/plugin.json` og ændringslisten i plugin-README'en. `marketplace.json` har ikke noget versionsnummer. `tools/build_plugin.py` erstatter det sidste tal med byggetidspunktet.
- Kollegerne installerer fra `release`-grenen, ikke fra `main`. Den bygges af `.github/workflows/release.yml` efter hver dataopdatering, og når plugin-koden på `main` ændres. Grenen skal findes, før `marketplace.json` peger på den.

## Arbejdsregler for dette projekt

- Mads er ikke programmør. Forklar ændringer i almindeligt sprog og fortæl præcist, hvad han skal klikke på eller køre.
- Vælg den enkleste løsning, der virker. En enkelt HTML-fil er bedre end et framework.
- Commit med en kort, forståelig besked efter hver færdig ændring. Push til GitHub først, når ændringen er testet.
- Opdater afsnittet "Status" her, når projektet tager form.
