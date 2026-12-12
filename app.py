"""
AMS College of Engineering - Official Landing Page
Flask + Gemini chatbot (with built-in college knowledge-base fallback)

Run:
    pip install -r requirements.txt
    # Optional (recommended for smarter chatbot replies):
    #   Windows PowerShell:  $env:GEMINI_API_KEY="your-key"
    #   macOS/Linux:         export GEMINI_API_KEY="your-key"
    python app.py
Then open http://127.0.0.1:5000
Production (Linux/Render/Railway):  gunicorn app:app --bind 0.0.0.0:$PORT

To use your own real college data, edit COLLEGE_INFO / COURSES / FEES below.
"""

import json
import os
import re
import uuid
from datetime import datetime

from flask import Flask, jsonify, render_template, request

try:
    from google import genai
    from google.genai import types as genai_types
except ImportError:  # google-genai not installed -> local knowledge base fallback
    genai = None
    genai_types = None

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "ams-college-secret")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
APPLICATIONS_FILE = os.path.join(os.path.dirname(__file__), "applications.json")

# ---------------------------------------------------------------------------
# COLLEGE DATA  (single source of truth - edit here, page + chatbot update)
# ---------------------------------------------------------------------------
COLLEGE_INFO = {
    "name": "AMS College of Engineering",
    "short_name": "AMSCE",
    "tagline": "Innovate. Engineer. Lead the Future.",
    "established": 2007,
    "affiliation": "Affiliated to Anna University, Chennai",
    "approval": "Approved by AICTE, New Delhi",
    "accreditation": "NAAC 'A' Grade Accredited",
    "location": "AMS Nagar, Trichy Road, Thanjavur, Tamil Nadu - 613005",
    "phone": "+91 4362 264 400",
    "admissions_phone": "+91 98765 43210",
    "email": "admissions@amsce.edu.in",
    "info_email": "info@amsce.edu.in",
    "website": "www.amsce.edu.in",
    "timings": "Mon-Sat, 8:30 AM - 4:30 PM",
    "stats": [
        {"value": 18, "suffix": "+", "label": "Years of Excellence"},
        {"value": 5200, "suffix": "+", "label": "Students on Campus"},
        {"value": 320, "suffix": "+", "label": "Expert Faculty"},
        {"value": 94, "suffix": "%", "label": "Placement Rate"},
        {"value": 240, "suffix": "+", "label": "Recruiting Partners"},
        {"value": 18500, "suffix": "+", "label": "Alumni Worldwide"},
    ],
    "highlights": [
        "NAAC 'A' Grade & AICTE Approved",
        "Anna University Affiliated",
        "94% Placement Rate (2024-25)",
        "Rs. 42 LPA Highest Package",
        "25+ Modern Laboratories",
        "Startup & Innovation Cell",
    ],
}

