# ⭐ Fault in Our Stars
> *A diagnostic analysis of Google Reviews across Subway Germany*

Stars are easy to give. Harder to earn. This project investigates what actually drives ratings across Subway locations in Germany — and where the real faults lie.

An end-to-end data analytics project combining web scraping, NLP, and interactive dashboarding to analyze Google Reviews across Subway locations throughout Germany. Built with real insider operational context from working at Subway Vaihingen.

---

## 🎯 What This Project Does

- Scrapes thousands of Google Reviews from Subway branches across German cities
- Cleans and structures multilingual review data (German + English)
- Runs sentiment analysis to score each location and city
- Uses topic modeling to surface the most common complaints and praise themes
- Delivers an interactive Power BI dashboard showing city rankings, complaint clusters, and actionable operational recommendations

---

## 💡 Why This Exists

Customer reviews are noisy. People complain when they are emotional, praise when they are grateful, and rarely tell you anything precise. This project cuts through that noise — treating Subway Deutschland not as a case study but as a real operational problem.

The goal is not to defend customers or the brand. It is to find out what is actually happening: which cities are underperforming, which complaints are structural vs. one-off, and what staff and management can realistically do about it.

The insider context from Subway Vaihingen makes this more than a scraping exercise — it grounds the analysis in how a Subway location actually runs.

---

## 🛠️ Stack

| Layer | Tools |
|---|---|
| Data Collection | Python, Selenium, Google Maps |
| Data Processing | Pandas, NumPy |
| NLP | VADER, NLTK, BERTopic |
| Visualization | Power BI, Plotly, Seaborn |
| Environment | VS Code, Jupyter, Git |

---

## 📁 Project Structure

```
fault-in-our-stars/
│
├── data/
│   ├── raw/                  # Scraped reviews — never modified
│   └── processed/            # Cleaned and structured data
│
├── notebooks/                # Jupyter notebooks — exploration and analysis
├── src/                      # Reusable Python modules
│   ├── review_ingestion.py   # Scraping pipeline
│   ├── text_normalization.py # Cleaning and preprocessing
│   └── sentiment_topic_pipeline.py  # NLP analysis
├── outputs/                  # Charts and CSV exports for Power BI
│
├── requirements.txt          # Python dependencies
└── README.md
```

---

## 📊 Dashboard Preview

*Coming soon — Power BI dashboard showing city rankings, sentiment trends, and complaint heatmap*

---

## 🔍 Key Questions This Project Answers

- Which German cities have the highest and lowest Subway satisfaction scores?
- What do customers complain about most — food quality, service, cleanliness, or wait times?
- Are complaints consistent across Germany or location-specific?
- What operational changes would have the highest impact on ratings?

---

## 🚧 Project Status

| Phase | Status |
|---|---|
| Environment setup | ✅ Complete |
| Data collection | 🔨 In progress |
| Data cleaning | ⏳ Pending |
| Sentiment analysis | ⏳ Pending |
| Topic modeling | ⏳ Pending |
| Power BI dashboard | ⏳ Pending |

---

## 👤 Author

**Vishxcraft** — Data Analyst
Part-time at Subway Vaihingen · Building in public