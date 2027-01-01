import re
from career import regional
from math import fsum

samples=[
"Software Development Engineer Intern — Amazon (Job ID 10572995)\n\nAmazon is recruiting students graduating in 2027 for a six-month, in-person software engineering internship in India. Interns work with a manager and mentor on software projects. Applicants should know computer science fundamentals and a programming language such as Python, Java, or C++. The posting lists possible locations including Hyderabad and Bengaluru and directs candidates to apply through Amazon’s careers page.",
"Congratulations! You have been selected for a remote Data Analyst internship at Example Career Services. No interview or experience is required. You can earn ₹5,000 per day by completing simple online tasks. To confirm your position, pay a ₹999 registration fee today. You must also send a copy of your ID and your bank account details before we issue the appointment letter."
]
rules=[
(r"\b(?:pay|transfer|deposit|send|submit)\b.{0,46}?(?:₹|rs\.?\s*\d|inr\s*\d|registration fee|security deposit|training fee|processing fee)|(?:registration fee|security deposit|training fee)\s+(?:is )?(?:mandatory|required)","Payment request","Pause before paying. Confirm the hiring process with the employer directly."),
(r"\b(?:share|send|provide|submit|give)\b.{0,75}?\b(?:otp|password|upi pin|bank (?:account )?details|aadhaar)\b","Sensitive details","Keep passwords, PINs and one-time codes private. Verify the recipient before sharing documents."),
(r"\b(?:no interview|without (?:an )?interview|guaranteed selection)\b","Selection without screening","Confirm who is hiring and how candidates are assessed.")]
rules.extend([
    (r"\b(?:recharge|top up|deposit money|buy credits)\b.{0,55}\b(?:tasks?|commissions?|earnings?|withdraw|unlock)\b",
     "Task scam", "Check whether you must spend money to unlock work or withdraw earnings."),
    (r"\b(?:install|download)\b.{0,50}\b(?:anydesk|teamviewer|remote desktop|apk)\b",
     "Remote access or app installation", "Check software requests with the employer’s IT team before installing anything."),
])
categories = {"Payment request": "Advance fees", "Sensitive details": "Identity or account theft",
              "Selection without screening": "Unverified selection"}

