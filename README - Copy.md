# 🩺 MediScan AI — Diagnostic Scan, Complex Report & Pattern Explainer

MediScan AI is a clinical second-opinion and medical report explanation assistant built with **Streamlit** and **Google Gemini Multimodal AI**. It allows patients, caregivers, and medical learners to upload radiological scans (X-rays, CTs, MRIs, Ultrasounds), complex tabular laboratory reports (CBC, blood panels, biochemistry), and graphical patterns (ECG waveforms, audiograms, spirometry curves) to receive structured, patient-friendly explanations.

---

## 🏗️ Architecture: Complex Input Understanding Pipeline

MediScan AI automatically handles digital text PDFs, scanned image PDFs (via Deep Vision OCR), clinical photos, and dense medical diagrams:

```
                USER UPLOADS
                      │
          ┌───────────┴───────────┐
          │                       │
       Image                    PDF
          │                       │
          │              ┌────────┴────────┐
          │              │                 │
          │         Text-based PDF    Scanned PDF
          │              │                 │
          │              │              OCR
          │              │                 │
          └──────────────┴─────────────────┘
                         │
                  INPUT UNDERSTANDING
                         │
             ┌───────────┼───────────┐
             │           │           │
          Text/Table   Pattern     Image
             │           │           │
             └───────────┼───────────┘
                         │
                 MEDICAL AI ENGINE
                         │
                User's natural prompt
                         │
                         ▼
              APPROPRIATE RESPONSE
```

---

## 🌟 Key Capabilities

### 1. Tabular Laboratory & Pathology Parsing (e.g. CBC, Metabolic, LFT, KFT)
Instead of treating laboratory rows as arbitrary sentences, MediScan AI parses them as structured medical data:
- **Parameter / Analyte Name**
- **Observed Patient Value + Units**
- **Laboratory-Specific Reference Interval / Biological Normal Range**
- **Clinical Status**: Normal (✅), Borderline / Mild (🟡 ⬇️/⬆️), Critical (🔴 🚨).
- **Regional & Shorthand Conventions**: Recognizes Indian numbering terms like `"lakh"` (e.g., Platelets `2.1 lakh` = 210,000 /µL, normal for reference `1.5 - 4.5 lakh`), comma decimals (`12,4`), and standard clinical shorthand (`Hb`, `WBC/TLC`, `DLC`, `PLT`, `ESR`, `CRP`, `LFT`, `KFT/RFT`, `HbA1c`).

### 2. Pattern-Based & Graphical Diagnostic Forms
- **ECG / EKG Waveforms**: Rate, rhythm, electrical axis, P wave, PR interval, QRS morphology, ST segment elevation/depression (ischemia/infarction), T wave inversion, and QT/QTc interval.
- **Audiograms**: Decibel hearing threshold levels (dB HL) across frequencies (250Hz - 8000Hz), Air-Bone Gap analysis, and classification of hearing loss (Mild to Profound; Conductive, Sensorineural, Mixed).
- **Spirometry & Pulmonary Loops**: FVC, FEV1, FEV1/FVC ratios, flow-volume loops (obstructive vs. restrictive patterns).
- **Growth Charts**: Pediatric percentile curves (Height, Weight, BMI vs age).

### 3. Scanned PDF & Deep Vision OCR
- Automatically detects photocopied, photographed, or scanned PDFs with low character density.
- Applies Gemini's deep vision OCR to decipher matrix-printed lab slips, angled camera photos, handwritten doctor notes, and stamped reports.

### 4. Medical Document Intelligence: Contradiction & Extraction Error Detection
MediScan AI acts as an intelligent medical verification auditor rather than a simple text summarizer. It actively cross-examines uploaded documents to detect internal discrepancies:
- **Duplicate & Alias Value Conflicts**: Flags when the same biomarker appears with conflicting numbers in different sections or tables (e.g., *"Hemoglobin: 12.1 g/dL"* in one section vs. *"Hb: 15.2 g/dL"* elsewhere).
  - MediScan issues an explicit alert:
    ```
    ⚠️ Possible report inconsistency
    Two different hemoglobin values appear in the uploaded document. Please verify the original report before interpreting this result.
    ```