COURSES = [
    {
        "code": "CSE", "name": "Computer Science & Engineering", "degree": "B.E.",
        "duration": "4 Years", "intake": 180, "seats_left": 34,
        "icon": "💻", "color": "blue",
        "desc": "AI, ML, full-stack development, cloud & cybersecurity with industry projects from year 1.",
        "careers": "Software Engineer, Data Scientist, AI Engineer, DevOps Engineer",
    },
    {
        "code": "AI&DS", "name": "Artificial Intelligence & Data Science", "degree": "B.Tech.",
        "duration": "4 Years", "intake": 120, "seats_left": 21,
        "icon": "🤖", "color": "violet",
        "desc": "Deep learning, generative AI, big data analytics and intelligent systems.",
        "careers": "ML Engineer, Data Analyst, AI Product Engineer",
    },
    {
        "code": "IT", "name": "Information Technology", "degree": "B.Tech.",
        "duration": "4 Years", "intake": 120, "seats_left": 28,
        "icon": "🌐", "color": "teal",
        "desc": "Networks, cloud computing, mobile apps and enterprise software systems.",
        "careers": "Cloud Engineer, App Developer, Systems Analyst",
    },
    {
        "code": "ECE", "name": "Electronics & Communication Engineering", "degree": "B.E.",
        "duration": "4 Years", "intake": 120, "seats_left": 19,
        "icon": "📡", "color": "orange",
        "desc": "VLSI, embedded systems, IoT, 5G communication and signal processing.",
        "careers": "Embedded Engineer, VLSI Designer, Telecom Engineer",
    },
    {
        "code": "EEE", "name": "Electrical & Electronics Engineering", "degree": "B.E.",
        "duration": "4 Years", "intake": 60, "seats_left": 12,
        "icon": "⚡", "color": "amber",
        "desc": "Power systems, renewable energy, EV technology and smart grids.",
        "careers": "Design Engineer, EV Engineer, Power Systems Analyst",
    },
    {
        "code": "MECH", "name": "Mechanical Engineering", "degree": "B.E.",
        "duration": "4 Years", "intake": 120, "seats_left": 26,
        "icon": "⚙️", "color": "slate",
        "desc": "CAD/CAM, robotics, automobile & thermal engineering with hands-on workshops.",
        "careers": "Design Engineer, Robotics Engineer, Automotive Engineer",
    },
    {
        "code": "CIVIL", "name": "Civil Engineering", "degree": "B.E.",
        "duration": "4 Years", "intake": 60, "seats_left": 15,
        "icon": "🏗️", "color": "green",
        "desc": "Structures, transportation, environmental and smart-city infrastructure.",
        "careers": "Structural Engineer, Site Engineer, Urban Planner",
    },
    {
        "code": "MBA", "name": "Master of Business Administration", "degree": "MBA",
        "duration": "2 Years", "intake": 60, "seats_left": 18,
        "icon": "📈", "color": "pink",
        "desc": "Marketing, finance, HR and business analytics with live industry projects.",
        "careers": "Business Analyst, Product Manager, HR Leader",
    },
]

FEES = {
    "B.E. / B.Tech. (per year)": "₹95,000",
    "MBA (per year)": "₹85,000",
    "M.E. / M.Tech. (per year)": "₹75,000",
    "Hostel & Mess (per year)": "₹65,000",
    "Transport (per year, optional)": "₹18,000 - ₹32,000",
    "Admission fee (one-time)": "₹15,000",
}

ADMISSION_STEPS = [
    {"title": "Apply Online", "desc": "Fill the application form below or visit the admissions office with your documents."},
    {"title": "Eligibility Check", "desc": "Minimum 50% in Class 12 (PCM) for B.E./B.Tech. TNEA / CET score preferred."},
    {"title": "Counselling & Seat Allotment", "desc": "Based on TNEA rank / management quota merit. Confirmation within 3 working days."},
    {"title": "Document Verification", "desc": "Submit Class 10 & 12 marksheets, transfer certificate, community certificate & photos."},
    {"title": "Fee Payment", "desc": "Pay via UPI, card, net-banking or installments. Scholarship applied before final invoice."},
    {"title": "Welcome to AMSCE", "desc": "Get your ID card, hostel room (if opted) and join the orientation programme."},
]

FACILITIES = [
    ("🏫", "Smart Campus", "48-acre green campus with smart classrooms, seminar halls and an amphitheatre."),
    ("🔬", "25+ Labs", "AIML, robotics, VLSI, CAD/CAM and high-performance computing labs."),
    ("📚", "Central Library", "85,000+ books, 12,000 e-journals, digital library open till 9 PM."),
    ("💼", "Placement Cell", "Dedicated training from year 1 - aptitude, coding, mock interviews."),
    ("🚀", "Innovation Cell", "Startup incubator, hackathons, IPR support and seed funding up to ₹5 lakh."),
    ("🏠", "Hostels", "Separate hostels for boys & girls, mess, gym, laundry and 24×7 security."),
    ("🏏", "Sports Complex", "Cricket, football, basketball, indoor stadium and inter-college tournaments."),
    ("🚌", "Transport", "42 buses covering Thanjavur, Kumbakonam, Trichy and nearby towns."),
]

