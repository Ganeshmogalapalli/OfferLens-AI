import streamlit as st
from hashlib import sha256
from html import escape
from urllib.parse import quote_plus
from career import SKILLS, contacts, domain, match, graduation_check
from documents import extract
from engine import details, inspect_offer, opportunity_summary


def submitted(key, clicked, *inputs):
    fingerprint = tuple(sha256(value.encode()).digest() for value in inputs)
    if clicked:
        st.session_state[key + "_inputs"] = fingerprint
    return st.session_state.get(key + "_inputs") == fingerprint


def reuse_offer(offer, key, label):
    if offer.strip():
        st.button(label, key=key + "_reuse",
                  on_click=st.session_state.update, args=({key: offer},))


def contact_review(text, report):
    st.markdown("#### Check the employer")
    st.caption("Find the employer independently. Compare its official website with the domains in the offer.")
    company = st.text_input("Company name", max_chars=100, placeholder="Employer name only")
    if company.strip():
        st.link_button("Search for the official careers page ↗",
                       "https://www.google.com/search?q=" + quote_plus(company.strip() + " official careers"))
    official = st.text_input("Official company domain", placeholder="example.com")
    if official and not domain(official):
        st.warning("Enter a domain such as example.com.")
    rows = list(contacts(text, official))
    if not rows:
        st.caption("No email address or web link detected.")
    for kind, host, flags in rows:
        line = f"{kind} · {host or 'Unknown'} — " + " / ".join(flags)
        st.text(line)
        report.append(line)
    st.caption("Domain checks are based on spelling. They cannot verify the sender, ownership or destination after redirects.")


def clear_resume():
    st.session_state.resume = ""
    st.session_state.resume_version = st.session_state.get("resume_version", 0) + 1
    st.session_state.pop("skills_inputs", None)


def interview_checklist(offer, resume, matched, missing):
    prompts = [f"Choose a project where you used {skill}. Explain what you did and what happened."
               for skill in matched[:3]]
    prompts += [f"Prepare to explain what you know about {skill} and how you would learn it."
                for skill in missing[:2]]
    prompts += ["Prepare a short answer about why this role interests you.",
                "Ask what you would work on in the first few weeks and who would guide you."]
    key = sha256((offer + "\0" + resume).encode()).hexdigest()[:16]
    with st.expander("Get ready for the interview"):
        st.caption("Use these prompts to practise with examples from your own experience.")
        for index, prompt in enumerate(prompts):
            st.checkbox(prompt, key=f"interview_{key}_{index}")
    return prompts


def career_view(offer):
    left, right = st.columns(2, gap="large")
    with left, st.container(border=True, key="career_input"):
        st.subheader("Your experience")
        st.caption("Paste the job description and your skills. Remove personal information from your résumé.")
        reuse_offer(offer, "skills_offer", "Copy job description from Check offer")
        with st.expander("Import a résumé"):
            file = st.file_uploader("Résumé PDF or image", type=["pdf","png","jpg","jpeg"],
                                    key=f"cv_{st.session_state.get('resume_version',0)}", max_upload_size=10)
            if file and st.button("Replace résumé text from file"):
                try:
                    content, missing = extract(file.getvalue(), file.name)
                    if content.strip():
                        st.session_state.resume = content
                        st.caption("Review the extracted text before relying on the match.")
                    else:
                        st.warning("No readable text. Paste your skills below.")
                    if missing:
                        st.warning(f"Unread pages: {missing}")
                except Exception:
                    st.error("Couldn’t read the résumé. Try pasted text or an unlocked PDF.")
        with st.form("skills_form"):
            offer = st.text_area("Job description", key="skills_offer", height=140)
            resume = st.text_area("Résumé or skills", key="resume", height=160,
                                  placeholder="Python, Excel, SQL … or paste your experience")
            clicked = st.form_submit_button("Check skills", type="primary", width="stretch")
        checked = submitted("skills", clicked, offer, resume)
        st.button("Clear résumé", on_click=clear_resume)
    with right, st.container(border=True, key="career_review"):
        st.subheader("Skill review")
        st.caption("Review skills mentioned in the listing. Confirm which are required, preferred or alternatives.")
        if not offer.strip():
            st.info("Add a job description to begin.")
            return
        overview = opportunity_summary(offer)
        for field in ("Who can apply", "Skills and experience"):
            if overview[field]:
                st.markdown("**" + field + "**")
                st.text("\n".join(overview[field]))
        if not resume.strip():
            st.info("Add your skills to see matches and practice ideas.")
            return
        if not checked:
            st.info("Select Check skills to review this offer and résumé.")
            return
        graduation = graduation_check(offer, resume)
        if graduation:
            st.info(graduation)
        have, missing = match(offer, resume)
        total = len(have) + len(missing)
        if not total:
            st.info("No supported skills found in the offer. Compare the requirements manually.")
            return
        st.metric("Skill names found in both texts", f"{len(have)} of {total}", border=True)
        for label, names, empty in [
            ("Matched skills", have, "No matching skill names"),
            ("Skills to review", missing, "All recognised skills appear in both texts."),
        ]:
            content = ('<div class="skill-pills">' + ''.join(f"<span>{escape(name)}</span>" for name in names) + "</div>"
                       if names else f"<p>{escape(empty)}</p>")
            st.html(f'<article class="response-card"><strong>{label}</strong>{content}</article>')
        plan = [f"{name} — {SKILLS[name]}" for name in missing]
        if plan:
            st.markdown("#### Practice ideas")
            for idea in plan:
                st.text(idea)
        prompts = interview_checklist(offer, resume, have, missing)
        st.download_button("Download skill review", "\n".join([
            f"Skills found in both texts: {len(have)} of {total}", graduation,
            "Matched skills", ", ".join(have) or "None found",
            "Skills to review", ", ".join(missing) or "None found",
            "Practice ideas", *plan, "", "Interview checklist", *prompts]),
            "OfferLens-skills.txt", on_click="ignore")


