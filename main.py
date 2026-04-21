import os
import json
import requests
from datetime import datetime
from urllib.parse import quote
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from groq import Groq
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_LEFT, TA_RIGHT

# ─────────────────────────────────────────
# SETUP
# ─────────────────────────────────────────
load_dotenv()
GROQ_API_KEY = os.getenv('GROQ_API_KEY')
client = Groq(api_key=GROQ_API_KEY)
MODEL = "llama-3.3-70b-versatile"
TRACKER_FILE = 'applications.json'
MEMORY_FILE = 'feedback_memory.json'
COVER_LETTER_DIR = 'cover_letters'
os.makedirs(COVER_LETTER_DIR, exist_ok=True)

print("✅ JobBot loaded!")
print("✅ Groq connected!")

# ─────────────────────────────────────────
# PERSONAL INFO
# ─────────────────────────────────────────
def load_personal_info(path: str = 'personal_info.txt') -> dict:
    info = {}
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if ':' in line:
                key, _, val = line.partition(':')
                info[key.strip().lower()] = val.strip()
    return info

personal_info = load_personal_info()
print(f"✅ Personal info loaded — {len(personal_info)} fields")

# ─────────────────────────────────────────
# FEEDBACK MEMORY
# ─────────────────────────────────────────
def load_memory() -> list:
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('preferences', [])
    return []

def save_memory(feedback: str):
    preferences = load_memory()
    if feedback not in preferences:
        preferences.append(feedback)
    with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
        json.dump({'preferences': preferences}, f, indent=2, ensure_ascii=False)
    print(f"✅ Preference saved to memory!")

def show_memory():
    preferences = load_memory()
    if not preferences:
        print("No preferences saved yet!")
        return
    print("\n📚 JOBBOT MEMORY — Learned preferences:")
    for i, pref in enumerate(preferences):
        print(f"  {i+1}. {pref}")

def delete_memory():
    if os.path.exists(MEMORY_FILE):
        os.remove(MEMORY_FILE)
        print("✅ Memory cleared!")
    else:
        print("No memory to clear!")

# ─────────────────────────────────────────
# AI CALL HELPER
# ─────────────────────────────────────────
def ask_ai(prompt: str) -> str:
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error: {e}"

# ─────────────────────────────────────────
# READ JOB FROM URL
# ─────────────────────────────────────────
def read_job_from_url(url: str) -> dict:
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.text, 'html.parser')
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()
        text = soup.get_text(separator=' ', strip=True)[:3000]
        title = soup.title.string if soup.title else "Unknown Position"
        print(f"✅ Job page read: {title[:60]}")
        return {
            'title': title,
            'description': text,
            'url': url,
            'company': 'See description',
            'source': 'Direct URL',
            'score': 0,
            'reason': '',
            'missing': ''
        }
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

# ─────────────────────────────────────────
# MATCH JOB TO CV
# ─────────────────────────────────────────
def match_job_to_cv(job: dict) -> dict:
    prompt = f"""
Rate how well this job matches the candidate on a scale 0-100.

Job Title: {job['title']}
Job Description: {job['description'][:500]}

Candidate:
- Name: Anurag Kumar Pandey
- Skills: Java, Python, SQL, Git, HTML, CSS, JavaScript, Arduino
- Education: Bachelor Informatik, Hochschule Schmalkalden
- Languages: German B2/C1, English Fluent
- Looking for: Werkstudent, Praktikum in Germany

Reply in EXACTLY this format:
SCORE: [number 0-100]
REASON: [one sentence]
MISSING: [missing skills or none]
"""
    text = ask_ai(prompt)
    score, reason, missing = 0, "", ""
    for line in text.split('\n'):
        if line.startswith('SCORE:'):
            try:
                score = int(''.join(filter(str.isdigit, line.replace('SCORE:', ''))))
            except:
                score = 0
        elif line.startswith('REASON:'):
            reason = line.replace('REASON:', '').strip()
        elif line.startswith('MISSING:'):
            missing = line.replace('MISSING:', '').strip()
    return {**job, 'score': score, 'reason': reason, 'missing': missing}

