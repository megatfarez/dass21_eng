import streamlit as st
import datetime
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# --- Hide Streamlit default UI elements (menu, footer, header, GitHub icon, Manage app) ---
hide_streamlit_style = """
    <style>
    #MainMenu {visibility: hidden;}                  /* Hide hamburger menu */
    footer {visibility: hidden;}                     /* Hide footer */
    header {visibility: hidden;}                     /* Hide Streamlit header */
    a[data-testid="stAppGithubIcon"] {display: none !important;}  /* Hide GitHub icon (old selector) */
    div[data-testid="stToolbar"] {display: none !important;}      /* Hide GitHub icon (new toolbar) */
    div[data-testid="stDecoration"] {display: none !important;}   /* Hide Streamlit branding */
    div[data-testid="stConnectionStatus"] {display: none !important;}  /* Hide Manage app button */
    </style>
"""
st.markdown(hide_streamlit_style, unsafe_allow_html=True)

# --- Google Sheets setup ---
# Make sure you have a [gcp_service_account] block in .streamlit/secrets.toml
# with your service account JSON fields.
creds_dict = dict(st.secrets["gcp_service_account"])
scope = ["https://spreadsheets.google.com/feeds",
         "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
client = gspread.authorize(creds)
# Keep the same sheet name for continuity, or rename if you made a new sheet
sheet = client.open("DASS21_Results_Malay").sheet1

# --- General Information ---
st.title("UniKL Healthy Mind Screening (DASS-21)")

student_name = st.text_input("Name")
student_id = st.text_input("Student ID")

# Dropdown list for Campus
campus_list = [
    "Select Campus", "MSI", "RCMP", "MIMET", "MIIT", "UBIS",
    "MIDI", "MESTECH", "MFI", "BMI", "MICET", "MITEC", "MIAT"
]
campus_name = st.selectbox("Campus", campus_list)

phone_number = st.text_input("Phone Number")

# --- DASS-21 Questions in English (aligned with the Malay list/order) ---
questions_texts = [
    "I found it hard to relax.",
    "I was aware of dryness of my mouth.",
    "I couldn’t seem to experience any positive feeling at all.",
    "I experienced breathing difficulty (e.g., excessively rapid breathing, breathlessness in the absence of physical exertion).",
    "I found it difficult to work up the initiative to do things.",
    "I tended to over-react to situations.",
    "I experienced trembling (e.g., in the hands).",
    "I felt that I was using a lot of nervous energy.",
    "I was worried about situations in which I might panic and make a fool of myself.",
    "I felt that I had nothing to look forward to.",
    "I found myself getting agitated.",
    "I found it difficult to relax.",
    "I felt down-hearted and blue.",
    "I was intolerant of anything that kept me from getting on with what I was doing.",
    "I felt I was close to panic.",
    "I was unable to become enthusiastic about anything.",
    "I felt I wasn’t worth much as a person.",
    "I was rather touchy.",
    "I was aware of the beating of my heart in the absence of physical exertion (e.g., heart rate increase, skip a beat).",
    "I felt scared without any good reason.",
    "I felt that life was meaningless."
]

# Categories (standard DASS-21 mapping; indices are 1-based to match the radio loop below)
categories = {
    "Stress":    [1, 6, 8, 11, 12, 14, 18],
    "Anxiety":   [2, 4, 7, 9, 15, 19, 20],
    "Depression":[3, 5, 10, 13, 16, 17, 21]
}

# Response scale (standard DASS phrasing; preserves 0–3 coding)
options = {
    0: "Did not apply to me at all",
    1: "Applied to me to some degree, or some of the time",
    2: "Applied to me to a considerable degree, or a good part of the time",
    3: "Applied to me very much, or most of the time"
}

# --- Display Questions ---
responses = {}
for i, q in enumerate(questions_texts, start=1):
    responses[i] = st.radio(
        f"{i}. {q}",
        list(options.keys()),
        format_func=lambda x: options[x],
        index=None
    )

# --- Severity bands (kept your thresholds; just translated labels) ---
severity = {
    "Depression": [(0, 5, "Normal"), (6, 7, "Mild"), (8, 10, "Moderate"),
                   (11, 14, "Severe"), (15, 100, "Extremely Severe")],
    "Anxiety":    [(0, 4, "Normal"), (5, 6, "Mild"), (7, 8, "Moderate"),
                   (9, 10, "Severe"), (11, 100, "Extremely Severe")],
    "Stress":     [(0, 7, "Normal"), (8, 9, "Mild"), (10, 13, "Moderate"),
                   (14, 17, "Severe"), (18, 100, "Extremely Severe")]
}

def band_label(bands, v, default="Unknown"):
    """Return the label for value v given [ (low, high, label), ... ]."""
    for low, high, label in bands:
        if low <= v <= high:
            return label
    return default

# --- Submit Button ---
if st.button("Submit"):
    # Validation: Student ID and Campus must be filled
    if len(student_id.strip()) == 0:
        st.error("⚠️ Please enter a valid 'Student ID' before submitting.")
    elif campus_name == "Select Campus":
        st.error("⚠️ Please select a 'Campus' before submitting.")
    elif any(answer is None for answer in responses.values()):
        st.error("⚠️ Please answer all questions before submitting.")
    else:
        # Compute scores
        scores = {}
        for category, qnums in categories.items():
            scores[category] = sum(responses[q] for q in qnums)

        # Determine levels
        results = {}
        for category, value in scores.items():
            results[f"Level_{category}"] = band_label(severity[category], value)

        # Show results
        st.subheader("Your Results")
        for category in ["Stress", "Anxiety", "Depression"]:
            st.write(f"**{category}: {scores[category]} → {results[f'Level_{category}']}**")

        # Save to Google Sheets
        row = [
            str(datetime.datetime.now()),
            student_name,
            student_id,
            campus_name,
            phone_number
        ] + list(responses.values()) + [
            scores["Stress"], scores["Anxiety"], scores["Depression"],
            results["Level_Stress"], results["Level_Anxiety"], results["Level_Depression"]
        ]
        sheet.append_row(row)

        st.success("✅ Your responses have been recorded by UniKL Counsellor.")
