# 🐞 AI Bug Report Analyzer

A beginner-friendly **Streamlit** app that uses the **Gemini API** (`google-genai`) to analyze a bug report and return a structured breakdown:

- **Severity** (`Low`, `Medium`, `High`, or `Critical`)
- **Category** (`UI`, `Backend`, `Performance`, `Security`, or `Other`)
- **Summary**
- **Possible Root Cause**
- **Suggested Fix**

## Project Structure

```text
bug-report-analyzer/
├── app.py              # Main Streamlit app and analyze_bug() function
├── requirements.txt    # Python libraries needed to run the app
├── .env.example        # Template for your Gemini API key
├── .gitignore          # Prevents committing your secret .env file
└── README.md           # Setup instructions
```

## Setup & Run

1. **Create and activate a virtual environment** (recommended):

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # macOS / Linux
   # .venv\Scripts\activate         # Windows (PowerShell / CMD)
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Add your Gemini API key:**

   - Get a free key from [Google AI Studio](https://aistudio.google.com/apikey).
   - Copy `.env.example` to `.env`:

     ```bash
     cp .env.example .env
     ```

   - Open `.env` and replace `your_gemini_api_key_here` with your real key:

     ```env
     GEMINI_API_KEY=your_real_key_here
     ```

4. **Start the app:**

   ```bash
   streamlit run app.py
   ```

   Streamlit will open the app in your browser automatically.

## Example Bug Report to Try

> When I click the "Save Profile" button on mobile Chrome, the button stays stuck on a loading spinner forever. Checking the browser console shows `TypeError: Cannot read properties of undefined (reading 'userId')`. It works fine on desktop.

## Notes for Beginners

- **Never commit `.env`** to GitHub—keep your API key private. (`.gitignore` already ignores it for you.)
- **Switching models:** You can change `MODEL_NAME` at the top of `app.py` (default: `gemini-3.5-flash-lite`).
- **How `parse_json_response()` works:** Even when asked for pure JSON, AI models sometimes wrap the answer in ```` ```json ... ``` ````. That helper function strips those fences before calling `json.loads()`.
