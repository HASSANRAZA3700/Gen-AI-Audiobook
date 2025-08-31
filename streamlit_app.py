import streamlit as st
import pdfplumber
import pyttsx3
import requests
import tempfile
import os
import time
from pathlib import Path
import io
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
RESEMBLE_API_KEY = os.getenv('RESEMBLE_API_KEY')
RESEMBLE_PROJECT_ID = os.getenv('RESEMBLE_PROJECT_ID')
RESEMBLE_VOICE_ID = os.getenv('RESEMBLE_VOICE_ID')

# Check if Resemble AI configuration is properly set
def check_resemble_config():
    """Check if Resemble AI configuration is properly set"""
    missing_configs = []
    
    if not RESEMBLE_API_KEY or RESEMBLE_API_KEY == "#Your Resemble.ai API":
        missing_configs.append("RESEMBLE_API_KEY")
    
    if not RESEMBLE_PROJECT_ID or RESEMBLE_PROJECT_ID == "#Your Project ID":
        missing_configs.append("RESEMBLE_PROJECT_ID")
    
    if not RESEMBLE_VOICE_ID or RESEMBLE_VOICE_ID == "#Your Voice ID":
        missing_configs.append("RESEMBLE_VOICE_ID")
    
    return missing_configs

# Check configuration at startup
RESEMBLE_CONFIG_MISSING = check_resemble_config()

class AudiobookGenerator:
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        self.chunks = []
        self.local_audio_files = []
        self.cloned_audio_files = []
    
    def extract_text_from_pdf(self, pdf_file):
        """Extract text from PDF using pdfplumber"""
        try:
            text = ""
            with pdfplumber.open(pdf_file) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text
        except Exception as e:
            st.error(f"Error extracting text from PDF: {str(e)}")
            return None
    
    def prepare_text(self, text):
        """Prepare text for TTS (no chunking, treat as single audio)"""
        text = text.replace('\n', ' ').replace('\r', ' ')
        text = ' '.join(text.split())  # Remove extra whitespace
        return text
    
    def generate_local_tts(self, text, progress_bar=None):
        """Generate local TTS audio using pyttsx3 for full text"""
        try:
            if progress_bar:
                progress_bar.progress(0.1, text="Initializing TTS engine...")
            
            engine = pyttsx3.init()
            
            voices = engine.getProperty('voices')
            if voices:
                engine.setProperty('voice', voices[0].id)
            engine.setProperty('rate', 150)
            engine.setProperty('volume', 0.9)
            
            if progress_bar:
                progress_bar.progress(0.3, text="Generating audio...")
            
            output_file = os.path.join(self.temp_dir, "local_tts.wav")
            engine.save_to_file(text, output_file)
            engine.runAndWait()
            
            if progress_bar:
                progress_bar.progress(1.0, text="Local TTS generation completed!")
            
            self.local_audio_file = output_file
            return True
        except Exception as e:
            st.error(f"Error generating local TTS: {str(e)}")
            return False
    
    def upload_to_temporary_host(self, audio_file):
        """Upload audio file to temporary hosting service"""
        try:
            with open(audio_file, 'rb') as f:
                upload_response = requests.post('https://bashupload.com', files={'file': f})
                upload_response.raise_for_status()
                
                response_text = upload_response.text
                for line in response_text.splitlines():
                    if line.strip().startswith('wget'):
                        public_url = line.strip().split()[1]
                        return public_url
            return None
        except Exception as e:
            st.error(f"Error uploading to temporary host: {str(e)}")
            return None
    
    def clone_voice_with_resemble(self, audio_file, progress_bar=None):
        """Clone voice using Resemble AI API"""
        try:
            if RESEMBLE_CONFIG_MISSING:
                st.error("❌ Resemble AI configuration is missing. Update `.env` file.")
                return None
            
            if progress_bar:
                progress_bar.progress(0.1, text="Uploading audio to temporary host...")
            
            public_url = self.upload_to_temporary_host(audio_file)
            if not public_url:
                return None
            
            if progress_bar:
                progress_bar.progress(0.3, text="Calling Resemble AI API...")
            
            api_url = f"https://app.resemble.ai/api/v2/projects/{RESEMBLE_PROJECT_ID}/clips"
            headers = {
                'Authorization': f'Token {RESEMBLE_API_KEY}',
                'Content-Type': 'application/json'
            }
            payload = {
                "voice_uuid": RESEMBLE_VOICE_ID,
                "body": f"<resemble:convert src='{public_url}'></resemble:convert>"
            }
            
            response = requests.post(api_url, headers=headers, json=payload)
            response.raise_for_status()
            
            data = response.json()
            if data.get('success'):
                clip_uuid = data['item']['uuid']
                clip_url = f"https://app.resemble.ai/api/v2/projects/{RESEMBLE_PROJECT_ID}/clips/{clip_uuid}"
                
                for i in range(30):
                    response = requests.get(clip_url, headers={'Authorization': f'Token {RESEMBLE_API_KEY}'})
                    response.raise_for_status()
                    data = response.json()
                    
                    if data.get('item') and data['item'].get('audio_src'):
                        audio_src_url = data['item']['audio_src']
                        audio_response = requests.get(audio_src_url)
                        audio_response.raise_for_status()
                        return audio_response.content
                    time.sleep(2)
                
                st.error("Timeout waiting for voice cloning to complete")
                return None
            else:
                st.error(f"Resemble AI API error: {data.get('message', 'Unknown error')}")
                return None
                
        except Exception as e:
            st.error(f"Error cloning voice: {str(e)}")
            return None
    
    def clone_audio(self, progress_bar=None):
        """Clone the local TTS audio using Resemble AI"""
        if not hasattr(self, 'local_audio_file') or not os.path.exists(self.local_audio_file):
            st.error("No local audio file found. Please generate local TTS first.")
            return False
        
        cloned_audio_data = self.clone_voice_with_resemble(self.local_audio_file, progress_bar)
        if cloned_audio_data:
            self.cloned_audio_file = os.path.join(self.temp_dir, "cloned_audio.wav")
            with open(self.cloned_audio_file, 'wb') as f:
                f.write(cloned_audio_data)
            return True
        else:
            return False