# ─────────────────────────────────────────
# GENERATE COVER LETTER
# ─────────────────────────────────────────
def generate_cover_letter(job: dict, language: str = "de", feedback: str = "") -> str:
    # Load learned preferences
    memory = load_memory()
    memory_section = ""
    if memory:
        memory_section = "\nAlways follow these learned preferences:\n" + "\n".join(f"- {p}" for p in memory)

    feedback_section = f"\nUser feedback to improve: {feedback}" if feedback else ""

    if language == "de":
        prompt = f"""
Schreibe ein professionelles Anschreiben auf Deutsch.

Stelle: {job['title']}
Unternehmen: {job['company']}
Beschreibung: {job['description'][:500]}

Bewerber Details:
- Name: {personal_info.get('full_name', 'Anurag Kumar Pandey')}
- Adresse: {personal_info.get('address', 'Martin-Luther-Ring 38, 98574 Schmalkalden')}
- Email: {personal_info.get('email', 'anurag11122003@gmail.com')}
- Telefon: {personal_info.get('phone', '+49 15563312651')}
- Studium: {personal_info.get('field_of_study', 'Informatik')}, {personal_info.get('university', 'Hochschule Schmalkalden')}
- Skills: {personal_info.get('skills', 'Java, Python, SQL, HTML, JavaScript')}
- Sprachen: {personal_info.get('languages', 'Deutsch B2/C1, Englisch fließend')}

Format des Anschreibens:
[Name]
[Adresse]
[Email]
[Telefon]
[Datum]

[Unternehmen]

Sehr geehrte Damen und Herren,

[Absatz 1: Warum ich mich bewerbe - 3-4 Sätze]

[Absatz 2: Meine relevanten Fähigkeiten und Erfahrungen - 3-4 Sätze]

[Absatz 3: Abschluss und Einladung zum Gespräch - 2-3 Sätze]

Mit freundlichen Grüßen,

[Name]

Wichtige Regeln:
- Adresse und Kontaktdaten NUR am Anfang
- NIEMALS Adresse im Fließtext wiederholen
- Mit freundlichen Grüßen IMMER in einer eigenen Zeile
- Maximal 3 Absätze im Hauptteil
{memory_section}
{feedback_section}
"""
    else:
        prompt = f"""
Write a professional cover letter in English.

Position: {job['title']}
Company: {job['company']}
Description: {job['description'][:500]}

Applicant Details:
- Name: {personal_info.get('full_name', 'Anurag Kumar Pandey')}
- Address: {personal_info.get('address', 'Martin-Luther-Ring 38, 98574 Schmalkalden')}
- Email: {personal_info.get('email', 'anurag11122003@gmail.com')}
- Phone: {personal_info.get('phone', '+49 15563312651')}
- Degree: {personal_info.get('field_of_study', 'Informatik')}, {personal_info.get('university', 'Hochschule Schmalkalden')}
- Skills: {personal_info.get('skills', 'Java, Python, SQL, HTML, JavaScript')}
- Languages: {personal_info.get('languages', 'German B2/C1, English Fluent')}

Format:
[Name]
[Address]
[Email]
[Phone]
[Date]

[Company]

Dear Sir or Madam,

[Paragraph 1: Why I am applying - 3-4 sentences]

[Paragraph 2: My relevant skills - 3-4 sentences]

[Paragraph 3: Closing - 2-3 sentences]

Yours sincerely,

[Name]

Rules:
- Address and contact details ONLY at the top
- NEVER repeat address in body text
- Closing always on its own line
- Maximum 3 paragraphs
{memory_section}
{feedback_section}
"""
    return ask_ai(prompt)

