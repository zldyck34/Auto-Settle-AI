# 🚗 Auto-Settle AI · Touchless Motor Claims Engine
> **Confluentia Applied ML Hackathon — Milestone 2**  
> *End-to-end autonomous First Notice of Loss (FNOL) appraisal, deterministic rule-based pricing, and instant UPI settlement for minor motor insurance claims.*

[![Live App](https://img.shields.io/badge/Live_App-Streamlit_Cloud-FF4B4B?style=for-the-badge&logo=streamlit)](https://auto-settle-ng434.streamlit.app/)
[![Workflow](https://img.shields.io/badge/IRDAI_Workflow-Aligned-22A55A?style=for-the-badge)](https://auto-settle-ng434.streamlit.app/)
[![Models](https://img.shields.io/badge/AI_Engines-Gemini_|_Groq_|_OpenRouter-EB6F46?style=for-the-badge)](https://auto-settle-ng434.streamlit.app/)

---

## 📌 Executive Summary

Minor motor insurance claims in India (such as bumper parking scrapes and door dings under ₹25,000) take an average of **14 days to settle**, with insurers spending **₹3,500+ in surveyor inspection fees and paperwork** per incident.

**Auto-Settle AI** completely eliminates workshop friction by providing **sub-60-second touchless straight-through processing (STP)**:
1. **The Claimant** uploads a smartphone photo of the damage $\to$ the AI identifies damaged panels $\to$ deterministic business rules compute an instant cash payout $\to$ money is disbursed directly via **UPI / IMPS** with an official settlement receipt.
2. **The Insurer** saves up to **41% in claims processing overhead** and retains complete control through strict financial guardrails and an **Enterprise Adjuster Workbench**.

---

## 🌟 Key Features & Innovations

### 1. 🤖 Touchless Vision Appraisal & Smart Auto-Detect
- **Smart Auto-Detect by Default:** Claimants do not need to understand automotive body panels. Selecting *"🤖 Unsure · Let AI Auto-Detect"* instructs the computer vision model to locate and segment all damaged components without false mismatch flags.
- **Automated Photo Quality Assurance:** Computer vision pre-check for blur (Laplacian variance) and exposure levels before submitting to the model.
- **Visual Bounding Boxes:** Color-coded severity overlays (Minor = Green, Moderate = Amber, Severe = Red) highlighting damage areas.

### 2. 🛡️ Deterministic Rule Engine (Zero AI Financial Hallucination)
- **The AI Only Describes; Fixed Code Decides:** The LLM vision model never sets monetary amounts.
- **Rule-Based Valuation:** Repair costs are calculated using standard parts tables, hourly labor benchmarks (₹500/hr), vehicle age depreciation curves (5%/year up to 50%), and policy deductibles.
- **Guaranteed Settlement Bands:** Cash offers are bounded strictly between **75% and 90%** of net claim value, configured directly by the insurer.

### 3. 🚨 10 Strict Safety & Anti-Fraud Guardrails
Automatic escalation to human surveyors triggers instantly upon:
- Severe structural damage or shattered safety elements (headlights, windshields).
- AI confidence scoring falling below the minimum threshold ($<70\%$).
- Net repair value exceeding policy caps (₹25,000 auto-settle cap).
- Duplicate photo detection using cryptographic SHA-256 image fingerprinting.
- Lapsed policy or excessive claim frequency ($>3$ claims in 12 months).

### 4. 💳 Fintech-Grade UPI Settlement & Settlement Receipt
- **Google Pay / PhonePe-Style Animated Payout Card:** Real-time hardware-accelerated SVG checkmark and emerald ambient glow.
- **One-Click Pre-Filled Demo VPA:** Fast, foolproof live judging demo (`rahul.demo@okhdfcbank`).
- **Official Voucher:** Generates a digital claims settlement voucher designed around IRDAI minor motor claim workflows with unique IMPS transaction IDs.

### 5. 📊 Before vs. After Savings Analytics
- Interactive comparative visualization contrasting the **traditional 10–14 day workshop route (₹8,295)** against the **instant Auto-Settle cash route (₹4,859)**, demonstrating direct savings of **₹3,436 (41%)** for the insurer and zero downtime for the car owner.

### 6. 🔍 Enterprise Adjuster Console (Dual-Portal Experience)
- **Executive KPI Strip:** Live metrics for total claims, straight-through rate (STP %), average turnaround time (<60s), and cumulative insurer savings.
- **Status Filter Pills:** Segmented queue view for *All*, *Needs Review*, *Open*, and *Settled*.
- **Side-by-Side Review Workbench:** Split-screen interface showing the damaged photo with annotated bounding boxes on the left, escalation flags on the right, and one-click *Approve Payout* / *Reject Claim* overrides.

### 7. 🌐 India-First Bilingual Interface
- Instant navbar segmented pill toggle switching seamlessly between **English** and **हिंदी** across all claims, buttons, and receipts.

### 8. 🛡️ 100% Offline Demo Safety Net
- Pre-bundled with 3 authentic vehicle damage photo cases (`demo_bumper_scrape.jpg`, `demo_door_dent.jpg`, `demo_severe_crash.jpg`) that execute end-to-end in **1 click with zero dependency on external APIs or venue Wi-Fi**.

---

## 🏗️ Architecture & Pipeline Flow

```text
  [ 1. Photo Upload ]
          │
          ▼
    { Clear Photo? } ──(No)──▶ [ Prompt Retake ]
          │ (Yes)
          ▼
  [ 2. AI Vision Scan ] (Identifies damaged panels & severity)
          │
          ▼
  [ 3. Pricing Rules ] (Parts table + labor - depreciation - excess)
          │
          ▼
  { Guardrails Pass? } ──(Severe / Low Conf)──▶ [ Adjuster Review Queue ]
          │ (Approved STP)                             │
          ▼                                            ▼
  [ 4. Instant Cash Offer ]                   [ Adjuster Approval ]
          │
          ▼
  [ 5. Instant UPI Payout (<60s) ]
```

### End-to-End Pipeline Breakdown

| Stage | Module | Input | Output / Decision |
| :--- | :--- | :--- | :--- |
| **1. Intake & Quality Check** | OpenCV (Laplacian variance & mean exposure) | Smartphone photo / video | Verified clarity score + SHA-256 duplicate image fingerprint |
| **2. Damage Appraisal** | Multi-Model Vision (Gemini 2.5 Flash / Groq / OpenRouter) | Damage JPEG + Claimed Part | Identified components, severity classification, bounding box $[x, y, w, h]$ |
| **3. Pricing & Valuation** | Deterministic Insurance Engine (`core.py`) | Damage findings + Vehicle age + Policy excess | Gross repair estimate $\to$ depreciation deduction $\to$ net claim value |
| **4. Guardrails & Risk Check** | 10 Underwriting Safety Rules | Net claim, AI confidence, parts list | **Pass:** Instant Cash Offer ($75\% - 90\%$) OR **Fail:** Escalate to Adjuster |
| **5. Instant Payout** | Simulated UPI / IMPS Gateway | Claimant UPI VPA (`user@bank`) | Sub-60s credit confirmation + Official digital settlement receipt |

---

## ⚡ 60-Second Quickstart for Judges

You can test the full pipeline directly on the **[Live Deployed App](https://auto-settle-ng434.streamlit.app/)**:

1. **Test STP Instant Payout:**
   - In the **New Claim** tab, open `⚡ Pre-filled sample cases`.
   - Click **Run Demo** on **Case 1: Bumper Corner Scrape** for a minor scrape (Instant offer ~₹471), or **Case 2: Door Panel Deep Crease** for multi-part valuation with 41% savings (Instant offer ~₹4,859 vs ₹8,295 traditional garage).
   - Review the damage bounding box, the cost breakdown, and the savings comparison.
   - Click **⚡ Accept & Disburse Now** $\to$ see the PhonePe-style animated payout card $\to$ click **Download Official Settlement Receipt**.
2. **Test Safety Guardrails & Underwriter Escalation:**
   - Click **🔄 Run Next Claim Demo**.
   - Click **Run Demo** on **Case 3: Severe Front Collision**.
   - Observe how the AI flags structural fracture and shattered headlight, freezes straight-through payout, and routes the claim for surveyor inspection.
3. **Test the Enterprise Adjuster Workbench & Counteroffer:**
   - Switch on the **Admin mode** toggle in the top navbar.
   - Click the **Adjuster dashboard** tab to inspect the live KPI strip and review the side-by-side inspection workbench with Approve/Reject actions.
   - Expand the **💬 Discuss Offer / Counteroffer** section to test bounded interactive negotiation.

---

## 💻 Local Development Setup

```bash
# 1. Clone the repository
git clone https://github.com/zldyck34/Auto-Settle-AI.git
cd Auto-Settle-AI

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure an AI model (Optional - app runs offline demos without any keys)
# Copy secrets.toml.example to .streamlit/secrets.toml and put your key in api_key.
# To open the insurer pages, also add this line at the very top: ADMIN_PASSWORD = "choose-one"

# 4. Launch the application
streamlit run app.py
```

### Running Automated Test Suite
The deterministic valuation and safety guardrails are covered by pytest:
```bash
pytest -v
```

### Where Things Are
```text
app.py              starts the app and picks the tabs
core.py             pricing rules, safety checks and negotiation
vision.py           asks the AI about the photo and reads its reply
claims_db.py        saves claims and the audit trail
photos.py           photo quality, resizing and damage boxes
settings.py         default rules, AI models from secrets, admin password
language.py         English / Hindi switch
sample_cases.py     the three offline demo claims
screens/            one file per page, plus the top bar, login and HTML cards
assets/style.css    page design
samples/            demo photos
test_*.py           tests
```

---

## 👥 Confluentia Applied ML Hackathon — Team
* **Track:** Applied Machine Learning
* **Milestone:** Milestone 2
* **Repository:** [github.com/zldyck34/Auto-Settle-AI](https://github.com/zldyck34/Auto-Settle-AI)
* **Live Deployment:** [auto-settle-ng434.streamlit.app](https://auto-settle-ng434.streamlit.app/)
