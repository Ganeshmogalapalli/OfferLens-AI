from pathlib import Path
from html import escape
import streamlit as st
import joblib
from engine import samples,inspect_offer,details,categories,opportunity_summary
from documents import extract

st.set_page_config(page_title="OfferLens · Career assistant",page_icon="🔎",layout="wide")
path=Path(__file__).with_name("india.joblib")
st.html(path.with_name("install.html"), unsafe_allow_javascript=True)
@st.cache_resource(show_spinner=False)
def load(filename,stamp):
    return joblib.load(filename)
def fill(value):
    st.session_state.offer=value
    st.session_state.checked=bool(value)
import re
from base64 import b64encode

st.html(path.with_name("header.html").read_text(encoding="utf-8-sig"))


@st.cache_data(show_spinner=False)
def section_image(filename):
    return b64encode((path.parent / "visuals" / filename).read_bytes()).decode("ascii")


def section_intro(title, description, image):
    artwork = section_image(image)
    st.html(f'<section class="section-hero"><div class="hero-copy">'
            f'<h1 class="headline">{escape(title)}</h1><p>{escape(description)}</p></div>'
            f'<img alt="" src="data:image/webp;base64,{artwork}"></section>')
import os
from io import BytesIO
host = os.getenv("OFFERLENS_PHONE")
if host:
    import segno
    with st.expander("Connect a phone on this Wi-Fi"):
        url = f"http://{host}:8502"
        qr = BytesIO()
        segno.make_qr(url).save(qr, kind="png", scale=7)
        encoded = b64encode(qr.getvalue()).decode()
        st.html(f'<img id="phone-qr" alt="Scan to open OfferLens" width="185" src="data:image/png;base64,{encoded}">')
        st.code(url, language=None)
        st.caption("Open this address on the same trusted Wi-Fi. Traffic is unencrypted. Remove private information first.")

def reset():
    fill("")
    st.session_state.upload_id = st.session_state.get("upload_id", 0) + 1

from career import contacts, regional_terms
from views import contact_review, career_view, compare_view