# ─────────────────────────────────────────
# SAVE COVER LETTER AS PDF
# ─────────────────────────────────────────
def save_as_pdf(letter: str, job_title: str) -> str:
    clean_title = "".join(c for c in job_title if c.isalnum() or c in (' ', '-', '_'))[:40]
    date_str = datetime.now().strftime("%Y%m%d_%H%M")
    filename = f"{COVER_LETTER_DIR}/Anschreiben_{clean_title}_{date_str}.pdf"

    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        rightMargin=2.5*cm,
        leftMargin=2.5*cm,
        topMargin=2.5*cm,
        bottomMargin=2.5*cm
    )

    styles = getSampleStyleSheet()

    style_name = ParagraphStyle(
        'Name',
        parent=styles['Normal'],
        fontSize=13,
        leading=16,
        fontName='Helvetica-Bold',
        spaceAfter=3
    )

    style_details = ParagraphStyle(
        'Details',
        parent=styles['Normal'],
        fontSize=10,
        leading=13,
        fontName='Helvetica',
        spaceAfter=2
    )

    style_normal = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=11,
        leading=17,
        fontName='Helvetica',
        spaceAfter=10
    )

    style_closing = ParagraphStyle(
        'Closing',
        parent=styles['Normal'],
        fontSize=11,
        leading=17,
        fontName='Helvetica',
        spaceBefore=25,
        spaceAfter=35
    )

    style_signature = ParagraphStyle(
        'Signature',
        parent=styles['Normal'],
        fontSize=11,
        leading=17,
        fontName='Helvetica-Bold',
        spaceAfter=6
    )

    story = []
    lines = [line for line in letter.split('\n')]

    closing_keywords = [
        'mit freundlichen grüßen',
        'mit freundlichem gruß',
        'best regards',
        'kind regards',
        'yours sincerely',
        'hochachtungsvoll'
    ]

    # Detect header lines (first block before empty line)
    header_lines = []
    body_start = 0
    found_empty = False

    for i, line in enumerate(lines):
        if not found_empty:
            if line.strip() == '':
                found_empty = True
                body_start = i + 1
            else:
                header_lines.append(line.strip())
        else:
            break

    # Add header
    for i, line in enumerate(header_lines):
        if line:
            if i == 0:
                story.append(Paragraph(line, style_name))
            else:
                story.append(Paragraph(line, style_details))

    story.append(Spacer(1, 0.5*cm))

    # Add body
    body_lines = lines[body_start:]
    prev_was_empty = False

    for line in body_lines:
        stripped = line.strip()

        if not stripped:
            if not prev_was_empty:
                story.append(Spacer(1, 0.2*cm))
            prev_was_empty = True
            continue

        prev_was_empty = False

        # Closing line
        if any(kw in stripped.lower() for kw in closing_keywords):
            story.append(Paragraph(stripped, style_closing))
        # Signature (last non-empty line)
        elif stripped == personal_info.get('full_name', 'Anurag Kumar Pandey'):
            story.append(Paragraph(stripped, style_signature))
        # Normal body
        else:
            story.append(Paragraph(stripped, style_normal))

    doc.build(story)
    return filename

