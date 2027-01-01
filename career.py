import ipaddress
import re
from urllib.parse import urlsplit

SKILLS = {
    "Python": "Build a script that cleans a CSV and reports missing values.",
    "SQL": "Join two tables and summarise results with GROUP BY.",
    "Excel": "Create a pivot table and a lookup formula from sample data.",
    "Power BI": "Build a dashboard with filters and a calculated measure.",
    "Tableau": "Build a filterable dashboard and explain two findings.",
    "HTML": "Create an accessible form with labels and validation.",
    "CSS": "Make a layout work on a phone and a desktop.",
    "JavaScript": "Fetch JSON and render a searchable list.",
    "React": "Build a component with state, loading and error views.",
    "Docker": "Containerise a small app and document how to run it.",
    "AWS": "Draw a deployment plan covering storage, compute and permissions.",
    "Git": "Practise branching, reviewing a diff and resolving a merge conflict.",
    "Machine Learning": "Compare two classifiers on a held-out dataset.",
    "Communication": "Record a one-minute explanation of a project result.",
}
for name in "Java|C++|C#|TypeScript|Node.js|Angular|Vue|Go|Rust|Django|Flask|FastAPI|Kubernetes|Azure|GCP|Linux|MongoDB|PostgreSQL|MySQL|Pandas|NumPy|TensorFlow|PyTorch|NLP|Deep Learning|Data Analysis|Statistics|Figma|UI/UX|Canva|SEO|Digital Marketing|Content Writing|Sales|Accounting|Teamwork|Problem Solving".split("|"):
    SKILLS[name] = f"Practise {name} on a small example from the listed duties and document your result."
ALIASES = {"JavaScript": ["JS"], "React": ["React.js", "ReactJS"], "Node.js": ["NodeJS"],
           "Machine Learning": ["ML"], "AWS": ["Amazon Web Services"], "Power BI": ["PowerBI"],
           "Excel": ["MS Excel"], "Python": ["Python3", "Python 3"], "Problem Solving": ["problem-solving"],
           "Java": ["Core Java"], "Go": ["Golang"], "GCP": ["Google Cloud Platform"],
           "NLP": ["Natural Language Processing"], "SEO": ["Search Engine Optimization", "Search Engine Optimisation"],
           "PostgreSQL": ["Postgres"], "Kubernetes": ["K8s"], "Communication": ["communication skills"]}

SKILL_PATTERNS = {
    name: tuple(re.compile(r"(?<![\w+#])" + re.escape(term) + r"(?![\w+#])",
                           0 if term == "Go" else re.I)
                for term in [name, *ALIASES.get(name, [])])
    for name in SKILLS
}

# Only skip clear, local negation. Keep the original offer visible for ambiguous terms.
NEGATED_BEFORE = re.compile(
    r"\b(?:no (?:prior )?(?:experience|knowledge|skills?) (?:with|in|of)|"
    r"(?:do not|don['’]t) (?:know|use)|unfamiliar with)\s+$", re.I)
NEGATED_AFTER = re.compile(r"^\s*(?:is\s+)?(?:not required|not needed)\b", re.I)

def skills(text):
    return {
        name for name, patterns in SKILL_PATTERNS.items()
        if any(not NEGATED_BEFORE.search(text[max(0, hit.start()-60):hit.start()])
               and not NEGATED_AFTER.match(text[hit.end():hit.end()+40])
               for pattern in patterns for hit in pattern.finditer(text))
    }

def match(offer, resume):
    wanted, known = skills(offer), skills(resume)
    return sorted(wanted & known), sorted(wanted - known)


def graduation_check(offer, resume):
    def years(text):
        candidates = set()
        for sentence in re.split(r"[\n.!?;]", text):
            if re.search(r"\b(?:graduat(?:ion|ing|e|es)|batch|class of|pass(?:ing)? out)\b", sentence, re.I):
                candidates.update(re.findall(r"\b20[1-4]\d\b", sentence))
        return candidates
    expected, supplied = years(offer), years(resume)
    if not expected:
        return ""
    result = "Graduation years in offer: " + ", ".join(sorted(expected)) + ". "
    if not supplied:
        return result + "Check your graduation year against the listing."
    return result + ("A year also appears in your résumé." if supplied & expected else
                     "No matching year found. Check the accepted batches and date ranges.")

def domain(value):
    value = value.strip()
    try:
        parsed = urlsplit(value if "://" in value else "//" + value)
        host = (parsed.hostname or "").rstrip(".").encode("idna").decode().lower()
        if not re.fullmatch(r"(?:[a-z0-9][a-z0-9-]*\.)+[a-z0-9-]+", host):
            return ""
        return host.removeprefix("www.")
    except ValueError:
        return ""

def contacts(text, official=""):
    reference = domain(official)
    seen = set()
    for m in re.finditer(r"(?:https?://|www\.)[^\s<>]+|[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", text, re.I):
        raw = m[0].rstrip(".,;:!?)")
        if raw in seen:
            continue
        seen.add(raw)
        email = not re.match(r"(?:https?://|www\.)", raw, re.I)
        host = domain(raw.rsplit("@", 1)[-1] if email else raw)
        flags = []
        if not host:
            flags.append("Unreadable domain")
        if reference and host:
            flags.append("Matches supplied domain" if host == reference or host.endswith("." + reference)
                         else "Different from supplied domain")
        if email and host in {"gmail.com","yahoo.com","outlook.com","hotmail.com","proton.me"}:
            flags.append("Personal email provider")
        if not email:
            if raw.lower().startswith("http://"):
                flags.append("Unencrypted HTTP")
            if "@" in raw.split("://")[-1].split("/")[0]:
                flags.append("Embedded username can obscure the destination")
            if host in {"bit.ly","tinyurl.com","t.co","shorturl.at","is.gd"}:
                flags.append("Shortened link hides destination")
            try:
                ipaddress.ip_address(host)
                flags.append("Numeric host")
            except ValueError:
                pass
        if "xn--" in host:
            flags.append("International domain — check for similar-looking letters")
        yield ("Email" if email else "Link", host, flags or ["Confirm the domain independently"])

regional = [
    (r"पंजीकरण शुल्क|रजिस्ट्रेशन फीस|पैसे भेज|సొమ్ము పంప|రిజిస్ట్రేషన్ ఫీ|డబ్బు పంప", "Payment request", "Confirm any fee with the employer independently."),
    (r"ओटीपी|पासवर्ड|ఓటీపీ|పాస్‌వర్డ్", "Sensitive details", "Keep passwords and one-time codes private."),
    (r"बिना इंटरव्यू|बिना साक्षात्कार|ఇంటర్వ్యూ లేకుండా", "Selection without screening", "Check the selection process directly."),
]

def regional_terms(text):
    labels = {"Pay": r"वेतन|स्टाइपेंड|జీతం|స్టైపెండ్", "Skills": r"कौशल|योग्यता|నైపుణ్యాలు|అర్హత",
              "Location": r"स्थान|कार्यस्थल|ప్రదేశం|స్థానం", "Duration": r"अवधि|వ్యవధి"}
    for label, pattern in labels.items():
        for line in text.splitlines():
            if re.search(pattern, line):
                yield label, line
