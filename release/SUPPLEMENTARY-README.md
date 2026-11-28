# Anonymized supplementary material

This archive contains the evidence repository for the submission: pre-registered protocols, raw result JSON, recompute scripts, figures and the claim ledger. Author identity is withheld for double-blind review; a permanent public archive with a DOI will be released at publication.

## Reproduce

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
make reproduce
```

`make reproduce` recomputes every reported number from the shipped predictions and re-verifies the claim ledger and the sha256 MANIFEST. No network access and no GPU are required.

## Omitted from this archive

Two large raw prediction dumps are excluded to respect the supplementary size limit; they are inputs to optional re-generation scripts, not to `make reproduce`:

- `results/x8/preds.json`

LaTeX build outputs are excluded; paper sources ship as markdown under `paper/`.

## Licences

Code: Apache-2.0 (`LICENSE`). Generated data artifacts: CC-BY-4.0 (`LICENSE-DATA`). Third-party datasets keep their upstream licences and attribution (`DATA-SOURCES.md`); the Tecator permission note (`planning/tecator-permission-note.txt`) must accompany any redistribution of OpenML 505.
