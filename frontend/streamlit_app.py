import streamlit as st
import requests
import re
import json
import csv
from io import BytesIO, StringIO
from PyPDF2 import PdfReader
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import streamlit.components.v1 as components

from database import init_db
from auth import login_user, register_user
from history import save_history, load_history, delete_history_item, clear_history

API_URL = "http://127.0.0.1:8000/summarize"


# -------------------- Helpers --------------------
def extract_severity(summary_text: str) -> str:
    patterns = {
        "Critical": r"\bcritical\b",
        "High": r"\bhigh\b",
        "Medium": r"\bmedium\b",
        "Low": r"\blow\b",
    }
    text = (summary_text or "").lower()
    for sev, pat in patterns.items():
        if re.search(pat, text):
            return sev
    return "Medium"


def extract_confidence(summary_text: str) -> int:
    match = re.search(r"confidence\s*score.*?(\d{1,3})", summary_text or "", re.IGNORECASE)
    if match:
        return max(0, min(100, int(match.group(1))))
    return 50


def confidence_color(score: int) -> str:
    if score >= 80:
        return "#4caf50"
    if score >= 60:
        return "#fbc02d"
    return "#ff4b4b"


def explain_confidence(score: int, references_count: int) -> str:
    clarity = "clear" if score >= 70 else "partially clear" if score >= 50 else "unclear"
    refs = (
        "strong retrieval support" if references_count >= 3 else
        "moderate retrieval support" if references_count == 2 else
        "limited retrieval support" if references_count == 1 else
        "no retrieval support"
    )
    return f"The description is {clarity}, and there is {refs}. This drives the confidence score."


def build_confidence_breakdown(severity: str, references_count: int, bug_body: str):
    score = 0
    breakdown = []
    body_len = len((bug_body or "").strip())

    if body_len > 500:
        score += 30
        breakdown.append("Bug description clarity: High (+30%)")
    elif body_len > 200:
        score += 20
        breakdown.append("Bug description clarity: Medium (+20%)")
    else:
        score += 10
        breakdown.append("Bug description clarity: Low (+10%)")

    sev_weights = {"Critical": 30, "High": 25, "Medium": 20, "Low": 10}
    sev_score = sev_weights.get(severity, 15)
    score += sev_score
    breakdown.append(f"Severity assessment: {severity} (+{sev_score}%)")

    if references_count >= 3:
        score += 25
        breakdown.append(f"Knowledge base matches: {references_count} (+25%)")
    elif references_count == 2:
        score += 17
        breakdown.append(f"Knowledge base matches: {references_count} (+17%)")
    elif references_count == 1:
        score += 10
        breakdown.append(f"Knowledge base matches: {references_count} (+10%)")
    else:
        breakdown.append("Knowledge base matches: None (+0%)")

    return min(score, 100), breakdown


def make_pdf_bytes(text: str) -> bytes:
    pdf_buffer = BytesIO()
    c = canvas.Canvas(pdf_buffer, pagesize=letter)
    t = c.beginText(40, 750)
    t.setFont("Helvetica", 11)
    for line in (text or "").split("\n"):
        t.textLine(line)
    c.drawText(t)
    c.save()
    return pdf_buffer.getvalue()


def sev_class(sev: str) -> str:
    return {
        "Critical": "sev-critical",
        "High": "sev-high",
        "Medium": "sev-medium",
        "Low": "sev-low"
    }.get(sev, "sev-medium")


def copy_to_clipboard_button(label: str, text: str, uid: str):
    safe = (text or "").replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")

    components.html(
        f"""
        <div>
          <button id="btn_{uid}" style="
              padding:0.35rem 0.6rem; border-radius:8px; border:1px solid #444;
              background:#111; color:#ddd; cursor:pointer; font-weight:600;">
            {label}
          </button>

          <script>
            const b = document.getElementById("btn_{uid}");
            b.addEventListener("click", () => {{
              navigator.clipboard.writeText(`{safe}`);
              b.innerText = "✅ Copied";
              setTimeout(() => b.innerText = "{label}", 1200);
            }});
          </script>
        </div>
        """,
        height=55
    )


