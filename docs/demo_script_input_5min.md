# 5-Minute Demo Script Input (For AI Script Generation)

Use this document as source context for another AI tool (ChatGPT/Copilot/Gemini) to generate a polished presenter script.

## Goal
Create a **professional 5-minute demo script** for the project "Inventory Finance Optimizer", with these fixed time blocks:
- Problem overview: 30 sec
- System architecture: 30 sec
- Data upload demonstration: 1 min
- Dashboard walkthrough: 2 min
- Impact and future vision: 1 min

This document provides deep detail for the three sections I want scripted in detail:
1. System architecture (30 sec)
2. Data upload demonstration (1 min)
3. Dashboard walkthrough (2 min)

## Project Reality (Use These Facts Only)

### Stack and architecture facts
- Frontend: React app with routed pages and sidebar navigation.
- Backend: FastAPI service running on port 8000.
- Database: PostgreSQL with tables for inventory, sales transactions, inventory status, and analysis summaries.
- Data science/logic modules:
  - Demand forecasting (Prophet-based service)
  - Cross-selling insights (Apriori/association rules)
  - Inventory optimization (reorder point, EOQ, expiry risk scoring)
- The backend supports both:
  - Fast summary endpoints (quick dashboard load)
  - Synchronous comprehensive analysis with in-memory caching

### Navigation and pages shown in UI
- Dashboard
- Upload Data
- Demand Forecast
- Cross-Selling
- Inventory Alerts
- Purchase Orders
- Settings

### Key upload endpoints
- `POST /api/upload-sales`
  - Required columns: `date`, `sku`, `quantity`
  - Optional columns: `transaction_id`, `price`
  - Validates dates and quantity values
- `POST /api/upload-inventory`
  - Required: `sku` and `stock` (or `current_stock`)
  - Optional: `product_name`, `expiry_date`, `lead_time`
  - Upserts into `inventory_status` and updates main `inventory`

### Key dashboard/analysis endpoints
- `GET /api/dashboard-summary` (fast KPIs)
- `GET /api/run-analysis-sync?force_refresh=false|true` (comprehensive analysis)
- `GET /api/cross-sell-cached`
- `GET /api/forecasts-cached`
- `GET /api/expiry-risks-cached`
- `GET /api/alerts`

## Output Required From AI Script Generator
Generate:
1. Full speaker script with timestamps every 10-15 seconds.
2. On-screen action cues (what I click/scroll/show).
3. Backup line for each segment if API response is slow.
4. Delivery tone: confident, investor + technical audience friendly.
5. Keep language simple and clear (avoid heavy jargon).

---

## Segment A: System Architecture (30 sec)

### Demo objective
Explain the flow from uploaded CSV data to actionable insights on the dashboard.

### Visual actions (what presenter shows)
1. Keep app open on Dashboard.
2. Briefly point to sidebar pages to show modular workflow.
3. Optionally show backend docs tab (`/docs`) for credibility.

### Architecture story points (must be included)
- "The React frontend is the decision cockpit."
- "FastAPI orchestrates business logic and ML/analytics services."
- "PostgreSQL is the source of truth for inventory and sales transactions."
- "A synchronous analysis endpoint computes forecast, cross-sell, expiry risk, and reorder suggestions, then caches results for fast repeated access."
- "Quick summary endpoints keep dashboard load responsive while deeper analysis runs or is reused from cache."

### Precise technical flow (compress into 30 sec)
1. User uploads CSV data from UI.
2. FastAPI validates and writes records into PostgreSQL tables.
3. Analysis engine reads historical sales + inventory states.
4. Services compute demand forecast, basket rules, expiry risk, and reorder calculations.
5. API returns JSON consumed by dashboard cards, charts, and tables.

### Suggested line emphasis
- Local-first / private data handling.
- Practical outputs for operations: reorder timing, expiry action, cross-sell bundles.

### Backup line if UI is not responding
"Even if the interface lags for a moment, the architecture remains the same: validated data in PostgreSQL, analytics in FastAPI services, and cached JSON powering the dashboard."

---

## Segment B: Data Upload Demonstration (1 min)

### Demo objective
Show that data onboarding is easy, validated, and directly connected to analytics.

### Screen path and clicks
1. Click **Upload Data** page.
2. Show the three upload cards:
   - Sales Data
   - Inventory Data
   - Transaction Data
3. Upload one sample sales CSV.
4. Upload one sample inventory CSV.
5. Mention transaction CSV card (can upload if time allows).

