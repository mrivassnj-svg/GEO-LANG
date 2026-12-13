# GEO-LANG Reference Implementation v0.5

A small, dependency-free Python prototype for the GEO-LANG ontology and typed feature records.
This is a research scaffold, not a validated universal programming-language classifier.

## Requirements
- Python 3.10+
- No third-party dependencies

## Run
```bash
python -m geolang.demo
python -m unittest discover -s tests -v
```

## Scope
The prototype models:
- language specifications
- implementation artifacts
- language profiles
- execution configurations
- typed feature values with evidence states
- structural mappings and dimensional projections

It deliberately does not calculate a universal language-similarity score or claim semantic equivalence.
