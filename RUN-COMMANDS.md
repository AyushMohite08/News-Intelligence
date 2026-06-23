```
# Step 1 — Tier 1: discover topics and store seeds
python -m discovery.pipeline

# Step 2 — Tier 2: crawl articles from those seeds
python -m crawl.pipeline

# Step 3 — Tier 3: summarise
python -m summariser.pipeline
```


for fastapi backend from the root "/" run this command:
```
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

for frontend:
```
cd NewsApp
npx expo start --clear    # --clear clears the Metro bundler cache
```
