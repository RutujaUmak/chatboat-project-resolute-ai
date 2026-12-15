import io, json, os, re, time
from datetime import datetime
import streamlit as st
from PIL import Image
from modules.ai_service import AIService
from modules.documents import extract_file, build_chunks, retrieve_chunks, summarize_documents
from modules.media import transcribe_audio, speak_text, generate_image, analyze_image

st.set_page_config(page_title="NOVA AI", page_icon="✨", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
.stApp {background: radial-gradient(circle at 15% 0%, #18294b 0, #0b1020 45%, #080d18 100%); color:#eef2ff}
[data-testid="stSidebar"] {background:#0d1424}
.nova-title {font-size:2.5rem;font-weight:800;letter-spacing:-1px}
.nova-sub {color:#a8b4cc}
[data-testid="stChatMessage"] {border:1px solid #26344d;border-radius:16px;padding:12px;margin-bottom:10px}
div.stButton>button {border-radius:12px}
</style>
""", unsafe_allow_html=True)

def secret(section, key, default=""):
    try: return st.secrets.get(section, {}).get(key, default)
    except Exception: return os.getenv(f"{section.upper()}_{key.upper()}", default)

OLLAMA_KEY = secret("ollama", "api_key")
GROQ_KEY = secret("groq", "api_key")
HF_TOKEN = secret("huggingface", "api_token")

@st.cache_resource
def ai_service(ollama_key, groq_key):
    return AIService(ollama_key=ollama_key, groq_key=groq_key)

if "messages" not in st.session_state: st.session_state.messages=[]
if "docs" not in st.session_state: st.session_state.docs={}
if "chunks" not in st.session_state: st.session_state.chunks=[]
if "doc_summary" not in st.session_state: st.session_state.doc_summary=""
if "provider" not in st.session_state: st.session_state.provider="Auto (Ollama → Groq)"
if "model" not in st.session_state: st.session_state.model=""

service=ai_service(OLLAMA_KEY, GROQ_KEY)

with st.sidebar:
    st.markdown("## ✨ NOVA AI")
    st.caption("Your personal AI workspace")
    st.divider()
    st.markdown("**AI provider**")
    st.session_state.provider=st.selectbox("Provider", ["Auto (Ollama → Groq)","Ollama Cloud","Groq"], label_visibility="collapsed")
    if OLLAMA_KEY:
        models, err=service.ollama_models()
        if models:
            default_idx=0
            st.session_state.model=st.selectbox("Ollama model", models, index=default_idx)
        else:
            st.caption("Ollama models unavailable; Auto mode can use Groq fallback.")
            if err: st.caption(err[:180])
    else:
        st.caption("Ollama key not configured.")
    st.divider()
    temperature=st.slider("Creativity",0.0,1.2,0.6,0.1)
    st.caption(f"Documents loaded: {len(st.session_state.docs)}")
    if st.button("＋ New chat", use_container_width=True):
        st.session_state.messages=[]; st.rerun()
    if st.button("Clear uploaded documents", use_container_width=True):
        st.session_state.docs={}; st.session_state.chunks=[]; st.session_state.doc_summary=""; st.rerun()
    st.divider()
    st.caption("Keys are read from Streamlit Secrets. Never put API keys in this file.")

st.markdown('<div class="nova-title">✨ NOVA AI</div><div class="nova-sub">Ask, create, explore, and understand — all in one workspace.</div>',unsafe_allow_html=True)
tabs=st.tabs(["💬 Chat","📚 Documents","🎙️ Voice","🖼️ Images","📊 Data"])

# CHAT
with tabs[0]:
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    prompt=st.chat_input("Message NOVA AI…")
    if prompt:
        st.session_state.messages.append({"role":"user","content":prompt})
        with st.chat_message("user"): st.markdown(prompt)
        context=""
        if st.session_state.chunks:
            hits=retrieve_chunks(prompt,st.session_state.chunks,top_k=5)
            if hits:
                context="\n\nRelevant uploaded-document excerpts (cite filenames/page labels when available):\n"+"\n\n".join(hits)
        system=("You are NOVA AI, a helpful, accurate assistant. Use uploaded-document excerpts when relevant. "
                "If the excerpts do not support an answer, say so. Do not invent citations.")
        if context: system += "\n\n"+context
        history=[{"role":"system","content":system}]+st.session_state.messages[-16:]
        with st.chat_message("assistant"):
            with st.spinner("NOVA is thinking…"):
                answer, used=service.chat(history, provider=st.session_state.provider, model=st.session_state.model or None, temperature=temperature)
            st.markdown(answer)
            st.caption(f"Provider: {used}")
        st.session_state.messages.append({"role":"assistant","content":answer})

# DOCUMENTS
with tabs[1]:
    st.subheader("Multi-document workspace")
    uploaded=st.file_uploader("Upload multiple PDF, DOCX, TXT, MD, CSV or JSON files", type=["pdf","docx","txt","md","csv","json"], accept_multiple_files=True, key="multi_docs")
    if uploaded:
        new_count=0
        for f in uploaded:
            if f.name not in st.session_state.docs:
                try:
                    content=extract_file(f)
                    if content.strip():
                        st.session_state.docs[f.name]=content
                        new_count+=1
                except Exception as e: st.error(f"{f.name}: {e}")
        if new_count:
            st.session_state.chunks=build_chunks(st.session_state.docs)
            st.success(f"Processed {new_count} new file(s). Total: {len(st.session_state.docs)}")
    if st.session_state.docs:
        st.write("**Loaded documents**")
        for name, content in st.session_state.docs.items():
            st.write(f"📄 {name} · {len(content):,} characters")
        col1,col2=st.columns(2)
        with col1:
            if st.button("Summarize every document",use_container_width=True):
                with st.spinner("Summarizing documents…"):
                    summaries=[]
                    for name, content in st.session_state.docs.items():
                        s=summarize_documents(service,name,content,st.session_state.provider,st.session_state.model or None)
                        summaries.append(f"## {name}\n{s}")
                    st.session_state.doc_summary="\n\n".join(summaries)
        with col2:
            if st.button("Create combined summary",use_container_width=True):
                combined="\n\n".join(f"FILE: {n}\n{c[:18000]}" for n,c in st.session_state.docs.items())
                with st.spinner("Creating combined summary…"):
                    ans,_=service.chat([{"role":"system","content":"Summarize the supplied documents together. Identify shared themes, differences, important facts, and any conflicts. Do not invent facts."},{"role":"user","content":combined[:65000]}],provider=st.session_state.provider,model=st.session_state.model or None,temperature=0.2)
                    st.session_state.doc_summary=ans
        if st.session_state.doc_summary:
            st.markdown("### Summary")
            st.markdown(st.session_state.doc_summary)
            st.download_button("Download summary",st.session_state.doc_summary,"nova_document_summary.md")
        question=st.text_input("Ask a question across all uploaded documents",placeholder="What are the common findings across these files?")
        if st.button("Ask documents") and question:
            hits=retrieve_chunks(question,st.session_state.chunks,top_k=8)
            q=[{"role":"system","content":"Answer only from these document excerpts. Mention source filename/page where shown. If insufficient, say so."},
               {"role":"user","content":f"Question: {question}\n\nExcerpts:\n"+"\n\n".join(hits)}]
            with st.spinner("Searching all documents…"):
                ans,used=service.chat(q,provider=st.session_state.provider,model=st.session_state.model or None,temperature=0.2)
            st.markdown(ans); st.caption(f"Provider: {used}")
    else:
        st.info("Upload several documents to summarize and question them together.")

# VOICE
with tabs[2]:
    st.subheader("Talk to NOVA")
    st.caption("Record a question, transcribe it, then receive a spoken answer.")
    audio=st.audio_input("Record your voice")
    if audio:
        st.audio(audio)
        if st.button("Transcribe audio"):
            with st.spinner("Transcribing…"):
                transcript,err=transcribe_audio(audio.getvalue(),GROQ_KEY)
            if err: st.error(err)
            else: st.session_state.voice_prompt=transcript; st.success("Transcription ready"); st.write(transcript)
    voice_prompt=st.text_area("Your message",value=st.session_state.get("voice_prompt",""),key="voice_text_area")
    if st.button("Ask NOVA by voice") and voice_prompt.strip():
        with st.spinner("Thinking…"):
            answer,used=service.chat([{"role":"system","content":"You are NOVA, a conversational voice assistant. Keep spoken answers natural and clear."},{"role":"user","content":voice_prompt}],provider=st.session_state.provider,model=st.session_state.model or None,temperature=temperature)
        st.markdown(answer); st.caption(f"Provider: {used}")
        audio_out,err=speak_text(answer)
        if audio_out: st.audio(audio_out,format="audio/mp3")
        elif err: st.warning(err)

# IMAGES
with tabs[3]:
    st.subheader("Image studio")
    st.markdown("**Generate an image**")
    image_prompt=st.text_area("Describe the image you want",placeholder="A cinematic illustration of a futuristic city at sunrise…")
    if st.button("Generate image") and image_prompt.strip():
        with st.spinner("Trying free-tier image generation…"):
            img,err=generate_image(image_prompt,HF_TOKEN)
        if img:
            st.image(img,caption="Generated by NOVA AI",use_container_width=True)
            st.download_button("Download image",img,"nova_generated.png","image/png")
        else: st.error(err)
    st.divider()
    st.markdown("**Understand an image**")
    image_file=st.file_uploader("Upload an image to analyze",type=["png","jpg","jpeg","webp"],key="vision_image")
    if image_file:
        image=Image.open(image_file).convert("RGB")
        st.image(image,use_container_width=True)
        q=st.text_input("What should NOVA look for?",value="Describe this image and identify important details.")
        if st.button("Analyze image"):
            with st.spinner("Analyzing image…"):
                result,used=analyze_image(service,image,q,st.session_state.provider,st.session_state.model or None)
            st.markdown(result); st.caption(f"Provider: {used}")

# DATA
with tabs[4]:
    st.subheader("Data analysis")
    data_file=st.file_uploader("Upload CSV or Excel",type=["csv","xlsx"],key="data_file")
    if data_file:
        import pandas as pd
        try:
            df=pd.read_csv(data_file) if data_file.name.endswith(".csv") else pd.read_excel(data_file)
            st.write(f"Rows: {len(df):,} · Columns: {len(df.columns)}")
            st.dataframe(df.head(100),use_container_width=True)
            st.markdown("**Quick profile**")
            st.dataframe(df.describe(include="all").transpose(),use_container_width=True)
            numeric=df.select_dtypes("number").columns.tolist()
            if numeric:
                chosen=st.selectbox("Plot a numeric column",numeric)
                st.line_chart(df[chosen])
        except Exception as e: st.error(f"Could not read file: {e}")

st.divider()
st.caption("NOVA AI · Streamlit · Ollama Cloud primary · Groq fallback")