def compare_view(first, get_model):
    st.caption("Paste both offers below. Add your résumé in Career match to see how your skills line up.")
    reuse_offer(first, "compare_a", "Copy Check offer text into Offer A")
    with st.form("compare_form"):
        a, b = st.columns(2)
        first = a.text_area("Offer A", key="compare_a", height=175, placeholder="Paste the first offer here")
        second = b.text_area("Offer B", key="compare_b", height=175, placeholder="Paste the second offer here")
        clicked = st.form_submit_button("Compare offers", type="primary", width="stretch")
    checked = submitted("comparison", clicked, first, second)
    if not checked:
        return
    if not (first.strip() and second.strip()):
        st.warning("Add text to both offers, then select Compare offers.")
        return
    resume = st.session_state.get("resume", "")
    try:
        model = get_model()
    except (OSError, ValueError, ImportError, EOFError):
        st.error("Analysis unavailable. Please try again later.")
        return
    records = []
    for offer in (first, second):
        score, notes, *_ = inspect_offer(model, offer)
        fields = {label: ", ".join(values) for label, values, _ in details(offer)}
        overview = opportunity_summary(offer)
        have, gap = match(offer, resume)
        records.append({
            "Fraud score": "Unavailable" if score is None else f"{score:.2%}",
            "Phrase warnings": ", ".join(n[0] for n in notes) or "None detected",
            "Skills in both texts": f"{len(have)} of {len(have)+len(gap)}" if resume.strip() and (have or gap) else "Unavailable",
            "Skills to review": (", ".join(gap) or ("None" if have else "Unavailable")) if resume.strip() else "Add a résumé",
            "Contact checks": "\n".join(f"{host} · {', '.join(flags)}" for _, host, flags in contacts(offer)),
            "Amounts (may include fees)": fields.get("Amounts"),
            "Work setup": fields.get("Work setup"),
            "Contract": fields.get("Contract"),
            **{key: "\n".join(values) for key, values in overview.items()},
        })
    st.caption("Compare the terms directly. A low score does not confirm authenticity.")
    lines = ["OfferLens comparison"]
    rows = ['<div class="comparison-row comparison-head"><span>Details</span><span>Offer A</span><span>Offer B</span></div>']
    for label in records[0]:
        cells = [f'<strong class="field">{escape(label)}</strong>']
        lines.append(label)
        for letter, record in zip("AB", records):
            value = record[label] or "Not identified"
            cells.append(f'<div class="value" aria-label="Offer {letter}">{escape(value)}</div>')
            lines.append(f"{letter}  ·  {value}")
        rows.append('<div class="comparison-row">' + ''.join(cells) + '</div>')
    st.html('<section class="comparison" aria-label="Offer comparison results">' + ''.join(rows) + '</section>')
    st.download_button("Download comparison", "\n".join(lines), "OfferLens-comparison.txt", on_click="ignore")