- **Physiological & Mathematical Sanity Checks**:
  - Verifies that Differential Leucocyte Counts (DLC) approximate $100\%$ ($\pm 2-3\%$).
  - Evaluates the hematological Rule of Three ($\text{Hematocrit} \approx 3 \times \text{Hemoglobin}$).
  - Verifies that Direct Bilirubin does not exceed Total Bilirubin.
- **OCR & Typographical Artifact Detection**:
  - Identifies dropped decimal points (e.g. Potassium $45\text{ mEq/L}$ vs $4.5\text{ mEq/L}$, Calcium $92\text{ mg/dL}$ vs $9.2\text{ mg/dL}$) and number/letter OCR confusions (`O` vs `0`, `l` vs `1`).
- **Laterality & Demographic Discrepancies**:
  - Detects right vs. left anatomical contradictions between radiology technique and clinical impression.

### 5. Dedicated Red-Flag Detection & Clinical Triage (🚨 Important findings)
MediScan AI replaces vague phrases like *"Your report has abnormalities"* with a dedicated, objective triage classification:
- 🟢 **Informational**: Nothing obviously urgent from the uploaded information. Parameters are within normal reference ranges or represent expected variants.
- 🟡 **Discuss with doctor**: Findings that may warrant routine medical follow-up, non-urgent monitoring, or lifestyle discussion at the next doctor's appointment.
- 🔴 **Seek prompt medical attention**: Strictly reserved when the uploaded information genuinely contains potentially acute, critical physiological anomalies (e.g. critical panic lab values, acute fractures with displacement, acute ischemic changes on ECG, active internal bleeding).

> ⚠️ **Clinical Safety Rule**: MediScan AI **does not diagnose an emergency solely from AI interpretation**. Instead, it objectively **explains WHY a finding may warrant professional evaluation** (e.g., explaining the physiological rationale or acute risks).

### 6. Zero-Friction Server-Side Secret Architecture
- End users are **never asked to enter any API keys**.
- The API key is securely loaded server-side by the administrator from `.env` or Streamlit secrets.

---

## 🚀 Administrator Setup (Configure Server Secret)

Configure your Gemini API key once:

### Option A: Via `.env` (Recommended)
Open `.env` in `c:\chatbot\.env` and set:
```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

### Option B: Via the In-App Admin Panel
1. Run the app (`run_app.bat` or `python -m streamlit run app.py`).
2. Expand the **⚙️ Admin: Server Secret Setup** section in the left sidebar.
3. Paste your Gemini API key and click **💾 Save as Server Secret (.env)**.

---

## 🧑‍💻 How Normal Users Use MediScan AI

1. Open MediScan AI in any web browser.
2. **Upload** any medical scan, CBC blood report, ECG waveform, or PDF lab result.
3. **Select a Quick Clinical Task** or type any natural prompt:
   - 🧪 **"Analyze Lab Values & Ranges"**: Evaluates blood biomarkers against specific laboratory reference intervals.
   - 📈 **"Interpret Pattern / Waveform / Graph"**: Breaks down ECG waves, Audiograms, or Spirometry graphs.
   - 🩺 **"Validate Medical Content & Full Report"**: Validates authentic clinical content and generates full report.
   - 💡 **"Explain in Simple Terms"**: Plain everyday language breakdown.
   - Or type in chat: `validate the medical content` / `explain this CBC report` / `read this ECG`.
4. MediScan AI validates the content and streams the medical explanation without asking for an API key!

---

## 🏃 Running the Application

Double-click `run_app.bat` or run in PowerShell:
```powershell
python -m streamlit run app.py
```

---

## ⚖️ Ethical & Medical Disclaimer

> **MediScan AI is strictly intended for educational, pre-screening, and informational purposes.** It is not a certified medical device and does not provide an official medical diagnosis, treatment plan, or surgical recommendation. Always present diagnostic scans, waveforms, and lab reports to a certified physician or specialist for definitive clinical care.
