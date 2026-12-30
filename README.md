# AI Smart Waste Collection

A prototype for planning and running municipal waste collection, set in Chennai, India. The repository contains two applications that run independently:

| Application | What it is | Location |
| --- | --- | --- |
| **Operations platform** | A web app with separate portals for customers, drivers and administrators, backed by a REST API | `backend/` and `frontend/` |
| **SmartWaste AI dashboard** | A Streamlit app that predicts when bins will overflow and plans collection routes | `src/` and `models/` |

All data is simulated: there are no real bin sensors or GPS devices, and the machine learning models are trained on synthetic data.

## Features

### Operations platform

**Customers**
- View collection schedules, notifications and an activity log
- Follow a simulated truck on a live map with its ETA
- Book on-demand cleanups (weddings, community events and so on) with a price estimate, and rate completed ones
- File complaints and track their status

**Drivers**
- Set shift status and work through assigned jobs
- Update job status or report a delay with a reason; affected customers are notified
- See their own warnings, penalties and event history

**Administrators**
- KPI panel, live fleet map, maintenance tracker and audit log
- Assign trucks to bookings, with a recommendation for the closest available truck that has enough capacity
- Investigate complaints. A verified violation gives the driver a warning, and reaching a configurable warning limit adds penalty hours
- Forecast tomorrow's demand by zone and check the delay risk of a job
- Driver rankings and a sustainability report

**How the "AI" parts work**

| Function | Method |
| --- | --- |
| Demand forecast | Random forest regressor, trained on synthetic data at startup |
| Delay risk | Random forest classifier, trained on synthetic data at startup |
| Complaint priority | Rules based on category, keywords and duplicate reports |
| Truck recommendation | Rules based on distance and capacity |
| Route optimization | Google OR-Tools vehicle routing. Available through the API only (`GET /api/v1/admin/routes/optimize`); no screen uses it yet |

### SmartWaste AI dashboard

- Simulates sensor readings for 50 bins (fill level, fill rate, temperature)
- Predicts hours until overflow with a random forest model
- Scores each bin from 0 to 100 and labels its risk Critical, High, Medium or Low
- Plans routes with OR-Tools, taking truck capacity, an 8-hour shift and overflow deadlines into account
- Compares collecting only urgent bins with collecting every bin: distance, time, fuel and CO₂

## Tech stack

| Area | Technologies |
| --- | --- |
| Backend | Python, FastAPI, SQLAlchemy, SQLite, JWT and bcrypt authentication |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, Leaflet, Axios |
| Machine learning and routing | scikit-learn, pandas, NumPy, Google OR-Tools |
| Dashboard | Streamlit, Folium |

## Getting started

### Requirements

- Python 3 (tested with 3.13)
- Node.js and npm (tested with Node 22)

### 1. Install the Python packages

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the operations platform

**Backend**, in one terminal with the virtual environment active:

```bash
cd backend
python seed_data.py
uvicorn app.main:app --reload --port 8000
```

> **Warning:** `seed_data.py` deletes everything in the database and creates fresh demo data. Run it the first time, and again whenever you want jobs dated today.

**Frontend**, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The API runs at <http://127.0.0.1:8000>, with interactive documentation at <http://127.0.0.1:8000/api/docs>.

The login page has quick-select buttons for the demo accounts:

| Role | Usernames | Password |
| --- | --- | --- |
| Admin | `admin` | `admin123` |
| Driver | `driver1` to `driver10` | `driver123` |
| Customer | `customer1` to `customer20` | `customer123` |

New users can sign up as a customer or driver. Admin accounts cannot be created through sign-up; the demo one comes from `seed_data.py`.

### 3. Run the SmartWaste AI dashboard

This does not need the backend or frontend. Run it from the repository root so that it finds the model file:

```bash
streamlit run src/app.py
```

Open <http://localhost:8501> and select **Generate optimal collection routes**. You can change the fleet size, truck capacity and collection threshold in the sidebar.

A trained model is included. To retrain it, which overwrites `models/overflow_predictor.joblib`:

```bash
python src/train_model.py
```

## Configuration

The backend reads two optional environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./smart_waste.db` | Database connection. The default path is relative to the folder you start the backend from |
| `SECRET_KEY` | A random key created at each start | Signs login tokens. Without it, users must log in again after every restart or auto-reload. Set it for any deployment, and always when running several workers |

To generate a key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

The frontend's API address is set by `API_BASE_URL` in `frontend/src/services/api.ts`.

## Project structure

```text
backend/
  app/
    main.py          API entry point
    models.py        Database tables
    routers/         Auth, customer, driver, admin and simulator endpoints
    ai/              Demand, delay and complaint priority logic
    gps/             Truck movement simulator
    optimization/    Route optimizer
  seed_data.py       Resets the database with demo data
frontend/
  src/App.tsx        All portals and screens
  src/services/      API client
src/
  app.py             Streamlit dashboard
  data_generator.py  Synthetic bin and training data
  priority_engine.py Overflow prediction and priority scores
  route_optimizer.py Route planning
  train_model.py     Model training
models/              Trained overflow model
requirements.txt     Python packages for both applications
```

## Known limitations

- **The dashboard plans one trip per truck.** If the trucks cannot hold the waste in the urgent bins, it asks you to adjust the settings. If they can hold that but not the waste in every bin, it shows the routes without the comparison.
- **The dashboard's base map may not load.** Recent Folium versions warn that its CartoDB map tiles need an API key.
- **The included model needs scikit-learn 1.9**, which `requirements.txt` installs. With 1.10 it fails to load and the dashboard falls back to rule-based predictions; retrain the model if you change versions.
- **The platform's sustainability figures are estimates.** They use fixed savings per completed job, and the efficiency percentages are constants.
- **It is not ready for production.** Anyone can register as a driver, the demo passwords are public, the simulator endpoints need no login, and CORS allows all origins.
- **SQLite database files are committed to the repository**, so running the backend will show `backend/smart_waste.db` as changed in Git.