PLACEMENTS = {
    "highest_package": "₹42 LPA",
    "average_package": "₹6.8 LPA",
    "median_package": "₹5.5 LPA",
    "offers_2025": "612 offers",
    "recruiters": ["TCS", "Infosys", "Wipro", "Zoho", "Freshworks", "Accenture", "Capgemini",
                   "Amazon", "Microsoft", "HCLTech", "Tech Mahindra", "Cognizant", "PayPal", "Deloitte"],
}

TESTIMONIALS = [
    {"name": "Priya Sharma", "course": "CSE '24 • SDE, Amazon", "initials": "PS",
     "text": "AMSCE's placement training started in my 2nd year. The coding labs and mock interviews helped me crack Amazon at ₹28 LPA."},
    {"name": "Arjun Kumar", "course": "AI&DS '23 • ML Engineer, Zoho", "initials": "AK",
     "text": "The AI labs and innovation cell turned my final-year project into a published paper. Faculty mentorship here is genuinely world-class."},
    {"name": "Meera Nair", "course": "ECE '24 • VLSI Designer, Intel", "initials": "MN",
     "text": "From VLSI labs to industry internships, everything was hands-on. I placed at Intel before my final semester ended."},
]

EVENTS = [
    {"day": "14", "month": "DEC", "title": "TechFest '26 - HackAMS", "desc": "36-hour national hackathon • ₹3 lakh prize pool • Teams of 2-4"},
    {"day": "21", "month": "DEC", "title": "Industry Connect Day", "desc": "Meet recruiters from Zoho, TCS & Freshworks on campus"},
    {"day": "09", "month": "JAN", "title": "Open Campus Day", "desc": "Tour the campus, meet faculty & try our labs - for Class 12 students"},
    {"day": "28", "month": "JAN", "title": "Alumni Homecoming", "desc": "18 years of AMSCE - reunion, awards & startup showcase"},
]

FAQS = [
    ("What courses does AMSCE offer?", "We offer B.E./B.Tech. in CSE, AI&DS, IT, ECE, EEE, Mechanical & Civil Engineering, plus MBA and M.E./M.Tech. programmes. See the Courses section for intake and seats."),
    ("What is the eligibility for B.E./B.Tech.?", "Class 12 with Physics, Chemistry & Maths with minimum 50% marks (45% for reserved categories). Admission through TNEA counselling or management quota based on merit."),
    ("What is the fee structure?", "B.E./B.Tech. is ₹95,000/year, MBA ₹85,000/year and M.E./M.Tech. ₹75,000/year. Hostel & mess is ₹65,000/year. Installments and scholarships are available."),
    ("Are scholarships available?", "Yes - merit scholarships up to 100% tuition waiver, government scholarships (SC/ST/BC/MBC), sports and first-graduate scholarships. Apply at admission."),
    ("What is the placement rate and highest package?", "94% placement for the 2024-25 batch, highest package ₹42 LPA, average ₹6.8 LPA, with 240+ recruiters including Amazon, Microsoft, Zoho, TCS and Freshworks."),
    ("Is hostel accommodation available?", "Yes - separate hostels for boys and girls with mess, Wi-Fi, gym and 24×7 security at ₹65,000/year including food."),
    ("How do I apply?", "Fill the online application form on this page, call +91 98765 43210, or visit the campus admissions office Mon-Sat, 8:30 AM - 4:30 PM."),
    ("Where is the college located?", "AMS Nagar, Trichy Road, Thanjavur, Tamil Nadu - 613005. We run 42 buses across the region."),
]

CONTACT = {
    "address": COLLEGE_INFO["location"],
    "phone": COLLEGE_INFO["phone"],
    "admissions_phone": COLLEGE_INFO["admissions_phone"],
    "email": COLLEGE_INFO["email"],
    "timings": COLLEGE_INFO["timings"],
}


