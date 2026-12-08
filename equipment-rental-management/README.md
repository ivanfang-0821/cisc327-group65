# Equipment Rental Management (ERM)

A small Flask REST API for tracking equipment, renters, and rentals. Data is
stored **in memory** (plain Python objects, no database) and is reset every
time the app restarts — this project is meant to run before you've covered
databases.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at `http://127.0.0.1:5000`.

## Web UI

Open `http://127.0.0.1:5000/` in a browser for a basic HTML front end (plain
forms and tables, no JavaScript) to add/delete equipment and renters, and
check equipment in/out:

| Page | Path |
|---|---|
| Home | `/` |
| Equipment | `/ui/equipment` |
| Renters | `/ui/renters` |
| Rentals | `/ui/rentals` |

This UI is separate from the JSON API below — it's there so you can see the
app working without a REST client, and calls the same in-memory store.

## Entities

- **Equipment**: `id, name, category, total_units, available_units`
- **Renter**: `id, name, email, membership_date`
- **Rental**: `id, equipment_id, renter_id, rental_date, due_date, return_date`

## JSON API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/equipment` | List all equipment |
| POST | `/equipment` | Add an equipment item |
| GET | `/equipment/<id>` | Get one equipment item |
| PUT | `/equipment/<id>` | Update an equipment item |
| DELETE | `/equipment/<id>` | Delete an equipment item |
| PATCH | `/equipment/<id>/status` | Mark an item in or out of service (`is_available`) |
| GET | `/equipment/<id>/availability` | Get an item's service status and unit counts |
| GET | `/renters` | List all renters |
| POST | `/renters` | Create a renter |
| GET | `/renters/<id>` | Get one renter |
| PUT | `/renters/<id>` | Update a renter |
| DELETE | `/renters/<id>` | Delete a renter |
| POST | `/rentals` | Check out equipment (`equipment_id`, `renter_id`); refused if the item is out of service or has no units left (see below) |
| PUT | `/rentals/<id>/return` | Return rented equipment |
| GET | `/rentals?renter_id=&equipment_id=` | Look up rentals |
| POST | `/rentals/<id>/reminder` | Send an equipment return reminder |

### Checkout rules

Equipment can only be checked out while it is available. `POST /rentals`
returns `400` and creates no rental when:

| Situation | Response |
|---|---|
| The item is out of service (`is_available` is `false`) | `{"error": "Equipment is out of service"}` |
| The item has no units left (`available_units` is 0) | `{"error": "No units available"}` |

The Rentals page in the web UI follows the same rules.

## Running with Docker

Prerequisite: [Docker Desktop](https://www.docker.com/products/docker-desktop/)
(on Windows, use the WSL 2 backend). Run these commands from this folder
(`equipment-rental-management`), where the `Dockerfile` is.

```bash
# Build the image
docker build -t cisc327-a4 .

# Run it; the app is served at http://127.0.0.1:5000
docker run --rm -p 5000:5000 cisc327-a4

# Or run it in the background, then stop it
docker run -d --rm --name cisc327-a4 -p 5000:5000 cisc327-a4
docker stop cisc327-a4
```

The container serves on port 5000 and binds to `0.0.0.0`, so `-p 5000:5000`
makes it reachable from the host. If port 5000 is already in use, map a
different host port (for example `-p 5001:5000`).

On startup Flask also prints a `172.17.0.x` address; that is the container's
internal address. From the host, use `http://127.0.0.1:5000`.

Data is kept in memory, so everything you add is lost when the container stops.

The image is on Docker Hub as [`ivanfang06/cisc327-a4:latest`](https://hub.docker.com/r/ivanfang06/cisc327-a4). To run it
without building:

```bash
docker pull ivanfang06/cisc327-a4:latest
docker run --rm -p 5000:5000 ivanfang06/cisc327-a4:latest
```

## Tests

Prerequisite: Python 3.12.

Unit and API tests (the same ones CI runs):

```bash
python -m pytest --ignore=tests/e2e
```

### End-to-end (browser) tests

The Playwright tests in `tests/e2e/` drive a real browser against a running
server. Install the extra dependencies once:

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
```

Start the app, either locally (`python run.py`) or in Docker (see above). Then,
in a second terminal, run:

```bash
python -m pytest tests/e2e -v            # headless
python -m pytest tests/e2e -v --headed   # watch the browser
```

Use `python -m pytest`, not bare `pytest`: it puts this folder on the import
path so the tests can import `app`.

The tests use `http://127.0.0.1:5000` by default. To target another address,
set `E2E_BASE_URL`:

```bash
# bash
E2E_BASE_URL=http://127.0.0.1:5001 python -m pytest tests/e2e -v
```

```powershell
# PowerShell
$env:E2E_BASE_URL = "http://127.0.0.1:5001"; python -m pytest tests/e2e -v
```

Each test creates its own equipment and renters with unique names, so the suite
can be run repeatedly against the same server.

