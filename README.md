# 🚇 Kundenzufriedenheitsanalyse Subway Deutschland

> What do German customers actually think about Subway — and what should operations do about it?

A end-to-end data analytics project combining web scraping, NLP, and interactive dashboarding to analyze Google Reviews across Subway locations throughout Germany. Built with real insider operational context from working at Subway Vaihingen.

---

## 🎯 What This Project Does

- Scrapes thousands of Google Reviews from Subway branches across German cities
- Cleans and structures multilingual review data (German + English)
- Runs sentiment analysis to score each location and city
- Uses topic modeling to surface the most common complaints and praise themes
- Delivers an interactive Power BI dashboard showing city rankings, complaint clusters, and actionable recommendations

---

## 💡 Why This Exists

Customer reviews are an untapped operational goldmine for most QSR (quick service restaurant) chains. This project treats Subway Deutschland not as a case study but as a real business problem — identifying exactly where experience breaks down, which cities are underperforming, and what staff and management can actually do about it.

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

subway-sentiment-analysis/
│
├── data/
│   ├── raw/          # Scraped reviews — never modified
│   └── processed/    # Cleaned and structured data
│
├── notebooks/        # Jupyter notebooks — exploration and analysis
├── src/              # Reusable Python modules
├── outputs/          # Charts and CSV exports for Power BI
│
├── requirements.txt  # Python dependencies
└── README.md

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