# -------------------- UI setup --------------------
st.set_page_config(page_title="BugExplain", layout="wide", page_icon="🐞")

st.markdown("""
<style>
.summary-card {
    background-color: #1e1e1e;
    padding: 18px;
    border-radius: 10px;
    border-left: 5px solid #ff4b4b;
    margin-bottom: 10px;
}
.section-title { font-size: 22px; font-weight: 800; margin-top: 12px; }
.small-note { color: #bbbbbb; font-size: 13px; }
.severity-badge {
    display:inline-block; padding:6px 14px; border-radius:20px;
    font-weight:800; font-size:14px; margin-bottom:8px;
}
.sev-critical { background:#ff4b4b; color:white; }
.sev-high { background:#ff9800; color:black; }
.sev-medium { background:#fbc02d; color:black; }
.sev-low { background:#4caf50; color:white; }
</style>
""", unsafe_allow_html=True)

init_db()

# --- session state ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = None

# extracted from file upload
if "extracted_title" not in st.session_state:
    st.session_state.extracted_title = ""
if "extracted_body" not in st.session_state:
    st.session_state.extracted_body = ""

# form reset counter (THIS is how we clear widgets safely)
if "form_reset" not in st.session_state:
    st.session_state.form_reset = 0


# -------------------- Login screen --------------------
if not st.session_state.logged_in:
    st.title("🔐 BugExplain Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Login"):
            if login_user(username, password):
                st.session_state.logged_in = True
                st.session_state.username = username.strip()
                st.rerun()
            else:
                st.error("Invalid username or password")

    with col2:
        if st.button("Register"):
            ok = register_user(username, password)
            if ok:
                st.success("Registered successfully. Now login.")
            else:
                st.error("Registration failed (username may exist, or empty fields).")

    st.markdown(
        "<div class='small-note'>Security note: passwords are stored as bcrypt hashes (not plaintext).</div>",
        unsafe_allow_html=True
    )
    st.stop()


# -------------------- Sidebar navigation --------------------
st.sidebar.markdown(f"👤 Logged in as **{st.session_state.username}**")
if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.username = None
    st.rerun()

page = st.sidebar.radio("Navigation", ["🧠 Analyze Bug", "🕒 History"], index=0)


