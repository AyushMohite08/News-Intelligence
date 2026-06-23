# News Intelligence System

A semantic news aggregation platform that discovers, crawls, clusters, and summarizes news from multiple trusted publishers.

---

# ⚡ Quick Setup (One-Time)

## 1. Clone the repository

```bash
git clone <repository-url>
cd <repository-folder>
```

---

## 2. Create a Python virtual environment

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

### Linux / macOS / WSL

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

---

## 4. Install frontend dependencies

```bash
cd NewsApp
npm install
cd ..
```

---

## 5. Configure environment variables

Copy the example file:

```bash
cp .env.example .env
```

or manually copy `.env.example` to `.env`.

Fill in the required API keys:

```env
GROQ_API_KEY=
GEMINI_API_KEY=
NEWSAPI_KEY=
MEDIASTACK_KEY=
```

---

## 6. Configure the Expo backend URL

Install **Expo Go** on your phone.

> **Important:** Your mobile device and computer **must be connected to the same Wi-Fi network**.

Find your machine's IPv4 address.

### Windows

```bash
ipconfig
```

Example:

```
Wireless LAN adapter Wi-Fi

IPv4 Address . . . . . . . . . : 192.168.29.105
```

Update `.env`:

```env
EXPO_PUBLIC_API_URL=http://192.168.29.105:8000
```

Replace the IP with your own local IPv4 address.

---

# ▶️ Running the Project

## Step 1 — Start Redis

### First-time setup (Docker)

```bash
sudo service docker start

sudo docker run -d \
  -p 6379:6379 \
  --name redis-news \
  redis:alpine
```

### Every other time

Start Redis

```bash
sudo docker start redis-news
```

Stop Redis

```bash
sudo docker stop redis-news
```

Open Redis CLI

```bash
sudo docker exec -it redis-news redis-cli
```

If you're using a locally installed Redis instance instead of Docker, ensure it is running on:

```
localhost:6379
```

---

## Step 2 — Run the News Pipeline

### Recommended

```bash
python run_pipeline.py
```

### Or run each stage individually

```bash
# Tier 1 – Discover Topics
python -m discovery.pipeline

# Tier 2 – Crawl Articles
python -m crawl.pipeline

# Tier 3 – Semantic Clustering & Summarisation
python -m summariser.pipeline
```

---

## Step 3 — Start the FastAPI Backend

From the project root:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

Open:

```
http://localhost:8000/docs
```

---

## Step 4 — Start the Expo App

```bash
cd NewsApp

npx expo start
```

If Metro cache causes issues:

```bash
npx expo start --clear
```

Scan the QR code using the Expo Go app.

---

# 📌 Startup Order

Always start the application in the following order:

```
Redis
   ↓
News Pipeline
   ↓
FastAPI Backend
   ↓
Expo Frontend
```

---

# 🛠 Troubleshooting

## Expo cannot connect to the backend

* Verify both devices are connected to the same Wi-Fi network.
* Check that `EXPO_PUBLIC_API_URL` contains the correct IPv4 address.
* Confirm FastAPI is running on port `8000`.

---

## Redis connection error

Docker:

```bash
docker ps
```

Local installation:

```bash
redis-cli ping
```

Expected output:

```
PONG
```

---

## FastAPI is not starting

Verify the application imports successfully:

```bash
python -c "from api.main import app"
```

Then restart:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

---

## Pipeline produces no stories

Run the stages in order:

```
Discovery
    ↓
Crawler
    ↓
Summariser
```

The summariser depends on data produced by the previous stages.

---

# 📡 API Endpoints

| Endpoint                    | Description                            |
| --------------------------- | -------------------------------------- |
| `GET /stories`              | Returns all news stories               |
| `GET /stories/{cluster_id}` | Returns a single story                 |
| `GET /categories`           | Lists available categories             |
| `GET /health`               | Checks Redis cache and pipeline status |

---

# 🏗 Architecture

```
Discovery Sources
(RSS • Sitemap • NewsAPI • Mediastack)
                │
                ▼
        Topic Discovery
                │
                ▼
         Article Crawler
                │
                ▼
       Event Extraction
                │
                ▼
     Semantic Clustering
                │
                ▼
       AI Summarisation
                │
                ▼
       FastAPI Backend
                │
                ▼
      Expo React Native App
```
