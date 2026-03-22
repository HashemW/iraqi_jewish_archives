import os
import json

# --- CONFIGURATION ---
TEXT_DIR = "../perfect_archive_text"
BASE_OUTPUT_FILE = "iraqi_archive_batch"
MODEL_TO_USE = "gpt-4o-mini" 
MAX_REQUESTS_PER_FILE = 2500  # Stays safely under the 50k limit

SYSTEM_PROMPT = """You are an expert data engineer building a Graph Database from historical archives.
Extract data from the provided text into the exact JSON schema requested. 

CRITICAL RULES FOR ENTITIES:
1. FULL NAMES ONLY: You must extract at least a first and last name (e.g., "Isaac Cohen"). DO NOT extract single-word first names unless they are historically obvious. 
2. NO TITLES AS NAMES: DO NOT extract job titles, offices, or committees as people (e.g., DO NOT extract "Chairman", "Office", "Committee"). 
3. HUMAN ONLY: Do not extract schools, buildings, or events as people.
4. IMPLIED ENTITIES: If a person is unnamed but has a clear relationship to a named person, extract them as an implied entity (e.g., "Unnamed Spouse of Marcelle").

CRITICAL RULES FOR RELATIONSHIPS:
1. Only extract explicit person-to-person relationships stated in the text. If it is just a list of names, leave relationships empty [].

JSON SCHEMA:
{
  "document_metadata": {
    "summary": "A 1-sentence description of what this document is (e.g., A school roster, a business letter)."
  },
  "extracted_entities": [
    {
      "primary_name": "First Last",
      "roles_and_occupations": [{"title": "Student", "timeframe": "1962"}],
      "locations": [{"type": "Residence", "address_or_city": "Baghdad"}],
      "explicit_relationships": [
        {
          "target_person": "Name of the other person",
          "relationship_type": "Parent, Sibling, Associate, etc"
        }
      ]
    }
  ]
}"""

def create_batch_files():
    all_files = [f for f in os.listdir(TEXT_DIR) if f.endswith(".txt")]
    print(f"Packaging {len(all_files)} files for the Batch API...")
    
    file_index = 1
    current_file = None
    
    for i, filename in enumerate(all_files):
        # Open a new file if we hit the 40k limit or if it's the very first file
        if i % MAX_REQUESTS_PER_FILE == 0:
            if current_file:
                current_file.close()
            output_name = f"{BASE_OUTPUT_FILE}_part{file_index}.jsonl"
            current_file = open(output_name, 'w', encoding='utf-8')
            print(f"📁 Creating {output_name}...")
            file_index += 1

        file_path = os.path.join(TEXT_DIR, filename)
        with open(file_path, 'r', encoding='utf-8') as f:
            text_content = f.read().strip()
            
        if len(text_content) < 10:
            continue

        request_obj = {
            "custom_id": filename, 
            "method": "POST",
            "url": "/v1/chat/completions",
            "body": {
                "model": MODEL_TO_USE,
                "temperature": 0.1,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Document Name: {filename}\n\nText:\n{text_content}"}
                ]
            }
        }
        
        current_file.write(json.dumps(request_obj) + '\n')

    if current_file:
        current_file.close()

    print(f"🎉 Success! Your archive has been split into {file_index - 1} uploadable batch files.")

if __name__ == "__main__":
    create_batch_files()