def main():
    st.set_page_config(page_title="AI Audiobook Generator", page_icon="🎧", layout="wide")
    
    # 🎨 Custom reddish-brown theme
    st.markdown("""
        <style>
        .stApp {
            background: linear-gradient(135deg, #5C3D2E 0%, #8B5E3C 100%);
            color: #FBE9E7;
        }
        h1, h2, h3 {
            color: #FFD8BE !important;
            font-family: 'Trebuchet MS', sans-serif;
        }
        section[data-testid="stSidebar"] {
            background-color: #3E2723;
            color: #FBE9E7;
        }
        .stButton>button {
            background: #A0522D;
            color: white;
            border-radius: 12px;
            font-weight: bold;
        }
        .stButton>button:hover {
            background: #C1744F;
            color: black;
        }
        .stProgress>div>div>div>div {
            background-color: #FFD8BE;
        }
        .streamlit-expanderHeader {
            background: #4E342E;
            color: #FFD8BE;
            font-weight: bold;
        }
        </style>
    """, unsafe_allow_html=True)
    
    st.title("🎧 AI Audiobook Generator")
    st.markdown("Convert your PDF books into audiobooks with AI voice cloning!")
    
    # Session state
    if 'generator' not in st.session_state:
        st.session_state.generator = AudiobookGenerator()
    if 'text_extracted' not in st.session_state:
        st.session_state.text_extracted = False
    if 'local_tts_generated' not in st.session_state:
        st.session_state.local_tts_generated = False
    if 'voice_cloned' not in st.session_state:
        st.session_state.voice_cloned = False
    if 'full_text' not in st.session_state:
        st.session_state.full_text = ""
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        st.info("💡 Full text processed as one audio file")
        if RESEMBLE_CONFIG_MISSING:
            st.error(f"❌ Missing: {', '.join(RESEMBLE_CONFIG_MISSING)}")
        else:
            st.success("✅ Resemble AI Configured")
    
    # Step 1: Upload
    uploaded_file = st.file_uploader("📚 Upload PDF", type="pdf")
    if uploaded_file is not None:
        with st.spinner("Extracting text..."):
            text = st.session_state.generator.extract_text_from_pdf(uploaded_file)
            if text:
                cleaned_text = st.session_state.generator.prepare_text(text)
                st.session_state.full_text = cleaned_text
                st.session_state.text_extracted = True
                st.success("✅ Text extracted!")
                st.text_area("📖 Preview", value=text[:500] + "..." if len(text) > 500 else text, height=150)
    
    # Step 2: Local TTS
    if st.session_state.text_extracted and not st.session_state.local_tts_generated:
        if st.button("🔊 Generate Local TTS"):
            progress = st.progress(0, text="Generating narration...")
            success = st.session_state.generator.generate_local_tts(st.session_state.full_text, progress)
            if success:
                st.session_state.local_tts_generated = True
                st.success("✅ Local narration ready!")
                st.rerun()
    
    if st.session_state.local_tts_generated and hasattr(st.session_state.generator, 'local_audio_file'):
        st.audio(st.session_state.generator.local_audio_file, format="audio/wav")
        with open(st.session_state.generator.local_audio_file, "rb") as f:
            st.download_button("⬇️ Download Narration", f.read(), "local_tts.wav", "audio/wav")
    
    # Step 3: Voice Clone
    if st.session_state.local_tts_generated and not st.session_state.voice_cloned:
        if not RESEMBLE_CONFIG_MISSING:
            if st.button("🎭 Clone with Resemble AI"):
                progress = st.progress(0, text="Cloning voice...")
                success = st.session_state.generator.clone_audio(progress)
                if success:
                    st.session_state.voice_cloned = True
                    st.success("✅ Voice cloned!")
                    st.rerun()
        else:
            st.warning("⚠️ Resemble AI not configured")
    
    if st.session_state.voice_cloned and hasattr(st.session_state.generator, 'cloned_audio_file'):
        st.audio(st.session_state.generator.cloned_audio_file, format="audio/wav")
        with open(st.session_state.generator.cloned_audio_file, "rb") as f:
            st.download_button("⬇️ Download Cloned Audiobook", f.read(), "cloned_audiobook.wav", "audio/wav")
    
    # Reset
    st.markdown("---")
    if st.button("🔄 Reset"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

if __name__ == "__main__":
    main()
