# NagarGlow

**NagarGlow** is a smart municipal streetlight and public lighting complaint management platform built with Flask, SQLAlchemy, and Leaflet.

## Roles & Portals
- **Citizen Portal** (`/login`, `/register`, `/citizen/*`): Submit geotagged streetlight complaints with GPS pinning and photo/camera capture, track ticket timelines, and manage profile details.
- **Municipal Admin Command Center** (`/admin/login`, `/admin/*`): Monitor city-wide metrics, inspect live outage & crew maps, add/manage field technicians, auto-assign optimal workers, view analytics, and export CSV reports.
- **Field Technician Portal** (`/worker/login`, `/worker/*`): Toggle shift availability, view assigned repair tasks with pole GPS pins, update repair progress, and upload post-repair verification photos.

## Quick Start

```powershell
# 1. Install dependencies (if not already installed)
python -m pip install -r requirements.txt

# 2. Run the application
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Demo Credentials
| Role | Email | Password |
| --- | --- | --- |
| Citizen | `citizen@nagarglow.in` | `citizen123` |
| Admin | `admin@nagarglow.in` | `admin123` |
| Field Worker | `worker@nagarglow.in` | `worker123` |

## Running Tests

```powershell
python -m unittest discover -s tests -v
```
# NagarGlow