# ─────────────────────────────────────────
# APPLICATION TRACKER
# ─────────────────────────────────────────
def load_tracker() -> list:
    if os.path.exists(TRACKER_FILE):
        with open(TRACKER_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_application(job: dict, status: str = "interested", cover_letter: str = "", pdf_path: str = ""):
    tracker = load_tracker()
    tracker.append({
        'date': str(datetime.now()),
        'title': job['title'],
        'company': job['company'],
        'url': job['url'],
        'score': job['score'],
        'status': status,
        'cover_letter': cover_letter,
        'pdf_path': pdf_path
    })
    with open(TRACKER_FILE, 'w', encoding='utf-8') as f:
        json.dump(tracker, f, indent=2, ensure_ascii=False)
    print(f"✅ Saved to tracker!")

def show_tracker():
    tracker = load_tracker()
    print(f"\n{'='*60}")
    print(f"📋 YOUR APPLICATIONS — {len(tracker)} total")
    print(f"{'='*60}")
    if not tracker:
        print("No applications yet!")
        return
    for app in tracker:
        pdf = "📄 PDF ✅" if app.get('pdf_path') else "No PDF"
        print(f"📅 {app['date'][:10]} | ⭐{app['score']:3}/100 | {app['status'].upper():20} | {app['title'][:30]} | {pdf}")

# ─────────────────────────────────────────
# COVER LETTER REVIEW LOOP
# ─────────────────────────────────────────
def review_cover_letter(job: dict, language: str = "de") -> tuple:
    feedback = ""
    letter = ""

    while True:
        print(f"\n✍️  Generating cover letter...")
        letter = generate_cover_letter(job, language=language, feedback=feedback)

        print("\n" + "="*60)
        print("📄 YOUR COVER LETTER:")
        print("="*60)
        print(letter)
        print("="*60)

        print("\nWhat would you like to do?")
        print("  1 → Save as PDF ✅")
        print("  2 → Edit / Regenerate ✏️")
        print("  3 → Skip ❌")

        choice = input("\nYour choice (1/2/3): ").strip()

        if choice == "1":
            pdf_path = save_as_pdf(letter, job['title'])
            print(f"\n✅ PDF saved: {pdf_path}")
            return letter, pdf_path

        elif choice == "2":
            feedback = input("\n✏️  What should be changed?: ").strip()
            remember = input("💾 Remember this for future letters? (yes/no): ").strip()
            if remember.lower() == 'yes':
                save_memory(feedback)
            print("🔄 Regenerating...")

        elif choice == "3":
            print("⏭️  Skipped.")
            return letter, ""

        else:
            print("❌ Type 1, 2 or 3.")

# ─────────────────────────────────────────
# MAIN ANALYZE FUNCTION
# ─────────────────────────────────────────
def analyze_job_url(url: str, language: str = "de"):
    print("\n🤖 JOBBOT ANALYZING...\n")

    print("📥 Reading job page...")
    job = read_job_from_url(url)
    if not job:
        print("❌ Could not read job page.")
        return

    print("🧠 Scoring your match...")
    result = match_job_to_cv(job)

    print("\n" + "="*60)
    print("📋 JOB ANALYSIS RESULT")
    print("="*60)
    print(f"🏢 Job     : {result['title'][:60]}")
    print(f"🔗 URL     : {url}")
    print(f"⭐ Score   : {result['score']}/100")
    print(f"✅ Reason  : {result['reason']}")
    print(f"⚠️  Missing : {result['missing']}")
    print("="*60)

    if result['score'] >= 40:
        letter, pdf_path = review_cover_letter(result, language=language)
        if pdf_path:
            save = input("\n💾 Save to tracker? (yes/no): ")
            if save.lower() == 'yes':
                save_application(result, status="cover_letter_ready",
                               cover_letter=letter, pdf_path=pdf_path)
                show_tracker()
    else:
        print(f"\n⚠️  Score {result['score']}/100 — not a great match.")
        generate = input("✍️  Generate cover letter anyway? (yes/no): ")
        if generate.lower() == 'yes':
            letter, pdf_path = review_cover_letter(result, language=language)
            if pdf_path:
                save_application(result, status="low_match",
                               cover_letter=letter, pdf_path=pdf_path)
                show_tracker()

    print("\n🏁 Done!")

# ─────────────────────────────────────────
# RUN
# ─────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🤖 WELCOME TO JOBBOT")
    print("="*60)
    print("Commands:")
    print("  paste a job URL → analyze + cover letter + PDF")
    print("  tracker         → show all applications")
    print("  memory          → show learned preferences")
    print("  clearmemory     → reset learned preferences")
    print("  quit            → exit")
    print("="*60)

    while True:
        user_input = input("\n🔗 Job URL or command: ").strip()
        if user_input.lower() == 'quit':
            print("👋 Goodbye!")
            break
        elif user_input.lower() == 'tracker':
            show_tracker()
        elif user_input.lower() == 'memory':
            show_memory()
        elif user_input.lower() == 'clearmemory':
            delete_memory()
        elif user_input.startswith('http'):
            lang = input("🌍 Language? (de/en): ").strip()
            analyze_job_url(user_input, language=lang if lang in ['de', 'en'] else 'de')
        else:
            print("❌ Please paste a valid URL starting with https://")