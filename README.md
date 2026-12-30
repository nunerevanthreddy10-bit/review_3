# AdmitAI: project review 3 (complete project)

Estimates a student's chance of admission to a master's programme and explains the estimate with SHAP. It also suggests an SOP rating, checks Indian entrance exam ranks against official closing ranks, keeps a history and makes PDF reports.

| Folder | What is in it |
|---|---|
| `client/` | Website (React) |
| `server/` | API, login, history and PDF report (Node.js, Express, MongoDB) |
| `ml-service/` | Models, SHAP, SOP analysis and exam check (Python, FastAPI) |
| `docs/` | Documentation, presentation, deployment steps, Postman collection, screenshots |

## Run it on your computer

**1. Install these first**

- [Node.js 22](https://nodejs.org)
- [Python 3.12](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** in the installer.
- A database: either a free [MongoDB Atlas](https://www.mongodb.com/atlas) cluster, or [MongoDB Community](https://www.mongodb.com/try/download/community) on your computer.

**2. Set it up once.** Open a terminal in this folder and run:

```
npm run setup
```

It asks for your MongoDB connection string. With Atlas, copy it from **Connect > Drivers** and enter the password when asked. Everything private is saved in a file named `.env`. Do not share that file.

**3. Start the app**

```
npm start
```

Open http://localhost:5000 and create an account. Press Ctrl+C in the terminal to stop.

## If something goes wrong

| Problem | Fix |
|---|---|
| `querySrv` or `ServerSelection` error | In Atlas, open **Network Access** and add your current IP address |
| `bad auth` | The database password is wrong. Correct it in `.env`, or delete `.env` and run setup again |
| `EADDRINUSE` | Another program uses the port. Change `PORT` (and the port in `ML_URL`) in `.env` |
| "The prediction service is starting up" | Wait a few seconds and try again |
| PowerShell says scripts are disabled | Use Command Prompt instead |

## Tests

```
npm test                                   # API. The app must be running
cd ml-service
pip install -r requirements-train.txt
python -m pytest                           # Models, SHAP, SOP and exam rules
```

## Train the models again

```
cd ml-service
pip install -r requirements-train.txt
python training/train.py                   # about 8 minutes on a 4-core computer
```

`training/AdmitAI_training.ipynb` explains the same steps. Results are written to `ml-service/reports/`.

The paper also has a second study on 23,742 real admission decisions. `python training/real_decisions.py` downloads that public file (it is not included, because it has no licence and holds user names) and writes `reports/real_decisions.json`. `python training/uncertainty.py` writes the intervals for the first study, and `python training/strong_profiles.py` the 91% strong-profile test. The website does not use the second study.

## Add new exam data

Put the official PDF in `ml-service/data/cutoffs/source/`, add a reader for it in `ml-service/training/build_cutoffs.py`, run that file, and update `exams.json`. Any CSV with the same columns also works.

## Put it online

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Data sources

- Graduate Admission dataset, `Admission_Predict_Ver1.1.csv` (M. S. Acharya and others, 2019; published on Kaggle)
- The official counselling PDFs in `ml-service/data/cutoffs/source/`

Estimates are for guidance only. They are not admission decisions.
