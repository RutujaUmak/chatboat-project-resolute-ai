# NOVA AI

A Streamlit AI workspace with Ollama Cloud as primary chat provider and Groq as fallback.

## Features
- Chat interface with conversation history for the current session
- Ollama Cloud primary / Groq fallback
- Multi-file PDF, DOCX, TXT, Markdown, CSV and JSON extraction
- Per-document summaries and combined summary
- Cross-document retrieval-based Q&A (TF-IDF retrieval)
- Voice recording, Groq Whisper transcription, and gTTS spoken replies
- Image upload and vision analysis with an Ollama vision-capable model
- Text-to-image generation through Hugging Face Inference API (availability/quotas depend on account)
- CSV/Excel preview, descriptive statistics and basic charts

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
mkdir -p .streamlit
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
streamlit run app.py
```
Edit `.streamlit/secrets.toml` and add your own keys. Never commit this file.

## Streamlit Community Cloud
1. Push this project to a private or public GitHub repository.
2. Create a new app at https://share.streamlit.io/ and select the repository, branch and `app.py`.
3. Open App settings → Secrets.
4. Paste the contents of `secrets.toml.example`, replacing placeholders with real API keys.
5. Deploy/reboot the app.

## API setup
- Ollama Cloud: create an API key from your Ollama account and add it under `[ollama]`.
- Groq: create an API key in the Groq console and add it under `[groq]`. Used for chat fallback and Whisper transcription.
- Hugging Face: create a token with inference permissions and add it under `[huggingface]`. Free inference quotas and model access can change; image generation may require credits or model access.

## Notes and limitations
- The "Auto" provider tries Ollama first, then Groq when Ollama fails. Explicit provider selection does not silently switch providers.
- Multi-PDF summaries process files in sections to reduce context-limit failures. Very large uploads may take time and consume provider quota.
- Retrieval uses local TF-IDF, not semantic embeddings. It is lightweight and does not require downloading an embedding model.
- Scanned PDFs may have no extractable text. OCR for PDFs is not included in this starter build; use OCR on image files or add a PDF OCR pipeline.
- Image understanding requires an Ollama model with vision support. Text-only models cannot inspect images.
- Voice uses Streamlit's audio recorder; transcription requires Groq. Text-to-speech uses gTTS and requires internet access.
- This is a starter implementation. Add authentication, persistent database storage, upload limits, rate limiting, and privacy controls before exposing it to many users.