# -------------------- Page: Analyze Bug --------------------
if page == "🧠 Analyze Bug":
    st.title("🐞 BugExplain – AI Bug Report Summarizer")
    st.write("Enter a bug report or upload a file to generate a structured, AI-enhanced summary.")

    # dynamic keys based on reset counter
    title_key = f"bug_title_{st.session_state.form_reset}"
    body_key = f"bug_body_{st.session_state.form_reset}"
    uploader_key = f"uploader_{st.session_state.form_reset}"

    tab1, tab2 = st.tabs(["📝 Manual Entry", "📄 Upload File"])

    with tab1:
        st.text_input("Bug Title", placeholder="App crashes on login", key=title_key)
        st.text_area("Bug Description", height=220, key=body_key)

    with tab2:
        uploaded_file = st.file_uploader("Upload a TXT or PDF file", type=["txt", "pdf"], key=uploader_key)

        if uploaded_file:
            extracted_body = ""
            if uploaded_file.type == "text/plain":
                extracted_body = uploaded_file.read().decode("utf-8", errors="ignore")
            else:
                reader = PdfReader(uploaded_file)
                for page_pdf in reader.pages:
                    extracted_body += (page_pdf.extract_text() or "") + "\n"

            st.session_state.extracted_body = extracted_body
            st.session_state.extracted_title = extracted_body[:100].strip()

            st.success("File processed successfully!")
            st.text_input("Extracted Title", value=st.session_state.extracted_title, disabled=True)
            st.text_area("Extracted Description", value=st.session_state.extracted_body, height=220, disabled=True)

    col_clear, col_generate = st.columns([1, 3])

    with col_clear:
        if st.button("🧹 Clear / New analysis"):
            # clear extracted text + force new widget keys
            st.session_state.extracted_title = ""
            st.session_state.extracted_body = ""
            st.session_state.form_reset += 1
            st.rerun()

    with col_generate:
        generate = st.button("Generate Summary")

    if generate:
        manual_title = st.session_state.get(title_key, "")
        manual_body = st.session_state.get(body_key, "")

        final_title = (manual_title or st.session_state.extracted_title).strip()
        final_body = (manual_body or st.session_state.extracted_body).strip()

        if not final_title or not final_body:
            st.warning("Please provide a bug title and description!")
        else:
            with st.spinner("Analyzing bug and generating summary..."):
                resp = requests.post(API_URL, json={"title": final_title, "body": final_body})

            if resp.status_code != 200:
                st.error(resp.text)
                st.stop()

            data = resp.json()
            summary_text = data.get("summary", "")
            references = data.get("references", [])
            references_count = len(references)

            severity = extract_severity(summary_text)
            confidence = extract_confidence(summary_text)
            conf_color = confidence_color(confidence)

            final_score, breakdown_list = build_confidence_breakdown(severity, references_count, final_body)

            save_history(
                username=st.session_state.username,
                title=final_title,
                body=final_body,
                summary=summary_text,
                severity=severity,
                confidence=confidence,
                references=references,
                breakdown={"final_score": final_score, "items": breakdown_list}
            )

            st.markdown("<div class='section-title'>📌 Summary</div>", unsafe_allow_html=True)

            st.markdown(
                f"<div class='severity-badge {sev_class(severity)}'>Severity: {severity}</div>",
                unsafe_allow_html=True
            )

            st.markdown(
                f"<div style='font-weight:700; color:{conf_color}; margin-bottom:6px;'>"
                f"Confidence Score: {confidence}%</div>",
                unsafe_allow_html=True
            )
            st.progress(confidence / 100)

            st.markdown(
                f"<div class='small-note'>🧠 <b>Why this confidence?</b><br>{explain_confidence(confidence, references_count)}</div>",
                unsafe_allow_html=True
            )

            with st.expander("ℹ️ How was this confidence score calculated?"):
                for item in breakdown_list:
                    st.write("•", item)
                st.write(f"**Final score:** `{final_score}%`")

            formatted_summary = summary_text.replace("\n", "<br>")
            st.markdown(f"<div class='summary-card'>{formatted_summary}</div>", unsafe_allow_html=True)

            c1, c2 = st.columns([1, 3])
            with c1:
                copy_to_clipboard_button("📋 Copy summary", summary_text, uid="copy_summary_latest")
            with c2:
                st.download_button(
                    label="📄 Download Summary as PDF",
                    data=make_pdf_bytes(summary_text),
                    file_name="bug_summary.pdf",
                    mime="application/pdf"
                )

            st.markdown("<div class='section-title'>📚 Retrieved References</div>", unsafe_allow_html=True)
            if references:
                for ref in references:
                    ref_text = (ref.get("text", "")).replace("\n", "<br>")
                    st.markdown(
                        f"<div class='summary-card'><b>Document {ref.get('rank','?')} — {ref.get('id','')}</b><br><br>{ref_text}</div>",
                        unsafe_allow_html=True
                    )
            else:
                st.info("No similar bugs found in the database.")


