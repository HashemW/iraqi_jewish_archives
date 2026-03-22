import os
import requests
import re
import time

# --- CONFIGURATION ---
API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJ0cGhidmd0aGZ3dGdvb3ZsY3VqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3MzY2ODk4MzIsImV4cCI6MjA1MjI2NTgzMn0.1XK-NxVbbyBXFySto_KhO3kNJ36GeuLSo6jinLAb4O4"
BASE_URL = "https://rtphbvgthfwtgoovlcuj.supabase.co/rest/v1/"
OUTPUT_DIR = "../perfect_archive_text"

headers = {
    "apikey": API_KEY,
    "Authorization": f"Bearer {API_KEY}"
}

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

def clean_filename(title):
    if not title:
        return "Unknown Document"
    # Remove illegal characters for Windows/Mac
    cleaned = re.sub(r'[\\/*?:"<>|]', "", str(title))
    return cleaned[:120].strip()

def fetch_table(table_name, select_query):
    """Helper function to cleanly download all rows of a Supabase table."""
    print(f"  -> Fetching mapping: {table_name}...")
    offset = 0
    limit = 1000
    all_data = []
    
    while True:
        params = {"select": select_query, "limit": limit, "offset": offset}
        response = requests.get(BASE_URL + table_name, headers=headers, params=params)
        
        if response.status_code != 200:
            print(f"     Error fetching {table_name}: {response.text}")
            break
            
        data = response.json()
        if not data:
            break
            
        all_data.extend(data)
        offset += limit
        time.sleep(0.2) # Polite delay
        
    return all_data

def run_mega_extractor():
    print("--- PHASE 1: BUILDING THE MASTER INDEX ---")
    
    # 1. Get Titles
    docs = fetch_table("documents", "id,title")
    doc_map = {d.get("id"): clean_filename(d.get("title")) for d in docs if d.get("id")}
    
    # 2. Get True Page Numbers
    images = fetch_table("page_images", "page_id,image_number")
    page_num_map = {p.get("page_id"): p.get("image_number") for p in images if p.get("page_id")}
    
    # 3. Get Page ID to Document ID Mapping
    search_idx = fetch_table("search_index", "page_id,document_id")
    page_to_doc = {s.get("page_id"): s.get("document_id") for s in search_idx if s.get("page_id")}

    print(f"\n✅ Index Built! Found {len(doc_map)} Documents.")
    print("\n--- PHASE 2: DOWNLOADING TRANSLATIONS ---")

    offset = 0
    limit = 1000
    saved_files = 0
    used_filenames = set() # To track duplicates and handle them cleanly

    while True:
        params = {
            "select": "page_id,content",
            "language": "eq.en", 
            "limit": limit,
            "offset": offset
        }
        
        response = requests.get(BASE_URL + "translation_public_view", headers=headers, params=params)
        
        if response.status_code != 200:
            print(f"Error fetching translations: {response.status_code}")
            break
            
        data = response.json()
        if not data:
            print("\n🎉 Reached the end of the database!")
            break
            
        for item in data:
            page_id = item.get("page_id")
            content = item.get("content")
            
            if not content or not page_id:
                continue
                
            # Figure out the Document Name
            doc_id = page_to_doc.get(page_id)
            title = doc_map.get(doc_id, "Unknown Archive Document")
            
            # Figure out the Page Number
            raw_page_num = page_num_map.get(page_id, "Unknown")
            if isinstance(raw_page_num, int) or str(raw_page_num).isdigit():
                page_str = f"{int(raw_page_num):03d}" # Forces 001, 002 format
            else:
                page_str = str(raw_page_num)
                
            # Construct Base Name
            base_filename = f"{title} - Page {page_str}"
            final_filename = f"{base_filename}.txt"
            
            # Handle duplicates gracefully (e.g. if the page has a "left" and "right" translation)
            counter = 2
            while final_filename in used_filenames:
                final_filename = f"{base_filename} ({counter}).txt"
                counter += 1
                
            used_filenames.add(final_filename)
            
            # Save the file
            filepath = os.path.join(OUTPUT_DIR, final_filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
                
            saved_files += 1

        print(f"  -> Successfully downloaded and saved {saved_files} pages...")
        offset += limit
        time.sleep(0.5)

    print(f"\n✅ MEGA SCRIPT COMPLETE! {saved_files} perfectly named files are waiting in the '{OUTPUT_DIR}' folder.")

if __name__ == "__main__":
    run_mega_extractor()