import os
import io
import streamlit as st
from PIL import Image
from dotenv import load_dotenv

from medical_agent import create_genai_client, stream_chat_response
from pdf_utils import extract_pdf_data

# Load environment variables if .env exists
load_dotenv()

# --- Page Configuration ---
st.set_page_config(
    page_title="MediScan AI - Medical Report, Scan & Pattern Explainer",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Helper Functions for Server-Side Secret Management ---
def get_server_api_key() -> str:
    """
    Retrieves the Gemini API key configured on the server side.
    Checks:
      1. Streamlit secrets (st.secrets["GEMINI_API_KEY"])
      2. Environment variable (os.environ["GEMINI_API_KEY"]) loaded from system or .env
      3. Direct reading of local .env file
    """
    # 1. Streamlit Secrets
    try:
        if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
            key = str(st.secrets["AQ.Ab8RN6LDd6DWd90AAM9dQYjgbkYQNyJHHfna69iOVomEsPJm0g"]).strip()
            if key and key != "your_api_key_here":
                return key
    except Exception:
        pass

    # 2. Environment variable
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key and env_key != "your_api_key_here":
        return env_key

    # 3. Direct check of .env file
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("GEMINI_API_KEY="):
                        val = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if val and val != "your_api_key_here":
                            return val
        except Exception:
            pass

    return ""

def save_server_key_to_env(api_key: str) -> bool:
    """
    Persists the admin-configured Gemini API Key to server-side .env file.
    Normal users will never be prompted for an API key.
    """
    api_key = api_key.strip()
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    lines = []
    key_found = False

    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        for idx, line in enumerate(lines):
            if line.strip().startswith("GEMINI_API_KEY="):
                lines[idx] = f"GEMINI_API_KEY={api_key}\n"
                key_found = True
                break

    if not key_found:
        lines.append(f"# Google Gemini API Key (Server Secret)\nGEMINI_API_KEY={api_key}\n")

    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    os.environ["GEMINI_API_KEY"] = api_key
    return True

# --- Custom Styling for Medical Tech Look ---
st.markdown("""
<style>
    /* Global style adjustments */
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #0f766e;
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #475569;
        margin-bottom: 1.2rem;
    }
    .disclaimer-box {
        background-color: #fffbeb;
        border-left: 5px solid #f59e0b;
        padding: 12px 16px;
        border-radius: 6px;
        font-size: 0.88rem;
        color: #92400e;
        margin-top: 10px;
        margin-bottom: 15px;
    }
    .server-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background-color: #ecfdf5;
        border: 1px solid #a7f3d0;
        color: #065f46;
        padding: 6px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 12px;
    }
    .file-badge {
        display: inline-block;
        background-color: #e0f2fe;
        color: #0369a1;
        padding: 4px 10px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 10px;
    }
    .metric-card {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 14px 16px;
        text-align: center;
        height: 100%;
    }
    .capability-tag {
        display: inline-block;
        background-color: #f1f5f9;
        border: 1px solid #cbd5e1;
        color: #334155;
        padding: 3px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        margin-right: 4px;
        margin-top: 4px;
    }
    .finding-badge-green {
        background-color: #ecfdf5;
        border-left: 4px solid #10b981;
        padding: 10px 14px;
        margin: 8px 0;
        border-radius: 6px;
        color: #065f46;
        font-size: 0.9rem;
    }
    .finding-badge-yellow {
        background-color: #fefce8;
        border-left: 4px solid #facc15;
        padding: 10px 14px;
        margin: 8px 0;
        border-radius: 6px;
        color: #854d0e;
        font-size: 0.9rem;
    }
    .finding-badge-red {
        background-color: #fef2f2;
        border-left: 4px solid #ef4444;
        padding: 10px 14px;
        margin: 8px 0;
        border-radius: 6px;
        color: #991b1b;
        font-size: 0.9rem;
    }
    .integrity-alert-box {
        background-color: #fff7ed;
        border-left: 4px solid #f97316;
        padding: 10px 14px;
        margin: 8px 0;
        border-radius: 6px;
        color: #9a3412;
        font-size: 0.9rem;
    }
    .integrity-success-box {
        background-color: #f0fdf4;
        border-left: 4px solid #22c55e;
        padding: 10px 14px;
        margin: 8px 0;
        border-radius: 6px;
        color: #15803d;
        font-size: 0.9rem;
    }
    .privacy-box {
        background-color: #f0fdfa;
        border: 1px solid #ccfbf1;
        border-left: 5px solid #0f766e;
        padding: 14px 18px;
        border-radius: 8px;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

# Fetch server-side secret
server_gemini_key = get_server_api_key()

# --- Session State Initialization ---
if "messages" not in st.session_state:
    st.session_state.messages = []

if "current_file_data" not in st.session_state:
    st.session_state.current_file_data = None

if "last_analyzed_file_name" not in st.session_state:
    st.session_state.last_analyzed_file_name = None

if "interaction_id" not in st.session_state:
    st.session_state.interaction_id = None

# Track pending prompt to run
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


# --- Sidebar Controls ---
with st.sidebar:
    st.markdown("### 🩺 MediScan AI")
    
    # Server API Key Status indicator
    if server_gemini_key:
        st.markdown(
            '<div class="server-status-pill">🔒 Server Secret Active (Ready)</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div style="background-color:#fef2f2;border:1px solid #fecaca;color:#991b1b;padding:6px 12px;border-radius:20px;font-size:0.85rem;font-weight:600;margin-bottom:12px;">⚠️ Server Secret Not Configured</div>',
            unsafe_allow_html=True
        )

    # Model Selection (Pre-configured defaults)
    model_choice = st.selectbox(
        "AI Diagnostic Model",
        options=[
            "gemini-3.5-flash-lite",
            "gemini-3.8-flash",
            "gemini-flash-latest",
            "gemini-3.1-pro-preview"
        ],
        index=0,
        help="gemini-3.5-flash-lite offers immediate responsiveness and high throughput with zero delays."
    )
    
    # Modality Hint with Comprehensive Lab, Pattern & Radiology options
    modality_hint = st.selectbox(
        "Modality / Format Hint (Optional)",
        options=[
            "Auto-Detect",
            "Blood / Pathology Lab Report (CBC, Lipid, LFT, KFT, Metabolic)",
            "ECG / EKG Waveform & Cardiac Traces",
            "Audiogram / Hearing Test Graph",
            "Spirometry / Pulmonary Function Graph",
            "Pediatric Growth / Percentile Chart",
            "Chest X-Ray / Radiograph",
            "Musculoskeletal / Bone X-Ray",
            "Brain or Spine MRI",
            "CT Scan (Thorax / Abdomen / Pelvis)",
            "Ultrasound Sonography"
        ],
        index=0,
        help="Optional hint to guide AI analysis for specialized patterns, graphs, or lab panels."
    )
    
    st.markdown("---")
    
    # Sidebar File Upload
    st.markdown("### 📤 Upload Medical File")
    sidebar_file = st.file_uploader(
        "Upload Scan, PDF, or Graph",
        type=["png", "jpg", "jpeg", "webp", "pdf"],
        key="sidebar_uploader",
        help="Supports X-rays, CT/MRI, Ultrasounds, ECG waveforms, Audiograms, and digital/scanned PDF lab results."
    )
    
    # Quick Action Buttons
    if st.button("🔄 Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_analyzed_file_name = None
        st.session_state.interaction_id = None
        st.session_state.pending_prompt = None
        st.rerun()

    # Medical Disclaimer in Sidebar
    st.markdown("""
    <div class="disclaimer-box">
        <strong>⚠️ Clinical Disclaimer:</strong><br>
        MediScan AI is an educational and pre-screening interpretation assistant. It does <em>not</em> provide definitive medical diagnosis. Always consult a qualified physician for clinical care.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # --- ADMIN CONFIGURATION PANEL (Server Secret) ---
    with st.expander("⚙️ Admin: Server Secret Setup", expanded=(not bool(server_gemini_key))):
        st.caption("Administrators configure the Gemini API key once here or in `.env`. Normal users never need to enter an API key.")
        
        if server_gemini_key:
            st.success("✅ **Server secret is configured.**\nNormal users can freely upload and analyze files.", icon="🔒")
            with st.form("admin_update_form"):
                new_key = st.text_input("Rotate / Update Server Secret", type="password", placeholder="Enter new API key")
                if st.form_submit_button("Update Server Secret"):
                    if new_key.strip():
                        save_server_key_to_env(new_key.strip())
                        st.success("Server secret updated! Refreshing...")
                        st.rerun()
        else:
            st.warning("⚠️ Enter the Admin Gemini API key once below to save it as the server secret:")
            with st.form("admin_setup_form"):
                admin_key_input = st.text_input("Gemini API Key", type="password", placeholder="Paste API Key here...")
                save_btn = st.form_submit_button("💾 Save as Server Secret (.env)")
                if save_btn:
                    if admin_key_input.strip():
                        save_server_key_to_env(admin_key_input.strip())
                        st.success("Server secret configured! Reloading...")
                        st.rerun()
                    else:
                        st.error("Please enter a valid Gemini API key.")
            st.markdown("[👉 Get a free Gemini API Key](https://aistudio.google.com/)")


# --- Main Application Area ---
st.markdown("""
<div class="main-header">
    <span>🩺</span> MediScan AI: Report, Scan & Pattern Explainer
</div>
<div class="sub-header">
    Multimodal clinical intelligence: Tabular Lab Reports (CBC/Biochemistry), Waveforms & Patterns (ECG/Audiogram), Scans, and Scanned Documents.
</div>
""", unsafe_allow_html=True)

# Admin Warning if server secret is missing
if not server_gemini_key:
    st.warning(
        "🔧 **Administrator Setup Required**: The Gemini API key has not been configured on the server yet.\n\n"
        "Please open the **'Admin: Server Secret Setup'** section in the left sidebar (or set `GEMINI_API_KEY` in your `.env` file) to enable analysis for all users."
    )

# --- File Ingestion (Sync between sidebar and main uploader) ---
active_uploaded_file = sidebar_file

# If no file uploaded yet, show main uploader and feature cards
if not active_uploaded_file and not st.session_state.current_file_data:
    st.markdown("### 📁 Upload Medical File (Image or PDF)")
    main_file = st.file_uploader(
        "Drop or browse your Lab Report (CBC/Biochemistry), ECG waveform, Audiogram, or Scan (PDF/Image):",
        type=["png", "jpg", "jpeg", "webp", "pdf"],
        key="main_uploader",
        help="Upload patient scan, lab report, or diagnostic waveform to receive structured AI interpretation."
    )
    if main_file:
        active_uploaded_file = main_file

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div class="metric-card">
            <h4>📊 Tabular Lab Reports</h4>
            <p>Understands CBC, Liver (LFT), Kidney (KFT), and Metabolic values, units, and reference intervals.</p>
            <span class="capability-tag">CBC / Hemogram</span>
            <span class="capability-tag">Lipids</span>
            <span class="capability-tag">Ref Ranges</span>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="metric-card">
            <h4>📈 Patterns & Waveforms</h4>
            <p>Interprets ECG/EKG cardiac rhythms, Audiogram hearing curves, Spirometry loops, and growth charts.</p>
            <span class="capability-tag">ECG Waveforms</span>
            <span class="capability-tag">Audiograms</span>
            <span class="capability-tag">Graphs</span>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div class="metric-card">
            <h4>🔍 Scanned PDFs & OCR</h4>
            <p>Extracts data from photocopied paperwork, camera photos, doctor shorthand, and regional units.</p>
            <span class="capability-tag">Deep Vision OCR</span>
            <span class="capability-tag">Regional "Lakh"</span>
            <span class="capability-tag">Shorthand</span>
        </div>
        """, unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

# Process active file upload
if active_uploaded_file is not None:
    file_bytes = active_uploaded_file.getvalue()
    file_mime = active_uploaded_file.type
    
    extracted_text = None
    pdf_pages = 0
    is_scanned = False
    preview_image_bytes = None
    
    if file_mime == "application/pdf":
        pdf_info = extract_pdf_data(file_bytes)
        extracted_text = pdf_info["text"]
        pdf_pages = pdf_info["page_count"]
        is_scanned = pdf_info["is_scanned"]
        preview_image_bytes = pdf_info.get("preview_image_bytes")
        
    st.session_state.current_file_data = {
        "name": active_uploaded_file.name,
        "bytes": file_bytes,
        "mime_type": file_mime,
        "size_kb": len(file_bytes) / 1024,
        "extracted_text": extracted_text,
        "pdf_pages": pdf_pages,
        "is_scanned": is_scanned,
        "preview_image_bytes": preview_image_bytes
    }

# File Inspection Banner & Action Prompt Triggers
if st.session_state.current_file_data:
    curr_file = st.session_state.current_file_data
    
    with st.container():
        doc_type_tag = (
            "📄 Scanned / Photocopied PDF (Deep OCR Active)" if curr_file.get("is_scanned")
            else ("📑 Digital PDF Document" if curr_file["mime_type"] == "application/pdf"
            else "🖼️ Medical Image / Diagnostic Scan")
        )
        st.info(
            f"**Active Document:** `{curr_file['name']}` ({curr_file['size_kb']:.1f} KB) | "
            f"Format: **{doc_type_tag}** | "
            f"Modality hint: **{modality_hint}**"
        )
        
        # Display thumbnail preview if it's an image or scanned PDF preview image
        if curr_file["mime_type"].startswith("image/"):
            try:
                img_preview = Image.open(io.BytesIO(curr_file["bytes"]))
                with st.expander("👁️ View Uploaded Image Preview", expanded=False):
                    st.image(img_preview, caption=curr_file['name'], width=400)
            except Exception:
                pass
        elif curr_file.get("preview_image_bytes"):
            try:
                scanned_preview = Image.open(io.BytesIO(curr_file["preview_image_bytes"]))
                with st.expander("👁️ View Scanned Document Page Preview", expanded=False):
                    st.image(scanned_preview, caption=f"Page Preview: {curr_file['name']}", width=400)
            except Exception:
                pass
        elif curr_file["mime_type"] == "application/pdf" and curr_file.get("extracted_text"):
            with st.expander(f"📑 View Extracted Digital Text ({curr_file['pdf_pages']} page{'s' if curr_file['pdf_pages'] != 1 else ''})"):
                st.text(curr_file["extracted_text"][:2000] + ("..." if len(curr_file["extracted_text"]) > 2000 else ""))

        # Prompt selection chips for immediate report generation
        st.markdown("**⚡ Quick Actions — Select a Clinical Task:**")
        
        row1_col1, row1_col2, row1_col3 = st.columns(3)
        with row1_col1:
            if st.button("🧪 Analyze Lab Values & Ranges", type="primary", use_container_width=True):
                st.session_state.pending_prompt = (
                    "Please analyze the laboratory values, measurement units, and reference ranges in this medical report "
                    "(such as a CBC or blood biochemistry panel). Formulate a structured table comparing observed patient values "
                    "against the specific reference intervals provided by the laboratory, and identify normal, borderline, or abnormal values."
                )
        with row1_col2:
            if st.button("📈 Interpret Pattern / Waveform / Graph", use_container_width=True):
                st.session_state.pending_prompt = (
                    "Please interpret this medical pattern or graphical diagnostic test (such as an ECG waveform, audiogram hearing graph, "
                    "spirometry loop, or growth percentile chart). Detail the specific intervals, electrical/frequency patterns, "
                    "normal vs abnormal features, and clinical significance."
                )
        with row1_col3:
            if st.button("🔍 Detect Contradictions & Errors", use_container_width=True):
                st.session_state.pending_prompt = (
                    "Please perform an intensive Medical Document Integrity & Contradiction Audit on this uploaded file. "
                    "Meticulously cross-examine the document for: "
                    "1. Duplicate or alias test parameters with conflicting values (e.g., Hemoglobin vs Hb, summary vs detailed tables). "
                    "2. Mathematical or physiological discrepancies (e.g. Differential Leucocyte Count sum != 100%, Rule of Three for Hb/Hct, Bilirubin fractionation). "
                    "3. Potential OCR, typographical, or dropped decimal errors (e.g., Potassium 45 mEq/L vs 4.5 mEq/L). "
                    "4. Laterality or demographic contradictions (e.g. right vs left mismatches). "
                    "If any conflict or extraction anomaly is found, highlight it prominently as: "
                    "'⚠️ Possible report inconsistency' and explain exactly what two values or statements conflict, advising verification of the original report before clinical interpretation. "
                    "If no contradictions exist, confirm that report consistency has been verified."
                )

        row2_col1, row2_col2, row2_col3, row2_col4 = st.columns(4)
        with row2_col1:
            if st.button("🩺 Full Clinical & Audit Report", use_container_width=True):
                st.session_state.pending_prompt = (
                    "Please provide a complete structured clinical evaluation and document integrity audit of this uploaded file: "
                    "1. Modality & Document Identification, "
                    "2. Structured Findings & Value/Pattern Interpretation, "
                    "3. Dedicated '⚠️ Report Consistency & Integrity Audit' (cross-examining duplicate values like Hb vs Hemoglobin, mathematical checks, and OCR artifacts), "
                    "4. Plain-Language Explanation, "
                    "5. Targeted Questions for Your Doctor, and "
                    "6. Dedicated '🚨 Important findings' section classified into 🟢 Informational, 🟡 Discuss with doctor, and 🔴 Seek prompt medical attention."
                )
        with row2_col2:
            if st.button("🚨 Important Findings & Triage", use_container_width=True):
                st.session_state.pending_prompt = (
                    "Please evaluate this uploaded medical file and provide the dedicated '🚨 Important findings' section. "
                    "Do NOT just say 'Your report has abnormalities.' Instead, classify findings into: "
                    "🟢 Informational (nothing obviously urgent), "
                    "🟡 Discuss with doctor (findings that may warrant routine medical follow-up), or "
                    "🔴 Seek prompt medical attention (strictly when the file genuinely contains potentially urgent findings). "
                    "Explain clearly WHY any finding may warrant professional evaluation, without diagnosing an emergency solely from AI."
                )
        with row2_col3:
            if st.button("💡 Explain in Simple Terms", use_container_width=True):
                st.session_state.pending_prompt = (
                    "Please validate this medical content and explain all key findings in very simple, "
                    "everyday language that a patient with no medical background can easily understand."
                )
        with row2_col4:
            if st.button("❓ Questions for My Doctor", use_container_width=True):
                st.session_state.pending_prompt = (
                    "Based on this medical report/scan, what are the most critical, targeted questions "
                    "I should ask my attending doctor or specialist during my appointment?"
                )

# --- Handle Pending Prompt from Buttons ---
if st.session_state.pending_prompt:
    prompt_to_send = st.session_state.pending_prompt
    st.session_state.pending_prompt = None
    
    if not server_gemini_key:
        st.error("⚠️ Server Gemini API Key is missing. Please configure it in the Admin panel in the left sidebar.")
    else:
        st.session_state.messages.append({
            "role": "user",
            "content": prompt_to_send,
            "file_data": st.session_state.current_file_data
        })
        if st.session_state.current_file_data:
            st.session_state.last_analyzed_file_name = st.session_state.current_file_data["name"]
        st.rerun()

# --- Render Chat History ---
for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user", avatar="🧑"):
            if msg.get("file_data"):
                f = msg["file_data"]
                if f["mime_type"].startswith("image/"):
                    try:
                        thumb = Image.open(io.BytesIO(f["bytes"]))
                        st.image(thumb, width=280, caption=f"Uploaded: {f['name']}")
                    except Exception:
                        st.caption(f"📎 Attached: {f['name']}")
                elif f.get("preview_image_bytes"):
                    try:
                        thumb = Image.open(io.BytesIO(f["preview_image_bytes"]))
                        st.image(thumb, width=280, caption=f"Attached Scanned PDF: {f['name']}")
                    except Exception:
                        st.caption(f"📑 Attached Document: {f['name']}")
                else:
                    st.caption(f"📑 Attached Document: {f['name']}")
            st.markdown(msg["content"])
    else:
        with st.chat_message("assistant", avatar="🩺"):
            st.markdown(msg["content"])

# --- Chat Input Box (Free text prompt) ---
user_input = st.chat_input("Enter a prompt (e.g. 'classify important findings', 'validate medical content', 'explain lab values & ranges')...")

if user_input:
    if not server_gemini_key:
        st.error("⚠️ Server Gemini API Key is missing. The administrator must configure it in the sidebar setup panel.")
    else:
        # Attach active file if it hasn't been analyzed yet or if starting fresh
        attach_file = None
        if st.session_state.current_file_data:
            if (st.session_state.last_analyzed_file_name != st.session_state.current_file_data["name"] or
                len(st.session_state.messages) == 0):
                attach_file = st.session_state.current_file_data
                st.session_state.last_analyzed_file_name = attach_file["name"]

        st.session_state.messages.append({
            "role": "user",
            "content": user_input,
            "file_data": attach_file
        })
        st.rerun()

# --- Stream Assistant Response if Needed ---
needs_response = (
    len(st.session_state.messages) > 0 and 
    st.session_state.messages[-1]["role"] == "user"
)

if needs_response:
    last_user_message = st.session_state.messages[-1]
    history_before = st.session_state.messages[:-1]
    
    with st.chat_message("assistant", avatar="🩺"):
        try:
            client = create_genai_client(api_key=server_gemini_key)
            
            with st.spinner("Analyzing document structure, validating clinical data, and synthesizing findings..."):
                session_info = {}
                prev_id = st.session_state.get("interaction_id")
                
                # If a new file is uploaded in this turn, start a fresh interaction thread
                if last_user_message.get("file_data"):
                    prev_id = None

                response_stream = stream_chat_response(
                    client=client,
                    model_name=model_choice,
                    current_prompt=last_user_message["content"],
                    file_data=last_user_message.get("file_data"),
                    modality_hint=modality_hint,
                    previous_interaction_id=prev_id,
                    session_info=session_info,
                    conversation_history=history_before
                )
                
                # Stream the output directly into the chat bubble
                full_response = st.write_stream(response_stream)
                
            if session_info.get("interaction_id"):
                st.session_state.interaction_id = session_info["interaction_id"]

            st.session_state.messages.append({
                "role": "assistant",
                "content": full_response
            })
            
        except Exception as e:
            error_msg = f"❌ **Error generating response:** {str(e)}"
            st.error(error_msg)
            st.session_state.messages.append({
                "role": "assistant",
                "content": error_msg
            })

# --- Export Conversation Option ---
if len(st.session_state.messages) > 1:
    st.markdown("---")
    exp_col1, exp_col2 = st.columns([4, 1])
    with exp_col2:
        transcript_lines = ["# MediScan AI - Clinical Consultation Summary\n\n"]
        for m in st.session_state.messages:
            author = "Patient / User" if m["role"] == "user" else "MediScan AI"
            transcript_lines.append(f"### {author}:\n{m['content']}\n\n")
        transcript_text = "\n".join(transcript_lines)
        
        st.download_button(
            label="📥 Download Report Notes",
            data=transcript_text,
            file_name="mediscan_consultation_notes.md",
            mime="text/markdown",
            use_container_width=True
        )