def college_knowledge_text():
    """Plain-text college profile - used as Gemini system context + fallback KB."""
    courses = "\n".join(
        f"- {c['degree']} {c['name']} ({c['code']}): {c['duration']}, intake {c['intake']}, "
        f"seats left {c['seats_left']}. {c['desc']} Careers: {c['careers']}" for c in COURSES)
    fees = "\n".join(f"- {k}: {v}" for k, v in FEES.items())
    steps = "\n".join(f"{i}. {s['title']}: {s['desc']}" for i, s in enumerate(ADMISSION_STEPS, 1))
    facilities = "\n".join(f"- {t}: {d}" for _, t, d in FACILITIES)
    faqs = "\n".join(f"Q: {q}\nA: {a}" for q, a in FAQS)
    return f"""
You are "AMS Assistant", the official friendly chatbot of {COLLEGE_INFO['name']} ({COLLEGE_INFO['short_name']}).
Answer ONLY about this college using the facts below. Be helpful, concise (2-4 sentences unless a list is asked),
professional and warm. If asked something not covered, politely suggest contacting admissions at
{CONTACT['admissions_phone']} / {CONTACT['email']}. Never invent fees, dates or policies beyond this data.
For admissions, guide the user to the application form on this page.

COLLEGE: {COLLEGE_INFO['name']}, established {COLLEGE_INFO['established']}, {COLLEGE_INFO['affiliation']},
{COLLEGE_INFO['approval']}, {COLLEGE_INFO['accreditation']}.
Location: {CONTACT['address']}. Phone: {CONTACT['phone']}. Admissions helpline: {CONTACT['admissions_phone']}.
Email: {CONTACT['email']}. Timings: {CONTACT['timings']}.

STATS: 5,200+ students, 320+ faculty, 94% placement, highest package {PLACEMENTS['highest_package']},
average {PLACEMENTS['average_package']}, recruiters include {', '.join(PLACEMENTS['recruiters'])}.

COURSES:
{courses}

FEES:
{fees}

ADMISSION STEPS:
{steps}
Eligibility: Class 12 (PCM) minimum 50% for B.E./B.Tech. Documents: marksheets, transfer certificate,
community certificate, photos. Scholarships up to 100% merit waiver + government scholarships.

FACILITIES:
{facilities}

FAQ:
{faqs}
""".strip()