# -------------------- Page: History --------------------
else:
    st.title("🕒 History")

    rows = load_history(st.session_state.username)
    if not rows:
        st.info("No history yet. Generate a summary first.")
        st.stop()

    st.subheader("🔎 Search & Filters")
    q = st.text_input("Search by title keywords", "")
    sev_filter = st.multiselect("Severity", ["Critical", "High", "Medium", "Low"],
                                default=["Critical", "High", "Medium", "Low"])
    conf_min, conf_max = st.slider("Confidence range", 0, 100, (0, 100))

    def matches(row):
        _id, title, severity, confidence, created_at, summary, body, refs_json, breakdown_json = row
        if q.strip() and q.strip().lower() not in title.lower():
            return False
        if severity not in sev_filter:
            return False
        if not (conf_min <= int(confidence) <= conf_max):
            return False
        return True

    filtered = [r for r in rows if matches(r)]

    colA, colB, colC = st.columns([1, 1, 2])

    with colA:
        export_data = []
        for r in filtered:
            export_data.append({
                "id": r[0], "title": r[1], "severity": r[2], "confidence": r[3],
                "created_at": r[4], "summary": r[5], "body": r[6],
                "references": json.loads(r[7] or "[]"),
                "breakdown": json.loads(r[8] or "{}"),
            })
        st.download_button(
            "⬇️ Export JSON (filtered)",
            data=json.dumps(export_data, indent=2),
            file_name="bug_history_filtered.json",
            mime="application/json"
        )

    with colB:
        sio = StringIO()
        writer = csv.writer(sio)
        writer.writerow(["id", "title", "severity", "confidence", "created_at"])
        for r in filtered:
            writer.writerow([r[0], r[1], r[2], r[3], r[4]])
        st.download_button(
            "⬇️ Export CSV (filtered)",
            data=sio.getvalue(),
            file_name="bug_history_filtered.csv",
            mime="text/csv"
        )

    with colC:
        if st.button("🗑️ Clear ALL history"):
            clear_history(st.session_state.username)
            st.success("All history cleared.")
            st.rerun()

    st.divider()
    st.caption(f"Showing {len(filtered)} of {len(rows)} records")

    for item_id, title, severity, confidence, created_at, summary, body, refs_json, breakdown_json in filtered:
        references = json.loads(refs_json or "[]")
        breakdown = json.loads(breakdown_json or "{}")
        breakdown_items = breakdown.get("items", [])
        breakdown_final = breakdown.get("final_score", None)

        top = st.columns([6, 2, 2, 2])
        with top[0]:
            st.markdown(f"### {title}")
            st.caption(f"{created_at}  •  Severity: {severity}  •  Confidence: {confidence}%")
        with top[1]:
            st.download_button(
                "PDF",
                data=make_pdf_bytes(summary),
                file_name=f"history_{item_id}.pdf",
                mime="application/pdf",
                key=f"pdf_{item_id}"
            )
        with top[2]:
            copy_to_clipboard_button("📋 Copy", summary, uid=f"copy_{item_id}")
        with top[3]:
            if st.button("Re-run", key=f"rerun_{item_id}"):
                with st.spinner("Re-analyzing with latest KB..."):
                    resp = requests.post(API_URL, json={"title": title, "body": body})
                if resp.status_code != 200:
                    st.error(resp.text)
                else:
                    data = resp.json()
                    new_summary = data.get("summary", "")
                    new_refs = data.get("references", [])
                    new_sev = extract_severity(new_summary)
                    new_conf = extract_confidence(new_summary)
                    new_final, new_items = build_confidence_breakdown(new_sev, len(new_refs), body)

                    save_history(
                        username=st.session_state.username,
                        title=title,
                        body=body,
                        summary=new_summary,
                        severity=new_sev,
                        confidence=new_conf,
                        references=new_refs,
                        breakdown={"final_score": new_final, "items": new_items}
                    )
                    st.success("Re-run saved as a new history record.")
                    st.rerun()

        formatted_hist = summary.replace("\n", "<br>")
        st.markdown(f"<div class='summary-card'>{formatted_hist}</div>", unsafe_allow_html=True)

        with st.expander("🔁 Replay full analysis details"):
            st.markdown(f"**Severity:** {severity}")
            st.markdown(f"**Confidence:** {confidence}%")
            st.progress(int(confidence) / 100)

            if breakdown_items:
                st.markdown("**Confidence breakdown:**")
                for b in breakdown_items:
                    st.write("•", b)
                if breakdown_final is not None:
                    st.write(f"**Final score:** `{breakdown_final}%`")

            st.markdown("**Original bug body:**")
            st.code(body or "", language="text")

            st.markdown("**Retrieved references:**")
            if references:
                for ref in references:
                    st.write(f"- {ref.get('id','')} (rank {ref.get('rank','?')})")
            else:
                st.write("No references stored.")

        if st.button("Delete", key=f"del_{item_id}"):
            delete_history_item(st.session_state.username, item_id)
            st.warning("Deleted.")
            st.rerun()

        st.divider()