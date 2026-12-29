# Student Management System API

A clean, production-ready **FastAPI + SQLite** backend for managing student records, complete with Swagger UI documentation, an optional local **Ollama** natural-language query endpoint (`POST /ask`), and a **Linux `systemd` service** configuration.

## Project Structure

```text
.
├── main.py                # FastAPI application, CRUD routes, and /ask Ollama endpoint
├── database.py            # SQLite initialization and database helper functions
├── schemas.py             # Pydantic validation models and OpenAPI examples
├── student-api.service    # Linux systemd unit file for background execution
├── requirements.txt       # Python dependencies
├── tests/
│   └── test_main.py       # Automated API tests (CRUD + /ask error handling)
└── README.md              # Setup, systemd, and submission instructions
```

---

## 1. Local Setup & Running on Linux / WSL

### Prerequisites
- Python 3.10+ (`python3 --version`)
- `python3-venv` and `pip`
- *(Optional for `/ask`)* [Ollama](https://ollama.com/) installed locally

### Step-by-Step Installation

```bash
# 1. Navigate into the project directory
cd /path/to/student-management-api

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Run the FastAPI server locally with auto-reload
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Once running, open your browser and visit:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/

---

## 2. Optional Bonus: Local AI Endpoint (`POST /ask` with Ollama)

The `POST /ask` endpoint loads the current student records from SQLite and sends them as context to a local Ollama instance at `http://localhost:11434/api/generate`.

```bash
# Install Ollama (Linux/WSL) if not already installed
curl -fsSL https://ollama.com/install.sh | sh

# Pull a lightweight model (e.g., llama3 or mistral)
ollama pull llama3

# Start the Ollama server (if not already running in the background)
ollama serve
```

If Ollama is not running, `POST /ask` cleanly returns HTTP `503 Service Unavailable` with instructions instead of crashing.

---

## 3. Running as a Background `systemd` Service (Linux / WSL)

> **Note for WSL2 users:** Make sure systemd is enabled in `/etc/wsl.conf` (`[boot]\nsystemd=true`). If you just added it, run `wsl --shutdown` in PowerShell and reopen WSL.

### Step 1: Update Placeholders in `student-api.service`

Check your username and current project path:

```bash
whoami
pwd
```

Edit `student-api.service` and replace `<YOUR_USERNAME>` and `/path/to/student-management-api` with the exact values from `whoami` and `pwd`:

```bash
nano student-api.service
```

### Step 2: Copy, Reload, Start, and Enable the Service

```bash
# Copy the service file to systemd's system directory
sudo cp student-api.service /etc/systemd/system/student-api.service

# Reload systemd so it detects the new unit file
sudo systemctl daemon-reload

# Start the service immediately
sudo systemctl start student-api.service

# Enable the service to start automatically on boot
sudo systemctl enable student-api.service
```

### Step 3: Check Status & Live Logs

```bash
# Check service status (active/running)
sudo systemctl status student-api.service

# Stream live application logs
journalctl -u student-api.service -f
```

Useful management commands:

```bash
sudo systemctl restart student-api.service
sudo systemctl stop student-api.service
```

---

## 4. Testing All Endpoints via Swagger UI (`/docs`)

Open **http://localhost:8000/docs** in your browser and test each endpoint in order:

1. **`POST /students`** — Click **Try it out**, enter a student JSON payload:
   ```json
   {
     "name": "Aarav Sharma",
     "course": "Python Backend",
     "age": 21,
     "email": "aarav.sharma@example.com"
   }
   ```
   Click **Execute** and verify HTTP `201 Created`. Repeat to add 1–2 more students.

2. **`GET /students`** — Click **Try it out** -> **Execute** to list all created students (`200 OK`).

3. **`GET /students/{student_id}`** — Enter `student_id = 1` -> **Execute** to fetch that student (`200 OK`).

4. **`PUT /students/{student_id}`** — Enter `student_id = 1` and update fields, e.g.:
   ```json
   {
     "course": "FastAPI & Linux Deployment",
     "age": 22
   }
   ```
   Click **Execute** and verify HTTP `200 OK` with the updated record.

5. **`POST /ask`** *(Optional Bonus)* — Enter a natural language query:
   ```json
   {
     "query": "How many students are enrolled and which courses are they taking?",
     "model": "llama3"
   }
   ```
   Click **Execute** and verify the AI response (`200 OK` when Ollama is running, or graceful `503` if stopped).

6. **`DELETE /students/{student_id}`** — Enter `student_id = 1` -> **Execute** to delete the record (`200 OK`). Verify with `GET /students` that it was removed.

---

## 5. Submission Screenshot Checklist

Capture and include the following screenshots for your submission:

- [ ] **Swagger UI Overview:** `http://localhost:8000/docs` showing all endpoints (`POST /students`, `GET /students`, `GET /students/{student_id}`, `PUT /students/{student_id}`, `DELETE /students/{student_id}`, `POST /ask`).
- [ ] **Create & Read:** `POST /students` (`201 Created`) and `GET /students` (`200 OK`) responses in Swagger UI.
- [ ] **Update & Delete:** `PUT /students/{student_id}` (`200 OK`) and `DELETE /students/{student_id}` (`200 OK`) responses in Swagger UI.
- [ ] **Local AI (`POST /ask`):** Request and response in Swagger UI (if Ollama is running).
- [ ] **Systemd Service Status:** Terminal output of `sudo systemctl status student-api.service` showing `active (running)`.
- [ ] **Live Logs:** Terminal output of `journalctl -u student-api.service -f` showing uvicorn startup and incoming HTTP requests.

---

## 6. Running Automated Tests

```bash
pytest -v
```
