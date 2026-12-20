import json
import os
import re

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

# ------------------------------------------------------------------------------
# 1. Configuration & Environment Setup
# ------------------------------------------------------------------------------

# Load variables from the local .env file into Python's environment.
# This lets us use os.getenv("GEMINI_API_KEY") without hardcoding secrets.
load_dotenv()

# Gemini model to use. "gemini-3.5-flash-lite" is fast, low-cost, available on
# the free tier, and great for structured JSON tasks like bug triage.
# You can change this to another model (for example, "gemini-3.8-flash") later.
MODEL_NAME = "gemini-3.5-flash-lite"

# The exact keys we expect Gemini to return in its JSON response.
REQUIRED_KEYS = (
    "severity",
    "category",
    "summary",
    "possible_root_cause",
    "suggested_fix",
)

# Friendly emoji/color labels for displaying severity levels in the UI.
SEVERITY_COLORS = {
    "Low": "🟢 Low",
    "Medium": "🟡 Medium",
    "High": "🟠 High",
    "Critical": "🔴 Critical",
}


# ------------------------------------------------------------------------------
# 2. Helper Functions (JSON Parsing & Gemini API Call)
# ------------------------------------------------------------------------------

def parse_json_response(raw_text: str) -> dict:
    """Safely strip Markdown code fences (```json ... ```) and parse JSON."""
    if not raw_text or not raw_text.strip():
        raise ValueError("The AI returned an empty response.")

    cleaned = raw_text.strip()

    # Remove opening/closing ``` fences (with an optional "json" language tag).
    # Example: "```json\n{...}\n```" becomes "{...}".
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    # Convert the cleaned string into a Python dictionary.
    data = json.loads(cleaned)

    # Make sure the parsed JSON is a dictionary (object), not a list or number.
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object from the AI, but got a different format.")

    # Verify all required keys are present so the UI won't crash later.
    missing_keys = [key for key in REQUIRED_KEYS if key not in data]
    if missing_keys:
        raise ValueError(f"The AI response is missing these fields: {', '.join(missing_keys)}")

    return data


def analyze_bug(text: str) -> dict:
    """Send a bug report to the Gemini API and return the parsed analysis dict."""
    # Step A: Check that the user actually entered some text.
    if not text or not text.strip():
        raise ValueError("Please paste a bug report before clicking Analyze.")

    # Step B: Read the API key loaded from the .env file.
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "GEMINI_API_KEY is missing. Please add your key to a `.env` file "
            "(see `.env.example` for the format) and restart the app."
        )

    # Step C: Build a clear prompt telling Gemini to return ONLY JSON.
    prompt = f"""
You are a helpful senior software engineer who triages bug reports.
Analyze the bug report below and return ONLY a valid JSON object (no extra text,
no explanations, and no Markdown formatting) with these exact keys:

- "severity": one of "Low", "Medium", "High", or "Critical"
- "category": one of "UI", "Backend", "Performance", "Security", or "Other"
- "summary": a short, clear 1-2 sentence summary of the problem
- "possible_root_cause": a concise explanation of what is likely causing the bug
- "suggested_fix": practical steps a developer can take to fix the bug

Bug report:
\"\"\"
{text.strip()}
\"\"\"
""".strip()

    # Step D: Create the Gemini client and send the request.
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            # Asking for application/json helps Gemini return clean JSON.
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
    except errors.APIError as exc:
        # Raised when the Gemini API rejects the request (bad key, quota, etc.).
        raise RuntimeError(f"Gemini API error: {exc.message or exc}") from exc
    except Exception as exc:
        # Catches network problems or any other unexpected failure.
        raise RuntimeError(f"Could not connect to the Gemini API: {exc}") from exc

    # Step E: Parse the AI's text response into a Python dictionary.
    try:
        return parse_json_response(response.text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "The AI returned something that was not valid JSON. "
            "Please try clicking Analyze again."
        ) from exc


# ------------------------------------------------------------------------------
# 3. Streamlit User Interface
# ------------------------------------------------------------------------------

def main() -> None:
    """Build and run the Streamlit web interface."""
    # Configure the browser tab title, icon, and page layout.
    st.set_page_config(
        page_title="AI Bug Report Analyzer",
        page_icon="🐞",
        layout="centered",
    )

    st.title("🐞 AI Bug Report Analyzer")
    st.write(
        "Paste a bug report below and click **Analyze** to get a quick "
        "severity rating, category, summary, root cause, and suggested fix."
    )

    # Text area where the user pastes the bug report.
    bug_report = st.text_area(
        label="Bug Report",
        height=200,
        placeholder=(
            "Example: When I click the Checkout button on Safari, the page freezes "
            "for 10 seconds and then shows a 500 Internal Server Error. This happens "
            "every time the cart has more than 3 items."
        ),
    )

    # Button that triggers the analysis when clicked.
    if st.button("Analyze", type="primary"):
        # Quick check before showing the spinner so empty input fails fast.
        if not bug_report.strip():
            st.warning("Please paste a bug report into the text box first.")
            return

        # Show a loading spinner while we wait for Gemini to respond.
        with st.spinner("Analyzing bug report with Gemini..."):
            try:
                result = analyze_bug(bug_report)
            except ValueError as exc:
                # Handles missing input, missing API key, or invalid JSON.
                st.error(f"⚠️ {exc}")
                return
            except RuntimeError as exc:
                # Handles API failures (network issues, invalid key, rate limits).
                st.error(f"❌ {exc}")
                return

        # If everything succeeded, display the result in a clean layout.
        st.divider()
        st.subheader("Analysis Result")

        # Show Severity and Category side by side in two columns.
        col1, col2 = st.columns(2)

        severity = str(result.get("severity", "Unknown")).strip()
        category = str(result.get("category", "Other")).strip()

        with col1:
            st.metric(
                label="Severity",
                value=SEVERITY_COLORS.get(severity, severity),
            )

        with col2:
            st.metric(label="Category", value=category)

        # Show the detailed text fields neatly.
        st.markdown("### Summary")
        st.info(result.get("summary", "No summary provided."))

        st.markdown("### Possible Root Cause")
        st.write(result.get("possible_root_cause", "No root cause provided."))

        st.markdown("### Suggested Fix")
        st.success(result.get("suggested_fix", "No suggested fix provided."))

        # Optional dropdown so beginners can inspect the raw JSON returned by Gemini.
        with st.expander("View raw JSON output"):
            st.json(result)


# Standard Python entry point: run main() when Streamlit executes this file.
if __name__ == "__main__":
    main()
