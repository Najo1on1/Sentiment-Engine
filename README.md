# ✈️ The Operational Empathy Engine

**Bridging the gap between On-Time Performance and Passenger Sentiment.**

---

## 📖 The Business Problem (The "Why")

Airlines live in two separate silos:

1. **Operations:** Tracks "Hard Data" (Delays, Cancellations) using SQL.
2. **Experience:** Tracks "Soft Data" (Reviews, Surveys) using text.

A Service Analyst often sees a "Green Dashboard" (98% On-Time Performance) but a plummeting NPS (Net Promoter Score). Traditional tools cannot answer: *"Does a 15-minute delay matter if the staff is friendly, or does it only matter if the food is also bad?"*

**The Solution:**
This project builds a **"Service Twin"** by performing a **Federated Join** between operational logs and unstructured passenger reviews. It uses Graph Logic (Neo4j) to map sentiments and a Local LLM (Llama 3) to generate strategic executive briefs.

---

## 🏗️ System Architecture

The system consists of three distinct pipelines:

1. **The "Ops" Silo (SQL):**
* Ingests **UK Civil Aviation Authority (CAA)** Punctuality Statistics.
* Cleans and aggregates flight data to a `Route-Month` grain.
* Stores metrics in **SQLite**.


2. **The "Experience" Silo (Graph + AI):**
* Ingests **Skytrax Airline Reviews** (via Kaggle).
* **AI Enrichment:** Uses **Ollama (Llama 3)** locally to extract *Sentiment* and *Key Topics* (e.g., "Food", "Legroom") from unstructured text.
* Loads data into **Neo4j** to model relationships: `(Passenger)-[:FELT]->(Sentiment)`.


3. **The "Federated" Dashboard:**
* A **Streamlit** application that joins the Hard Data (SQL) and Soft Data (Graph).
* Features an **AI Strategic Analyst** that generates executive briefs on demand.



---

## 🛠️ Tech Stack

* **Language:** Python 3.12
* **Database (Relational):** SQLite (via Pandas)
* **Database (Graph):** Neo4j (Docker Container)
* **AI / LLM:** Ollama (Running Llama 3 locally)
* **Visualization:** Streamlit, Plotly Express
* **Infrastructure:** Docker, WSL (Ubuntu)

---

## 🚀 Installation & Setup

### Prerequisites

* Python 3.10+
* Docker Desktop
* [Ollama](https://ollama.com/) (with `llama3` pulled)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/operational-empathy-engine.git
cd operational-empathy-engine

```

### 2. Install Dependencies

```bash
python3 -m venv cx_env
source cx_env/bin/activate
pip install -r requirements.txt

```

### 3. Data Acquisition

* **Ops Data:** Download "Annual Punctuality Statistics" CSVs from the [CAA Website](https://www.caa.co.uk/) and place them in `data/ops_raw/`.
* **Reviews Data:** Download British Airways reviews from Kaggle and place in `data/reviews_raw/preprocessed_airline_dataset.csv`.

---

## 🏃‍♂️ Usage Guide

### Phase 1: Build the Ops Silo

Run the SQL ETL pipeline to process government flight records.

```bash
python etl/etl_ops.py

```

### Phase 2: AI Enrichment (The "Heavy Lift")

Run the AI pipeline to read reviews and extract topics using Llama 3.
*Note: This requires a GPU and takes time depending on dataset size.*

```bash
# Ensure Ollama is running ('ollama serve')
python etl/etl_reviews.py

```

### Phase 3: Build the Knowledge Graph

Start the Neo4j container and load the enriched data.

```bash
# Start Docker
docker start cx_graph

# Load Data
python etl/load_graph.py

```

### Phase 4: Launch the Engine

Start the dashboard to visualize the "Ops-CX Gap."

```bash
streamlit run app/dashboard.py

```

---

## 📊 Features

### 1. The Anomaly Detector

Visualizes the correlation between **Delay Minutes** (SQL) and **Sentiment Score** (Graph). It highlights routes that are "Operationally Efficient" but "Experientially Failing."

### 2. Topic Drifter

Tracks what passengers are actually complaining about.

* *Example:* "LHR-JFK has low delays, but 'Food' complaints have spiked 40%."

### 3. AI Strategic Insights (Executive Brief)

A generic dashboard tells you *what* happened. This engine tells you *why*.
Clicking **"Generate Executive Brief"** triggers Llama 3 to analyze the cross-silo data and output a structured report:

> **📍 ROUTE AUDIT: LHR-SYD**
> * **Operational Status:** ✅ Optimal (Avg Delay: 12 min).
> * **CX Hazard Level:** ⚠️ Critical Risk (Sentiment: Negative).
> * **Strategic Insight:** Data indicates a distinct "Service Gap." While flight operations are efficient, passenger sentiment is decoupled from punctuality. The primary detractors are **Food Quality** and **Staff Attitude**.
> 
> 

---

## 📂 Project Structure

```
operational_empathy_engine/
├── app/
│   └── dashboard.py       # Streamlit Dashboard Application
├── data/
│   ├── ops_raw/           # CAA CSV files
│   ├── reviews_raw/       # Kaggle CSV files
│   └── processed/         # AI-enriched CSVs and SQLite DB
├── etl/
│   ├── etl_ops.py         # Cleaning script for SQL data
│   ├── etl_reviews.py     # AI Pipeline (Ollama)
│   └── load_graph.py      # Neo4j Loader
├── docker-compose.yaml    # Neo4j Service Definition
└── requirements.txt       # Python Dependencies

```

---

## 📄 License

This project is for portfolio purposes. Data sources (CAA, Skytrax) retain their respective ownership and licensing.