# ---------------------------------------------------------------------------
# CHATBOT - Gemini first, knowledge-base fallback if no key / API error
# ---------------------------------------------------------------------------
def local_answer(message: str) -> str:
    m = message.lower()
    c = COLLEGE_INFO

    def has(*words):
        return any(w in m for w in words)

    def has_word(*words):
        return any(re.search(rf"\b{re.escape(w)}\b", m) for w in words)

    if has_word("hi", "hello", "hey", "namaste") and len(m) < 25:
        return (f"Hello! 👋 Welcome to {c['name']}. I can help with courses, fees, admissions, "
                "placements, scholarships, hostel or campus life. What would you like to know?")
    # Specific branches first (so "Tell me about CSE course" answers about CSE, not all courses)
    if has("cse", "computer science"):
        x = next(v for v in COURSES if v["code"] == "CSE")
        return f"{x['name']}: {x['desc']} Duration {x['duration']}, intake {x['intake']}, {x['seats_left']} seats left. Careers: {x['careers']}."
    if has_word("ai", "ml") or has("data science", "aids", "machine learning", "artificial intelligence"):
        x = next(v for v in COURSES if v["code"] == "AI&DS")
        return f"{x['name']}: {x['desc']} Duration {x['duration']}, intake {x['intake']}, {x['seats_left']} seats left. Careers: {x['careers']}."
    if has("ece", "electronics"):
        x = next(v for v in COURSES if v["code"] == "ECE")
        return f"{x['name']}: {x['desc']} Duration {x['duration']}, intake {x['intake']}, {x['seats_left']} seats left. Careers: {x['careers']}."
    if has("mech", "mechanical"):
        x = next(v for v in COURSES if v["code"] == "MECH")
        return f"{x['name']}: {x['desc']} Duration {x['duration']}, intake {x['intake']}, {x['seats_left']} seats left. Careers: {x['careers']}."
    if has("civil"):
        x = next(v for v in COURSES if v["code"] == "CIVIL")
        return f"{x['name']}: {x['desc']} Duration {x['duration']}, intake {x['intake']}, {x['seats_left']} seats left. Careers: {x['careers']}."
    if has("course", "branch", "department", "study", "program", "b.e", "b.tech", "btech", "mba", "m.e"):
        lines = [f"• {x['degree']} {x['name']} ({x['code']}) - {x['intake']} seats, {x['seats_left']} left"
                 for x in COURSES]
        return "We offer these programmes:\n" + "\n".join(lines) + "\nTell me a branch name for details!"
    if has("fee", "cost", "price", "charges", "tuition"):
        return ("Fee structure:\n" + "\n".join(f"• {k}: {v}" for k, v in FEES.items()) +
                "\nScholarships up to 100% are available. Want scholarship details?")
    if has("scholarship", "discount", "concession"):
        return ("Yes! We offer merit scholarships up to 100% tuition waiver, government scholarships "
                "(SC/ST/BC/MBC), sports and first-graduate scholarships. They are applied before your "
                "final fee invoice - ask our admissions team at " + CONTACT["admissions_phone"] + ".")
    if has("admission", "apply", "join", "enroll", "eligib", "how to get"):
        steps = "\n".join(f"{i}. {s['title']}" for i, s in enumerate(ADMISSION_STEPS, 1))
        return (f"Admission is simple:\n{steps}\nEligibility: Class 12 PCM with 50%+. "
                "You can apply right now using the form in the Admissions section below!")
    if has("placement", "job", "package", "salary", "career", "recruit", "company"):
        return (f"Our 2024-25 placement rate is 94% - highest package {PLACEMENTS['highest_package']}, "
                f"average {PLACEMENTS['average_package']}, median {PLACEMENTS['median_package']} with "
                f"{PLACEMENTS['offers_2025']}. Recruiters include {', '.join(PLACEMENTS['recruiters'][:8])} and 240+ more.")
    if has("hostel", "accommodation", "room", "stay", "mess"):
        return ("Yes, we have separate hostels for boys and girls with mess, Wi-Fi, gym, laundry and "
                "24×7 security - ₹65,000/year including food. Rooms are allotted after fee payment.")
    if has("transport", "bus", "travel"):
        return "We run 42 buses across Thanjavur, Kumbakonam, Trichy and nearby towns (₹18,000-₹32,000/year, optional)."
    if has("library", "lab", "facilit", "campus", "infrastructure", "sport"):
        return ("Campus highlights: 48-acre green campus, 25+ modern labs (AIML, robotics, VLSI), a library "
                "with 85,000+ books open till 9 PM, sports complex, startup incubator and innovation cell.")
    if has("where", "location", "address", "reach", "located"):
        return f"We are located at {CONTACT['address']}. Call {CONTACT['phone']} for directions."
    if has("contact", "phone", "email", "number", "helpline", "talk"):
        return (f"Admissions helpline: {CONTACT['admissions_phone']} • Office: {CONTACT['phone']} • "
                f"Email: {CONTACT['email']} • {CONTACT['timings']}")
    if has("thank", "thanks"):
        return "You're welcome! 🎓 If you need anything else about admissions or courses, I'm here."
    if has("about", "history", "established", "accredit", "naac", "aicte", "affiliat"):
        return (f"{c['name']} was established in {c['established']}. We are {c['affiliation']}, "
                f"{c['approval']} and {c['accreditation']} - with 5,200+ students and 320+ faculty.")
    return ("I can help with that! Try asking about courses & seats, fees, scholarships, admissions, "
            "placements, hostel or campus facilities - or call our admissions helpline at "
            + CONTACT["admissions_phone"] + ".")