checker, career, compare = st.tabs(["Check offer", "Career match", "Compare"])
with checker:
    section_intro("Check a job offer before you reply.", "Spot unusual requests and see what to confirm with the employer.", "check.webp")
    left, right = st.columns([1, 1.12], gap="large")
    with left, st.container(border=True, key="inputcard"):
        st.subheader("Your offer")
        st.caption("Paste an offer or add a document. Files are processed by the OfferLens server. Remove personal details first.")
        with st.expander("Upload a screenshot or PDF", icon=":material/upload_file:"):
            file = st.file_uploader("Screenshot or offer letter", type=["png","jpg","jpeg","pdf"],
                                key=f"file_{st.session_state.get('upload_id',0)}",
                                max_upload_size=10, on_change=lambda: st.session_state.update(checked=False))
        if file:
            st.caption("Up to 10 PDF pages. Importing replaces the text below.")
            if st.button("Extract text", icon=":material/document_scanner:", width="stretch"):
                try:
                    with st.spinner("Reading document…"):
                        content, missing = extract(file.getvalue(), file.name)
                    if missing:
                        st.warning("No text found on pages " + ", ".join(map(str, missing)))
                    if content.strip():
                        st.session_state.offer = content
                        st.session_state.checked = False
                        st.info("Check the extracted text for missing lines, amounts and names before analysing.")
                    else:
                        st.warning("No readable text. Try a sharper image or paste the offer.")
                except ValueError as error:
                    st.error(str(error))
                except Exception:
                    st.error("Couldn’t read this file. Try an unlocked PDF, a clear screenshot or pasted text.")
        else:
            with st.container(key="samples"):
                a,b = st.columns(2)
            a.button("Internship sample", on_click=fill, args=(samples[0],), width="stretch")
            b.button("Fee sample", on_click=fill, args=(samples[1],), width="stretch")
        text = st.text_area("Offer text", key="offer", height=185,
                            placeholder="Paste the job description or recruiter message here…",
                            on_change=lambda: st.session_state.update(checked=False))
        with st.container(key="actions"):
            a,b = st.columns([2,1])
        if a.button("Analyse offer  →", type="primary", width="stretch"):
            st.session_state.checked = bool(text.strip())
            if not st.session_state.checked:
                st.warning("Paste offer text or extract text from a file first.")
        b.button("Clear", on_click=reset, width="stretch")
        st.caption(f"{len(text.split())} words")

    checks = ["Find the same opening on the employer’s careers page.",
              "Contact the recruiter through a published company number.",
              "Confirm the written terms before sharing documents or paying fees."]
    with right, st.container(border=True, key="reviewcard"):
        st.subheader("Offer review")
        if not st.session_state.get("checked") or not text.strip():
            st.caption("Your review will appear here. Start with a sample or add your own offer.")
            review_steps = [
                ("Check for unusual requests", "See the exact sentences that mention fees, account details or pressure to install software."),
                ("Review the terms", "Find pay amounts, work arrangements and recruiter contact details in one place."),
                ("Prepare your reply", "Copy a follow-up message and download your review.")
            ]
            st.html('<ul class="review-list">' + ''.join(
                f'<li><strong>{escape(title)}</strong><span>{escape(detail)}</span></li>'
                for title, detail in review_steps) + '</ul>')
            st.caption("OfferLens checks the wording of a message. It cannot verify an employer or confirm that a job exists.")
        else:
            try:
                bundle = load(path, path.stat().st_mtime_ns)
            except (OSError, ValueError, ImportError, EOFError):
                st.error("Offer analysis is temporarily unavailable. Please try again later.")
                st.stop()
            score, notes, parts, base, other = inspect_offer(bundle, text)
            found = list(details(text))
            labels = [categories.get(title, title) for title, _, _ in notes]
            if notes:
                verdict = "Pause and verify the highlighted requests."
                st.warning(verdict)
            elif score is None:
                verdict = "Too little familiar text to score. Add the full offer."
                st.info(verdict)
            elif score >= .5:
                verdict = "Similar to flagged postings. Verify independently."
                st.warning(verdict)
            else:
                verdict = "Fewer fraud patterns detected. The employer remains unverified."
                st.info(verdict)
            score_label = "Unavailable" if score is None else f"{score:.2%}"
            a,b = st.columns(2)
            a.metric("Fraud class score", score_label)
            b.metric("Warning categories", len(labels))
            if score is not None:
                st.progress(score)
            st.caption("The score comes from the wording. The warnings point to requests worth checking.")
            report = ["OFFERLENS  /  Offer review", "Fraud class score: " + score_label,
                      verdict, "The score cannot establish authenticity. Categories are phrase-based.", ""]
            if re.search(r"[\u0900-\u097f\u0c00-\u0c7f]", text):
                st.info("Hindi and Telugu support covers selected warning phrases and field labels. For a full review, add an English translation.")
                for label, excerpt in regional_terms(text):
                    st.text(label + " · " + excerpt)
                    report.append(label + " · " + excerpt)
            if score is not None and score < .5:
                if labels:
                    st.warning("Check these risks first — " + ", ".join(labels))
                title = "Internship overview" if re.search(r"\bintern(?:s|ships?)?\b", text, re.I) else "Job overview"
                st.subheader(title)
                st.caption("Excerpts from the offer. Confirm the terms with the employer.")
                report.extend([title, "Unverified excerpts from the offer"])
                for label, excerpts in opportunity_summary(text).items():
                    st.markdown(f"**{label}**")
                    if excerpts:
                        st.text("\n".join(excerpts[:3]))
                        if len(excerpts) > 3:
                            with st.expander(f"More · {label}"):
                                st.text("\n".join(excerpts[3:]))
                    else:
                        st.caption("Not identified in the offer")
                    report.extend([label, *(excerpts or ["Not identified in the offer"]), ""])
            risk, info, why = st.tabs(["Warnings", "Offer details", "Why this score?"])
            with risk:
                for kind, host_name, flags in contacts(text):
                    if flags != ["Confirm the domain independently"]:
                        st.warning(f"{kind} · {host_name} — " + " / ".join(flags))
                if not notes:
                    st.write("No matching warning phrases. Continue with the checks below.")
                    report.append("No matching warning phrases.")
                for category, (title, line, advice) in zip(labels, notes):
                    st.html(f'<article class="response-card"><strong>{escape(category)}</strong>'
                            f'<blockquote>{escape(line)}</blockquote><p>{escape(advice)}</p></article>')
                    report.extend([category, line, advice, ""])
                st.markdown("#### Next steps")
                import hashlib
                key = hashlib.sha256(text.encode()).hexdigest()[:16]
                for index, item in enumerate(checks):
                    st.checkbox(item, key=f"check_{key}_{index}")
                report.extend(["Next steps", *checks, ""])
            with info:
                contact_review(text, report)
                st.caption("Details copied from the offer. Check them against independent records.")
                report.append("Offer details (unverified)")
                if not found:
                    st.write("No supported details found. Ask for the job reference, pay terms and official contact details.")
                    report.append("No supported details found.")
                for label, values, tip in found:
                    st.html(f'<article class="response-card"><strong>{escape(label)}</strong>'
                            f'<blockquote>{escape(" · ".join(values))}</blockquote><p>{escape(tip)}</p></article>')
                    report.extend([label, *values, tip, ""])
            with why:
                if score is None:
                    st.write("Add more of the original message to see model contributions.")
                else:
                    st.markdown("#### Words that shaped the score")
                    st.caption("Longer bars show words and phrases that had more influence on the score.")
                    report.append("SHAP contributions in log odds (blank reference)")
                    peak = max([abs(v) for group in parts for _,v in group] or [1])
                    for cell, group, label, color in zip(st.columns(2), parts, ["Raised score","Lowered score"], ["#b54225","#087b71"]):
                        cell.markdown("**"+label+"**")
                        if not group:
                            cell.caption("No matching terms")
                        for term,v in group:
                            cell.markdown(f'<div style="font-size:14px;overflow-wrap:anywhere">{escape(term)} <b style="color:{color}">{v:+.3f}</b></div><div class="track"><i style="width:{100*abs(v)/peak}%;background:{color}"></i></div>',unsafe_allow_html=True)
                            report.append(f"{term}  {v:+.4f}")
                    summary = f"Blank input {base:+.4f}  ·  Remaining terms {other:+.4f}"
                    st.caption(summary)
                    report.append(summary)
            present = {label for label, _, _ in found}
            requests = [value for label, value in [
                ("Job reference", "the official job listing"),
                ("Amounts", "the compensation breakdown"),
                ("Work setup", "the work location"),
                ("Contract", "the contract type")
            ] if label not in present]
            reply = "Thank you for reaching out. Could you confirm the hiring process from your company email?"
            if requests:
                reply += " Please also share " + ", ".join(requests) + "."
            if notes:
                reply += " I will verify the offer directly with the company before taking any further steps."
            with st.expander("Copy a follow-up message", icon=":material/mail:"):
                st.caption("Use an independently verified contact. Edit before sending.")
                st.code(reply, language=None, wrap_lines=True)
            report.extend(["", "Suggested follow-up", reply])
            st.download_button("Download review", "\n".join(report), "OfferLens-review.txt",
                           mime="text/plain", icon=":material/download:", width="stretch", on_click="ignore")
            st.caption("The report includes extracted details and flagged sentences. Review before sharing.")
with career:
    section_intro("See how your skills fit.", "Pair your résumé with a job description and prepare examples for your interview.", "career.webp")
    career_view(text)
with compare:
    section_intro("Put both offers side by side.", "Compare pay, work arrangements, skill fit and requests worth checking.", "compare.webp")
    compare_view(text, lambda: load(path, path.stat().st_mtime_ns))
