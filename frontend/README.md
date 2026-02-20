# AI Fish Frontend (Flutter)

Flutter client for the AI Fishing Assistant backend.

## Features implemented

- OSM map with spot markers and tap-to-add point flow.
- Spot management (create/list/delete) via backend API.
- Bite forecast screen by selected fish and saved spot.
- Offline fallback:
  - cached spots,
  - cached forecast per fish + coordinates.
- Background preload sync screen:
  - starts `/v1/sync/preload`,
  - shows job progress/status,
  - auto-refresh while jobs are running.

## Run

```bash
cd frontend
flutter pub get
flutter run --dart-define=API_BASE_URL=http://localhost:8010
```

For Android emulator:

```bash
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8010
```

