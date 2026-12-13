# Face recognition — an educational project (English quick start)

This is the English entry point for the project. The full tutorial, lesson
plans and classroom materials are written in Polish; this file covers the
"key paths" so a teacher or contributor who does not read Polish can run the
project and understand what it teaches.

> The project is a **teaching tool**, not a biometric product. Synthetic
> sandbox faces are the default. Do not publish photos, embeddings or
> recordings of real students.

## 1. What students learn

1. **Face detection** — *where* a face is (YuNet, with a Haar cascade as a
   fallback).
2. **Face recognition** — *who* it is: data collection, split, training,
   embeddings, threshold, evaluation.
3. **Responsible AI** — FAR/FRR, confidence intervals, XAI, liveness,
   anti-spoofing, bias, red team, model card and consent.

Everything runs **locally**, on CPU, without a cloud account. The sandbox
path needs no camera and no personal data.

## 2. Requirements

- Python 3.10+ and `pip`
- ~2 GB of disk space (more if you train on a large photo set)
- Optional: a webcam for the live demos
- No GPU required; see the `niski` preset for 8 GB RAM machines

```powershell
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## 3. Quick start (no camera, no consent)

```powershell
python -m projekt doctor        # check Python, imports, models, disk, git
python -m projekt sprzet        # RAM/CPU/GPU and the recommended preset
python -m projekt demo          # generate synthetic faces and run lab 01
```

`demo` creates `data/sandbox/` with drawn faces and a metrics table. These are
not photos of people and can be used freely in class.

After a lesson with real cameras, remove personal data and trained models:

```powershell
python -m projekt cleanup            # preview only
python -m projekt cleanup --yes      # clears data/, models/, logs/, wyniki/
```

`cleanup` keeps `.gitkeep` files and `common/modele/` (downloaded base models).
Use `--modele-wstepne` to remove the base models too, or `--zachowaj-modele`
to keep trained models for the next lesson.

Manual equivalent:

```powershell
python -m common.sandbox --katalog data/sandbox --osoby 3 --zdjec 24 --seed 42
python scripts/lab_01_okulary.py --dane data/sandbox
```

Low-spec machines:

```powershell
python 03_trenowanie_modelu.py --preset niski
```

## 4. Labs

| Lab | Command | Topic |
| --- | --- | --- |
| 01 | `python scripts/lab_01_okulary.py --dane data/sandbox` | Does the model confuse glasses with a person? |
| 02 | `python scripts/lab_02_mala_siec.py` | A small neural network: epochs, loss, overfitting |
| 03 | `python scripts/lab_03_embeddingi.py` | Embeddings, k-NN and distance thresholds |
| 04 | `python scripts/lab_04_bias.py` | Subgroup accuracy and Wilson confidence intervals |
| 05 | `python scripts/lab_05_red_team.py` | Simulated attacks on synthetic faces |
| 06 | `python scripts/lab_06_aktywne_uczenie.py` | Active learning vs random sampling of labels |

Each lab writes a JSON/PNG report under `data/sandbox/wyniki/` or
`wyniki/`. Nothing is uploaded.

Notebook versions of labs 01–06 are in `notebooks/`. They include goals,
tasks, assertions and discussion questions, and generate a small synthetic
sandbox on first run. See [`notebooks/README.md`](notebooks/README.md).
`python -m pytest -q tests/test_notebooks.py` checks their structure and
executes all code cells in CI.

Run a lab and check its JSON report in one command:

```powershell
python -m projekt lab 1 --sprawdz
python -m projekt lab 6 --sprawdz --json
```

## 5. Teacher report and grades

```powershell
python -m projekt nauczyciel --md raport.md --csv oceny.csv
python -m projekt nauczyciel --lms-csv oceny_lms.csv
python -m projekt nauczyciel --lms-scorm raport_scorm.zip
```

The report aggregates local quiz results (`data/quiz/wyniki.jsonl`) and the
experiment journal. Identifiers are optional; if a student does not provide
one, the result goes to an anonymous group. `--lms-csv` is a wide gradebook
(one student per row); `--lms-scorm` is an informational SCORM 1.2 package
and does **not** report grades automatically.

## 6. Bilingual panel

The GUI is Polish by default. The key paths (navigation, view titles, status,
statistics labels) have English translations:

- open `http://127.0.0.1:5000/?lang=en`, or
- press the **EN/PL** button in the top bar.

The choice is stored in `localStorage`. Long explanations, error messages and
lesson materials stay in Polish on purpose: they are part of the course.

## 7. Privacy and safety rules

- Use synthetic data for the first lesson and for all automated tests.
- Collect real faces only with written consent, only for the duration of the
  exercise, and delete them afterwards
  (`python 06_usun_dane_osoby.py ... --tak`).
- Remember that `models/xai/` and `models/ewaluacja/pomylki/` may contain
  images. Deleting `data/` alone is not enough.
- Never commit `data/`, `models/`, embeddings, logs or consent forms.
- Do not judge appearance, emotions or "trustworthiness". Emotion recognition
  is optional and off by default.

## 8. Where to go next

- Full Polish tutorial: [README.md](README.md)
- Sandbox and labs: [docs/SANDBOX.md](docs/SANDBOX.md)
- Accessibility checklist: [docs/DOSTEPNOSC.md](docs/DOSTEPNOSC.md)
- Low-spec mode and LMS export: [docs/SPRINT_3.md](docs/SPRINT_3.md)
- Pilot study protocol: [docs/PILOTAZ.md](docs/PILOTAZ.md)
- Teacher materials: [materialy_dla_nauczyciela/README.md](materialy_dla_nauczyciela/README.md)
- Roadmap: [docs/PLAN_ROZWOJU_EDUKACYJNEGO.md](docs/PLAN_ROZWOJU_EDUKACYJNEGO.md)

## 9. Tests

```powershell
python -m pytest -q
python -m pytest --cov --cov-report=term-missing
python -m ruff check .
python scripts/audyt_dostepnosci.py
```

Tests use synthetic data, `tmp_path` and mocks. They never need a GPU, a
camera, the internet or files from `common/modele/`. CI runs lint, tests and
the coverage threshold defined in `pyproject.toml`.