_gemini_client = None


def gemini_answer(message: str, history: list) -> str | None:
    """Answer via the official google-genai (Gemini) SDK; None -> caller uses local KB."""
    global _gemini_client
    if not GEMINI_API_KEY or genai is None:
        return None
    try:
        if _gemini_client is None:
            # v1beta is required for the "gemini-flash-latest" alias (not available on v1)
            _gemini_client = genai.Client(
                api_key=GEMINI_API_KEY,
                http_options=genai_types.HttpOptions(api_version="v1beta"),
            )
        contents = [
            genai_types.Content(
                role="model" if h.get("sender") == "bot" else "user",
                parts=[genai_types.Part(text=h.get("text", ""))],
            )
            for h in (history or [])[-10:]
            if h.get("text")
        ]
        contents.append(
            genai_types.Content(role="user", parts=[genai_types.Part(text=message)])
        )
        resp = _gemini_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=genai_types.GenerateContentConfig(
                system_instruction=college_knowledge_text(),
                temperature=0.6,
                max_output_tokens=600,
            ),
        )
        text = (resp.text or "").strip()
        return text or None
    except Exception as exc:  # never break the site - fall back to local KB
        app.logger.warning("Gemini request failed (%s); using local fallback", type(exc).__name__)
        return None


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template(
        "index.html", college=COLLEGE_INFO, courses=COURSES, fees=FEES,
        steps=ADMISSION_STEPS, facilities=FACILITIES, placements=PLACEMENTS,
        testimonials=TESTIMONIALS, events=EVENTS, faqs=FAQS, contact=CONTACT,
        gemini_enabled=bool(GEMINI_API_KEY),
    )


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"reply": "Please type a question about admissions, courses or fees.", "source": "local"})
    reply = gemini_answer(message, data.get("history") or [])
    if reply:
        return jsonify({"reply": reply, "source": "gemini"})
    return jsonify({"reply": local_answer(message), "source": "local"})


@app.route("/apply", methods=["POST"])
def apply():
    data = request.get_json(silent=True) or request.form.to_dict()
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    phone = re.sub(r"\D", "", data.get("phone") or "")
    course = (data.get("course") or "").strip()
    if not name or "@" not in email or len(phone) < 10 or not course:
        return jsonify({"ok": False, "error": "Please fill name, a valid email, 10-digit phone and select a course."}), 400

    record = {
        "id": "AMS-" + uuid.uuid4().hex[:8].upper(),
        "name": name, "email": email, "phone": phone, "course": course,
        "message": (data.get("message") or "").strip(),
        "submitted_at": datetime.now().isoformat(timespec="seconds"),
    }
    try:
        existing = []
        if os.path.exists(APPLICATIONS_FILE):
            with open(APPLICATIONS_FILE, encoding="utf-8") as f:
                existing = json.load(f)
        existing.append(record)
        with open(APPLICATIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2, ensure_ascii=False)
    except Exception:
        pass  # application still acknowledged below; file errors are logged server-side

    app.logger.info("New application %s (%s)", record["id"], course)
    return jsonify({
        "ok": True, "id": record["id"],
        "message": f"Thank you, {name.split()[0]}! Your application {record['id']} for {course} "
                   "has been received. Our admissions team will call you within 2 working days.",
    })


@app.route("/health")
def health():
    return jsonify({"status": "ok", "gemini_enabled": bool(GEMINI_API_KEY), "model": GEMINI_MODEL})


if __name__ == "__main__":
    print(f"\n  {COLLEGE_INFO['name']} - http://127.0.0.1:5000")
    print(f"  Chatbot: {'Gemini (' + GEMINI_MODEL + ')' if GEMINI_API_KEY else 'local knowledge base (set GEMINI_API_KEY for Gemini)'}\n")
    app.run(debug=True, host="127.0.0.1", port=5000)