### What to narrate while uploading
- "The upload UI supports drag-and-drop or file picker."
- "Each file type has a guided format and sample schema shown on-screen."
- "Sales upload checks core columns (`date`, `sku`, `quantity`) and rejects invalid rows like future dates or negative quantities."
- "Inventory upload accepts `stock` or `current_stock`, validates non-negative stock, and updates both status and core inventory tables."
- "Successful upload invalidates analysis cache so the next refresh uses the latest data."

### Expected visible outcomes
- Progress bar during upload.
- Success alert message with processed-row feedback.
- If bad file format: clear error message from API validation.

### Script cue for error handling (important)
If upload fails during demo, say:
"This validation failure is actually intentional and useful; it prevents corrupted data from polluting forecast and reorder decisions."

### 1-minute pacing plan
- 0:00-0:15: Enter Upload page and frame purpose.
- 0:15-0:35: Upload sales CSV + explain validation.
- 0:35-0:50: Upload inventory CSV + explain upsert/update behavior.
- 0:50-1:00: Reinforce that fresh data immediately drives next analysis refresh.

### Backup line if backend is slow
"The same upload flow is active in production mode as well; once the API confirms write success, downstream analytics uses this newest dataset."

---

## Segment C: Dashboard Walkthrough (2 min)

### Demo objective
Show business value quickly: health snapshot, risks, and action recommendations.

### Screen path and interactions
1. Go to **Dashboard**.
2. Click **Refresh Data** once.
3. Walk through KPI cards.
4. Point to demand forecast chart.
5. Show recent alerts table.
6. Show cross-sell insight card.
7. (Optional quick jumps) Open Forecast / Alerts / Purchase Orders pages for depth.

### KPI narration points
- Total Products: inventory breadth being monitored.
- Low Stock Alerts: items requiring reorder attention.
- Expiry Risk Items: near-expiration exposure.
- Total Inventory Value: financial capital tied in stock.

### Chart/table narration points
- Demand chart displays top SKU demand trend expectations.
- Alerts table includes severity and recommended action.
- Cross-sell section shows rule confidence and lift for merchandising opportunities.

### Explain data freshness and performance
- Dashboard first loads fast summary data.
- Heavy analysis is fetched/cached in background.
- Refresh can force recomputation using the latest uploads.

### Suggested 2-minute pacing
- 0:00-0:25: KPI cards (operational + financial pulse).
- 0:25-0:55: Demand forecast chart (why demand planning matters).
- 0:55-1:25: Recent alerts and severity/action logic.
- 1:25-1:50: Cross-sell insights (confidence/lift).
- 1:50-2:00: Close with "one dashboard, multiple decisions" message.

### Strong business-close line for this section
"In under two minutes, this dashboard moves us from raw transactions to three immediate decisions: what to reorder, what to clear before expiry, and what to bundle to increase basket value."

### Backup line if numbers look small/demo-like
"These figures are from sample-scale data, but the same pipeline and logic scale to larger datasets without changing the workflow."

---

## Script Generation Prompt (Copy/Paste Into AI Chat)

You are a presentation coach and technical script writer.

Create a spoken demo script for a 5-minute product demo of "Inventory Finance Optimizer".

Constraints:
- Total length: ~5 minutes.
- Use this structure exactly:
  1) Problem overview (30s)
  2) System architecture (30s)
  3) Data upload demonstration (1m)
  4) Dashboard walkthrough (2m)
  5) Impact and future vision (1m)
- I specifically need rich, detailed speaking lines for sections 2, 3, and 4.
- Include timestamps every 10-15 seconds.
- For each timestamp include:
  - Presenter line
  - On-screen action cue
  - Optional short backup line if demo is slow/fails
- Tone: confident, practical, business + technical audience.
- Keep language simple and natural for live speaking.

Project facts to use:
- React frontend with pages: Dashboard, Upload Data, Demand Forecast, Cross-Selling, Inventory Alerts, Purchase Orders, Settings.
- FastAPI backend with PostgreSQL.
- Upload endpoints:
  - POST /api/upload-sales (requires date, sku, quantity)
  - POST /api/upload-inventory (requires sku and stock/current_stock)
- Analysis and dashboard endpoints:
  - GET /api/dashboard-summary
  - GET /api/run-analysis-sync
  - GET /api/cross-sell-cached
  - GET /api/forecasts-cached
  - GET /api/expiry-risks-cached
  - GET /api/alerts
- Analytics capabilities: demand forecasting, cross-sell rules, expiry risk detection, reorder/EOQ suggestions.

Output format:
1) Full timestamped script
2) "Presenter Notes" section with delivery tips
3) "Plan B" section (if internet/backend/UI lags)

## Optional Add-On Prompt
After generating the script, also generate:
- A 1-slide architecture summary (speaker bullets)
- A 1-slide upload flow summary
- A 1-slide dashboard value summary