fields = [
    ("Email", r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", "Compare the domain after @ with the employer’s published domain."),
    ("Website", r"(?:https?://|www\.)[^\s<>()]+", "Find the company independently and compare the exact domain."),
    ("Phone", r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)", "Confirm Indian contact numbers through the company’s main office."),
    ("Amounts", r"(?:₹|\$|£|€|\b(?:inr|usd|rs\.?))\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:lpa|lakhs?|crores?|k)\b)?(?:\s*(?:/|per )\s*(?:day|hour|month|year))?", "Distinguish promised pay from charges. Confirm currency and pay frequency."),
    ("Work setup", r"\b(?:remote|hybrid|on[- ]site|work from home|in[- ]person)\b", "Confirm location, working hours and equipment arrangements."),
    ("Contract", r"\b(?:internship|full[- ]time|part[- ]time|freelance|contractual|permanent)\b", "Ask for written terms and start and end dates."),
    ("Job reference", r"\b(?:job|requisition|posting)\s*(?:id|number|no\.?|#)[: #\-]*[a-z0-9_-]*\d[a-z0-9_-]*", "Look up this reference on the official careers page."),
]

def details(text):
    for label, pattern, tip in fields:
        values = list(dict.fromkeys(v.rstrip(".,;:") for v in re.findall(pattern, text, re.I)))
        if values:
            yield label, values, tip

sections = {
    "Role and employer": r"role|position|company|employer|job title|designation|internship title|organization",
    "What you’ll do": r"responsibilities|duties|tasks|job description|what you.ll do|key responsibilities|scope of work",
    "Who can apply": r"eligibility|who can apply|eligible candidates|education|eligibility criteria",
    "Skills and experience": r"requirements|skills|skills required|required skills|qualifications|experience|prerequisites|technical skills|minimum qualifications|preferred qualifications",
    "Pay and benefits": r"stipend|pay|salary|compensation|perks|benefits|what we offer|perks and benefits",
    "Location and schedule": r"location|duration|work mode|start date|hours|schedule|working hours|work location",
    "How to apply": r"apply|how to apply|application process|deadline|apply by|last date|application deadline",
}
clues = [
    r"\b(?:intern|hiring|position|role|vacancy|recruiting|internship opportunity)\b",
    r"\b(?:you will|you.ll|interns? (?:will|work|assist)|responsible for|develop|build|design|collaborate|maintain|assist|support|analyse|analyze|manage|create|implement|test|conduct)\b",
    r"\b(?:students?|graduates?|graduating|eligible|enrolled|freshers?|degree|bachelor|master|batch|cgpa|pursuing|b\.?tech)\b",
    r"\b(?:must know|should know|knowledge|skills?|proficien\w*|experience|familiar\w*|required|requirements|qualifications?|expertise|python|java|sql|excel|javascript)\b",
    r"\b(?:stipend|paid|unpaid|salary|benefits?|perks?|certificate|mentorship|compensation|allowance|ppo|inr|usd)\b|[₹$£€]\s*\d",
    r"\b(?:locations?|based in|remote|hybrid|on[- ]site|in[- ]person|work from home|months?|weeks?|hours?|duration|starts?|part[- ]time|full[- ]time)\b",
    r"\b(?:apply|application deadline|applications close|submit your|send your|last date)\b",
]

def opportunity_summary(text):
    """Group original English excerpts. Preserve bullet lists under their headings."""
    groups = {name: [] for name in sections}
    active = None
    for raw in text.splitlines():
        line = raw.strip(" \t•*-#")
        if not line:
            active = None
            continue
        heading = next((name for name, pattern in sections.items()
                        if re.match(rf"^(?:{pattern})\s*(?:$|[:–—-])", line, re.I)), None)
        if heading:
            active = heading
            if re.search(r"[:–—-]\s*\S", line):
                groups[heading].append(line)
                active = None
            continue
        if active and (raw.lstrip().startswith(("•", "-", "*")) or len(line.split()) <= 5):
            groups[active].append(line)
            continue
        for sentence in re.split(r"(?<=[.!?])\s+|;\s+", line):
            matched = [name for name, pattern in zip(sections, clues)
                       if re.search(pattern, sentence, re.I)]
            if active and not matched:
                matched = [active]
            if len(matched) > 1 and "Role and employer" in matched and groups["Role and employer"]:
                matched.remove("Role and employer")
            for name in matched:
                groups[name].append(sentence)
    return {key: list(dict.fromkeys(values)) for key, values in groups.items()}

def inspect_offer(bundle,text):
    vec,model,cal,report=bundle
    notes=[]
    for pattern,title,advice in rules + regional:
        for line in re.split(r"(?<=[.!?])\s+|\n\s*\n",text):
            line = " ".join(line.split())
            match=re.search(pattern,line,re.I)
            if match and not re.search(r"(?:never|do not|don't|won't|not required to|no need to|will not|not to)\s+(?:ever\s+)?$",line[:match.start()],re.I):
                notes.append((title,line,advice))
                break
    x=vec.transform([text])
    score=float(cal.predict_proba(model.decision_function(x)[:,None])[0,1])
    # Exact interventional SHAP for affine log odds with a zero TF-IDF reference.
    slope = cal.coef_[0,0]
    base = float(model.intercept_[0]*slope + cal.intercept_[0])
    weights=x.data*model.coef_[0,x.indices]*slope
    features=list(zip(vec.get_feature_names_out()[x.indices],weights))
    parts=[sorted([(str(w),float(v)) for w,v in features if v*s>0],key=lambda a:-abs(a[1]))[:5] for s in (1,-1)]
    regional_letters = len(re.findall(r"[\u0900-\u097f\u0c00-\u0c7f]", text))
    weak=x.nnz<6 or len(text.split())<12 or regional_letters > len(re.findall("[a-zA-Z]", text))
    other = fsum(weights) - fsum(v for group in parts for _,v in group)
    return (None if weak else score),notes,parts,base,other
