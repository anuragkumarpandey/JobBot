# 🤖 JobBot — AI Job Application Assistant

An AI-powered job application assistant built with Python and Groq AI.

## What It Does
- Reads any job URL automatically
- Scores how well the job matches your CV (0-100)
- Generates professional German/English cover letters
- Saves cover letters as PDF
- Learns from your feedback
- Tracks all your applications

## Tech Stack
- Python 3.13
- Groq API (Llama 3.3 70B)
- BeautifulSoup4 (web scraping)
- ReportLab (PDF generation)
- ChromaDB (vector database)
- SentenceTransformers (embeddings)

## Setup

### 1. Clone the repository
git clone https://github.com/yourusername/JobBot.git
cd JobBot

### 2. Create virtual environment
python -m venv jobbot_env
jobbot_env\Scripts\activate

### 3. Install dependencies
pip install -r requirements.txt

### 4. Add your API key
cp .env.example .env
# Edit .env and add your Groq API key
# Get free key at: https://console.groq.com

### 5. Add your files
- Add your CV as cv.pdf
- Fill in personal_info.txt with your details

### 6. Run
python main.py

## Usage
- Paste any job URL to analyze it
- Type 'tracker' to see all applications
- Type 'memory' to see learned preferences
- Type 'quit' to exit

## Project Structure
JobBot/
├── main.py              # Main application
├── .env                 # Your API keys (never commit!)
├── .env.example         # Template for API keys
├── cv.pdf               # Your CV
├── personal_info.txt    # Your personal details
├── cover_letters/       # Generated PDF cover letters
└── applications.json    # Application tracker

## Built By
Anurag Kumar Pandey
Bachelor Informatik — Hochschule Schmalkalden
