import os
from dotenv import load_dotenv
from resemble import Resemble

def test_setup():
    """Test if the environment is properly configured"""
    
    print("🧪 Testing Audiobook App Setup...")
    print("=" * 50)
    
    # Test 1: Load environment variables
    print("1. Loading environment variables...")
    load_dotenv()
    
    api_key = os.getenv('RESEMBLE_API_KEY')
    project_id = os.getenv('RESEMBLE_PROJECT_ID') 
    voice_id = os.getenv('RESEMBLE_VOICE_ID')
    
    if api_key:
        print("   ✅ RESEMBLE_API_KEY found")
    else:
        print("   ❌ RESEMBLE_API_KEY not found")
        
    if project_id:
        print("   ✅ RESEMBLE_PROJECT_ID found")
    else:
        print("   ❌ RESEMBLE_PROJECT_ID not found")
        
    if voice_id:
        print("   ✅ RESEMBLE_VOICE_ID found")
    else:
        print("   ❌ RESEMBLE_VOICE_ID not found")
    
    # Test 2: Check required packages
    print("\n2. Checking required packages...")
    
    packages = [
        ('streamlit', 'streamlit'), 
        ('pdfplumber', 'pdfplumber'), 
        ('resemble', 'resemble'), 
        ('python-dotenv', 'dotenv'), 
        ('pydub', 'pydub'), 
        ('requests', 'requests')
    ]
    
    for package_name, import_name in packages:
        try:
            __import__(import_name)   # ✅ fixed
            print(f"   ✅ {package_name}")
        except ImportError:
            print(f"   ❌ {package_name} - Not installed")
    
    # Test 3: Check sample files
    print("\n3. Checking sample files...")
    
    if os.path.exists('uploads/sample_book.pdf'):
        print("   ✅ uploads/sample_book.pdf found")
    else:
        print("   ❌ uploads/sample_book.pdf not found")
        
    if os.path.exists('uploads/myvoice.wav'):
        print("   ✅ uploads/myvoice.wav found")
    else:
        print("   ❌ uploads/myvoice.wav not found")
    
    # Test 4: Test Resemble AI connection (if API key exists)
    if api_key:
        print("\n4. Testing Resemble AI connection...")
        try:
            Resemble.api_key(api_key)
            projects = Resemble.v2.projects.all(page_size=10, page=1)
            print("   ✅ Resemble AI connection successful")
            print(projects)
            
            if projects and 'items' in projects and len(projects['items']) > 0:
                print(f"   ✅ Found {len(projects['items'])} project(s)")
            else:
                print("   ⚠  No projects found")
                
        except Exception as e:
            print(f"   ❌ Resemble AI connection failed: {str(e)}")
    else:
        print("\n4. ⏭ Skipping Resemble AI test (no API key)")
    
    print("\n" + "=" * 50)
    print("🏁 Setup test completed!")
    print("\nTo run the app: streamlit run app.py")


# ✅ Correct entry point
if __name__ == "__main__":
    test_setup()
