import os
import json
from neo4j import GraphDatabase

# --- CONFIGURATION ---
URI = "bolt://localhost:7687" 
USER = "neo4j"
PASSWORD = "password" 
JSON_DIR = "graph_json_nodes"

def safe_list(item):
    return item if isinstance(item, list) else []

class ArchiveGraphIngester:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def ingest_document_data(self, data):
        with self.driver.session() as session:
            # .strip() guarantees no hidden spaces break our connections
            source_file = data.get("source_file", "Unknown Document").strip()
            summary = data.get("document_metadata", {}).get("summary", "Historical Document").strip()
            
            session.execute_write(self._merge_document, source_file, summary)

            for entity in safe_list(data.get("extracted_entities")):
                if not isinstance(entity, dict): continue
                    
                name = entity.get("primary_name")
                if not name: continue
                name = name.strip()
                
                roles = [r.get("title") for r in safe_list(entity.get("roles_and_occupations")) if isinstance(r, dict) and r.get("title")]
                roles_str = ", ".join(roles).strip() if roles else "Unknown"

                session.execute_write(self._merge_person, name, roles_str)
                
                # Guaranteed Connection
                session.execute_write(self._merge_mentioned_in, name, source_file)

                for rel in safe_list(entity.get("explicit_relationships")):
                    if not isinstance(rel, dict): continue
                        
                    target_name = rel.get("target_person")
                    rel_type = rel.get("relationship_type", "RELATED_TO")
                    
                    if target_name:
                        target_name = target_name.strip()
                        session.execute_write(self._merge_person, target_name, "Unknown")
                        session.execute_write(self._merge_relationship, name, target_name, str(rel_type))

    # --- CYPHER QUERY FUNCTIONS ---
    @staticmethod
    def _merge_document(tx, source_file, summary):
        query = """
        MERGE (d:Document {filename: $source_file})
        ON CREATE SET d.summary = $summary
        """
        tx.run(query, source_file=source_file, summary=summary)

    @staticmethod
    def _merge_person(tx, name, roles_str):
        query = """
        MERGE (p:Person {name: $name})
        ON CREATE SET p.roles = $roles_str
        """
        tx.run(query, name=name, roles_str=roles_str)

    @staticmethod
    def _merge_mentioned_in(tx, person_name, source_file):
        # Using MERGE on the nodes guarantees they connect, even if a typo occurred
        query = """
        MERGE (p:Person {name: $person_name})
        MERGE (d:Document {filename: $source_file})
        MERGE (p)-[:MENTIONED_IN]->(d)
        """
        tx.run(query, person_name=person_name, source_file=source_file)

    @staticmethod
    def _merge_relationship(tx, person_name, target_name, rel_type):
        # Sanitize the relationship label for Neo4j (e.g. "Brother-in-law" -> "BROTHER_IN_LAW")
        safe_rel_type = rel_type.upper().replace(" ", "_").replace("-", "_")
        safe_rel_type = "".join(c for c in safe_rel_type if c.isalnum() or c == '_')
        
        if not safe_rel_type:
            safe_rel_type = "RELATED_TO"

        # Dynamically injecting the label using Python f-strings
        query = f"""
        MERGE (p1:Person {{name: $person_name}})
        MERGE (p2:Person {{name: $target_name}})
        MERGE (p1)-[r:{safe_rel_type}]->(p2)
        """
        tx.run(query, person_name=person_name, target_name=target_name)

if __name__ == "__main__":
    print("Connecting to Neo4j...")
    ingester = ArchiveGraphIngester(URI, USER, PASSWORD)
    
    json_files = [f for f in os.listdir(JSON_DIR) if f.endswith(".json")]
    print(f"Found {len(json_files)} node files. Beginning ingestion...\n")

    processed = 0
    for filename in json_files:
        filepath = os.path.join(JSON_DIR, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                ingester.ingest_document_data(data)
                processed += 1
                if processed % 50 == 0:
                    print(f" -> Ingested {processed} files...")
        except Exception as e:
            print(f"Error on {filename}: {e}")

    ingester.close()
    print(f"\n🎉 Success! All files securely merged into Neo4j with explicit relationship labels.")