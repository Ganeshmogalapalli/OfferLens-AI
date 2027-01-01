import streamlit as st
from hashlib import sha256
from urllib.parse import quote_plus
from career import SKILLS, contacts, domain, match, graduation_check
from documents import extract
from engine import details, inspect_offer, opportunity_summary


def submitted(label, key, *inputs):
    ready = all(value.strip() for value in inputs)
    fingerprint = tuple(sha256(value.encode()).digest() for value in inputs)
    if st.button(label, key=key, type="primary", width="stretch", disabled=not ready):
        st.session_state[key + "_inputs"] = fingerprint
    return ready and st.session_state.get(key + "_inputs") == fingerprint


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


def career_view(offer):
    left, right = st.columns(2, gap="large")
    with left, st.container(border=True):
        st.subheader("Your experience")
        st.caption("Use the offer from Check offer. Remove names, addresses and contact details from your résumé.")
        if offer.strip():
            st.text(offer.strip()[:150])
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
        resume = st.text_area("Résumé or skills", key="resume", height=200,
                              placeholder="Python, Excel, SQL … or paste your experience")
        run, clear = st.columns(2)
        with run:
            checked = submitted("Check skills", "skills", offer, resume)
        clear.button("Clear résumé", on_click=clear_resume, width="stretch")
    with right, st.container(border=True):
        st.subheader("Skill coverage")
        st.caption("Counts recognised skills mentioned in both texts. Optional skills and alternatives count too. This cannot determine eligibility.")
        if not offer.strip():
            st.info("Add a job description in Check offer to begin.")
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
        st.metric("Skills mentioned in your résumé", f"{len(have)} of {total}", border=True)
        st.progress(len(have) / total, text=f"{len(have)/total:.0%} keyword coverage")
        st.write("**In both**")
        st.text(", ".join(have) or "No matching skill names")
        st.write("**Not found in your résumé**")
        st.text(", ".join(missing) or "All recognised terms appear in both.")
        plan = [f"{name} — {SKILLS[name]}" for name in missing]
        if plan:
            st.markdown("#### Practice ideas")
            for idea in plan:
                st.text(idea)
        st.download_button("Download skill review", "\n".join([
            f"Skill keywords found: {len(have)}/{total}", graduation, "Matched: " + ", ".join(have),
            "Practice ideas", *plan]), "OfferLens-skills.txt", on_click="ignore")


def compare_view(first, get_model):
    st.subheader("Compare two opportunities")
    st.caption("Offer A comes from Check offer. Change it there. Add your résumé in Career match to compare skill coverage.")
    a,b = st.columns(2)
    with a:
        st.markdown("**Offer A**")
        st.text(first.strip()[:350] or "Add the first offer in Check offer.")
    second = b.text_area("Offer B", height=145, placeholder="Paste the second offer here")
    with b:
        checked = submitted("Compare offers", "comparison", first, second)
    if not checked:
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
            "Skill coverage": f"{len(have)} of {len(have)+len(gap)}" if resume.strip() and (have or gap) else "Unavailable",
            "Missing keywords": (", ".join(gap) or ("None" if have else "Unavailable")) if resume.strip() else "Add a résumé",
            "Contact checks": "\n".join(f"{host} · {', '.join(flags)}" for _, host, flags in contacts(offer)),
            "Amounts (may include fees)": fields.get("Amounts"),
            "Work setup": fields.get("Work setup"),
            "Contract": fields.get("Contract"),
            **{key: "\n".join(values) for key, values in overview.items()},
        })
    st.caption("Compare the terms directly. A low score does not confirm authenticity.")
    lines = ["OfferLens comparison"]
    for label in records[0]:
        st.markdown("**" + label + "**")
        lines.append(label)
        for letter, column, record in zip("AB", st.columns(2), records):
            value = record[label] or "Not identified"
            column.text(f"{letter}  ·  {value}")
            lines.append(f"{letter}  ·  {value}")
    st.download_button("Download comparison", "\n".join(lines), "OfferLens-comparison.txt", on_click="ignore")
