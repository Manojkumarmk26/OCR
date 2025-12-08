import streamlit as st
import requests
import pandas as pd
import json
from datetime import datetime

# -------------------------------------------------------
# PAGE CONFIG
# -------------------------------------------------------
st.set_page_config(
    page_title="DocVision - Intelligent Document Processing",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------------------------------------
# CUSTOM DARK UI THEME
# -------------------------------------------------------
st.markdown("""
<style>

    html, body, [class*="css"] {
        font-family: "Inter", sans-serif;
    }

    /* GLOBAL BACKGROUND */
    .main {
        background-color: #121212 !important;
        color: #e5e5e5 !important;
    }

    .css-18e3th9, .css-1d391kg {
        background-color: #121212 !important;
    }

    /* SIDEBAR */
    [data-testid="stSidebar"] {
        background-color: #1a1a1a !important;
        border-right: 1px solid #333 !important;
    }

    /* HEADINGS */
    h1, h2, h3, h4 {
        color: #f2f2f2 !important;
    }

    /* METRIC CARD */
    .metric-card {
        background-color: #1e1e1e;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #333;
        text-align: center;
        box-shadow: 0px 0px 10px rgba(0,0,0,0.35);
        margin-bottom: 10px;
    }
    .metric-card h3 {
        margin: 0;
        font-size: 20px;
        color: #dddddd;
    }
    .metric-card p {
        margin: 8px 0 0 0;
        font-size: 22px;
        font-weight: bold;
        color: #ffffff;
    }

    /* SUMMARY BOX */
    .summary-box {
        background: linear-gradient(145deg, #1f1f1f, #292929);
        color: #eaeaea;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #444;
        box-shadow: inset 0px 0px 10px rgba(0,0,0,0.4);
        font-size: 16px;
        line-height: 1.5;
    }

    /* TABS */
    .stTabs [data-baseweb="tab-list"] {
        gap: 35px;
    }

    .stTabs [data-baseweb="tab-list"] button {
        background-color: #1b1b1b !important;
        color: #ccc !important;
        border-radius: 8px !important;
        padding: 8px 20px !important;
        border: 1px solid #333 !important;
        font-size: 16px !important;
    }

    .stTabs [data-baseweb="tab-list"] button[aria-selected="true"] {
        background-color: #2e2e2e !important;
        color: #fff !important;
        border: 1px solid #555 !important;
    }

    /* TABLES */
    .stDataFrame {
        background-color: #1d1d1d !important;
        color: white !important;
    }

</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------
# API CLIENT
# -------------------------------------------------------
API_URL = "http://localhost:8000"

class DocVisionClient:
    def __init__(self, api):
        self.api = api

    def upload(self, file):
        try:
            files = {"file": (file.name, file, file.type)}
            r = requests.post(f"{self.api}/api/upload", files=files, timeout=300)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def get_result(self, result_id):
        try:
            r = requests.get(f"{self.api}/api/results/{result_id}")
            r.raise_for_status()
            return r.json()
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def export(self, result_id, fmt):
        try:
            r = requests.get(f"{self.api}/api/export/{result_id}/{fmt}", timeout=60)
            r.raise_for_status()
            return r.content
        except Exception:
            return None

    def health(self):
        try:
            return requests.get(f"{self.api}/api/health", timeout=4).status_code == 200
        except:
            return False


client = DocVisionClient(API_URL)

if "current_result" not in st.session_state:
    st.session_state.current_result = None

if "result_id" not in st.session_state:
    st.session_state.result_id = None


# -------------------------------------------------------
# SIDEBAR NAVIGATION
# -------------------------------------------------------
with st.sidebar:
    st.header("📋 Navigation")
    page = st.radio("", ["📤 Upload", "📊 View Results", "💾 Export", "ℹ️ About"])


# -------------------------------------------------------
# PAGE 1 — UPLOAD
# -------------------------------------------------------
if page == "📤 Upload":
    st.markdown("## 📤 Upload a Document")

    uploaded = st.file_uploader(
        "Choose a document",
        type=["pdf", "png", "jpg", "jpeg", "bmp", "docx"]
    )

    if uploaded:
        st.write("### File Details")
        col1, col2, col3 = st.columns(3)
        col1.metric("Name", uploaded.name[:30])
        col2.metric("Size (KB)", f"{uploaded.size/1024:.2f}")
        col3.metric("Type", uploaded.type.split('/')[-1].upper())

        if st.button("🚀 Start Processing", use_container_width=True):
            with st.spinner("Extracting text..."):
                res = client.upload(uploaded)
                if res.get("status") == "success":
                    st.session_state.current_result = res["data"]
                    st.session_state.result_id = res["result_id"]
                    st.success("✅ Processing completed!")
                else:
                    st.error(f"❌ {res.get('message', 'An error occurred.')}")


# -------------------------------------------------------
# PAGE 2 — VIEW RESULTS
# -------------------------------------------------------
elif page == "📊 View Results":

    if not st.session_state.current_result:
        st.warning("📤 Upload a document first!")
        st.stop()

    result = st.session_state.current_result

    st.markdown("## 📊 Extraction Results Overview")

    # METRIC CARDS
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.markdown(f"""
            <div class='metric-card'>
                <h3>Words</h3>
                <p>{len(result['text_content'].split())}</p>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
            <div class='metric-card'>
                <h3>Characters</h3>
                <p>{len(result['text_content'])}</p>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
            <div class='metric-card'>
                <h3>Tables</h3>
                <p>{len(result['tables'])}</p>
            </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
            <div class='metric-card'>
                <h3>Images</h3>
                <p>{len(result.get('images', []))}</p>
            </div>
        """, unsafe_allow_html=True)

    with col5:
        st.markdown(f"""
            <div class='metric-card'>
                <h3>Processing (s)</h3>
                <p>{result['processing_time']:.2f}</p>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # TABS: TEXT / TABLES / IMAGES / SUMMARY / DETAILS
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📄 Text", "📊 Tables", "🖼️ Images", "📝 Summary", "🔍 Details"])

    with tab1:
        st.markdown("### Extracted Text")
        st.text_area("", result["text_content"], height=400, key="text_display")

    with tab2:
        st.markdown("### Tables")
        if result["tables"]:
            for i, t in enumerate(result["tables"], start=1):
                st.markdown(f"#### Table {i}")
                df = pd.DataFrame(t["data"])
                st.dataframe(df, use_container_width=True)
        else:
            st.info("No tables detected.")

    with tab3:
        st.markdown("### Detected Visual Elements")
        images = result.get("images", [])
        if images:
            # Display images in a grid
            for i, img_data in enumerate(images, start=1):
                st.markdown(f"#### Element {i}: {img_data['image_type'].title()}")
                
                # Show metadata
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("Type", img_data['image_type'].title())
                with col_b:
                    st.metric("Position", f"({img_data['position']['x']}, {img_data['position']['y']})")
                with col_c:
                    st.metric("Confidence", f"{img_data['confidence']:.2f}")
                
                # Display the image
                image_url = f"{API_URL}/api/images/{st.session_state.result_id}/{img_data['image_filename']}"
                try:
                    import requests
                    response = requests.get(image_url)
                    if response.status_code == 200:
                        st.image(response.content, use_container_width=True)
                    else:
                        st.warning(f"Could not load image: {img_data['image_filename']}")
                except Exception as e:
                    st.error(f"Error loading image: {str(e)}")
                
                st.markdown("---")
        else:
            st.info("No visual elements detected in this document.")

    with tab4:
        st.markdown("### Summary")
        st.markdown(f"""
            <div class='summary-box'>{result.get('summary', 'No summary available.')}</div>
        """, unsafe_allow_html=True)

    with tab5:
        st.json({
            "filename": result["filename"],
            "processing_time": result["processing_time"],
            "word_count": len(result["text_content"].split()),
            "table_count": len(result["tables"]),
            "image_count": len(result.get("images", [])),
            "timestamp": datetime.now().isoformat()
        })


# -------------------------------------------------------
# PAGE 3 — EXPORT
# -------------------------------------------------------
elif page == "💾 Export":
    st.markdown("## 💾 Download Extracted Data")

    if not st.session_state.result_id:
        st.warning("⚠️ Upload and process a document first.")
        st.stop()

    st.info(f"📋 Result ID: **{st.session_state.result_id}**")
    
    st.markdown("### Select Export Format")
    
    # Create columns for better alignment
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fmt = st.selectbox(
            "Choose format",
            ["txt", "csv", "json", "pdf", "docx"],
            format_func=lambda x: {
                "txt": "📄 TXT - Plain Text",
                "csv": "📊 CSV - Spreadsheet",
                "json": "🔧 JSON - Structured Data",
                "pdf": "📕 PDF - Portable Document",
                "docx": "📘 DOCX - Word Document"
            }[x]
        )

    with col2:
        st.write("")  # Spacing
        st.write("")  # Spacing

    if st.button("📥 Download File", use_container_width=True, type="primary"):
        with st.spinner(f"Preparing {fmt.upper()} export..."):
            content = client.export(st.session_state.result_id, fmt)
            
            if content:
                mime_types = {
                    "txt": "text/plain",
                    "csv": "text/csv",
                    "json": "application/json",
                    "pdf": "application/pdf",
                    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                }
                
                st.download_button(
                    label=f"✅ Download {fmt.upper()}",
                    data=content,
                    file_name=f"extracted_{st.session_state.result_id}.{fmt}",
                    mime=mime_types.get(fmt, "application/octet-stream"),
                    use_container_width=True
                )
                st.success(f"✅ {fmt.upper()} file ready for download!")
            else:
                st.error("❌ Export failed. Please try again.")


# -------------------------------------------------------
# PAGE 4 — ABOUT
# -------------------------------------------------------
elif page == "ℹ️ About":
    st.markdown("""
    ## 📘 About DocVision (EasyOCR Edition)

    DocVision extracts text, detects tables, and summarizes documents using:
    
    - **EasyOCR** - Advanced OCR engine
    - **PyMuPDF** - PDF image rendering
    - **FastAPI** - High-performance backend
    - **Streamlit** - Modern web interface
    
    ### ✨ Features
    - 📄 Multi-format support (PDF, images, DOCX)
    - 🔤 Accurate text extraction
    - 📊 Table detection
    - 📝 Smart summarization
    - 💾 Export to TXT, CSV, JSON, PDF, DOCX
    
    ### 🚀 How to Use
    1. Upload your document
    2. Wait for processing
    3. View extracted text and tables
    4. Export in your preferred format
    """)

st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#777;'>DocVision EasyOCR Edition | API: http://localhost:8000</div>",
    unsafe_allow_html=True
)
