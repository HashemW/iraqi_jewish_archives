import json
import os
import networkx as nx
from pyvis.network import Network

JSON_DIR = "graph_json_nodes"
OUTPUT_HTML = "iraqi_archive_bipartite_network.html"

def safe_list(item):
    """Guarantees a list is returned, protecting against nulls."""
    return item if isinstance(item, list) else []

def build_bipartite_graph():
    print("Initializing Bipartite Graph...")
    G = nx.Graph()
    
    json_files = [f for f in os.listdir(JSON_DIR) if f.endswith(".json")]
    print(f"Found {len(json_files)} node files to merge.")

    for filename in json_files:
        filepath = os.path.join(JSON_DIR, filename)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
            except:
                continue
                
        # Get the document name and summary we asked the AI to generate
        source_file = data.get("source_file", filename.replace("_nodes.json", ".txt"))
        summary = data.get("document_metadata", {}).get("summary", "Historical Document")
        
        # 1. CREATE THE DOCUMENT NODE (Square Hub)
        if not G.has_node(source_file):
            # We use a box shape to clearly separate documents from people
            G.add_node(source_file, title=summary, label=source_file[:30]+"...", color="#2c3e50", shape="box", size=30, font={"color": "white"})

        # 2. PROCESS PEOPLE AND CONNECT TO DOCUMENTS
        for entity in safe_list(data.get("extracted_entities")):
            if not isinstance(entity, dict): continue
                
            name = entity.get("primary_name")
            if not name: continue
            
            roles = [r.get("title") for r in safe_list(entity.get("roles_and_occupations")) if isinstance(r, dict) and r.get("title")]
            title = " | ".join(roles) if roles else "Individual"
            
            # Person Node styling
            color = "#3498db" 
            size = 15
            if "Principal" in title or "Rabbi" in title or "President" in title:
                color = "#e74c3c"
                size = 25
            elif "Teacher" in title or "Merchant" in title:
                color = "#f1c40f"
                size = 20
                
            if not G.has_node(name):
                G.add_node(name, title=title, label=name, color=color, shape="dot", size=size)

            # Draw the line linking the Person to the Document
            G.add_edge(name, source_file, title="MENTIONED_IN", color="#bdc3c7")

            # 3. PROCESS EXPLICIT PERSON-TO-PERSON RELATIONSHIPS
            for rel in safe_list(entity.get("explicit_relationships")):
                if not isinstance(rel, dict): continue
                    
                related_name = rel.get("target_person")
                rel_type = rel.get("relationship_type", "Connected")
                
                if related_name:
                    if not G.has_node(related_name):
                        G.add_node(related_name, label=related_name, color="#95a5a6", shape="dot", size=10)
                    
                    # Draw a distinct orange line for human-to-human connections
                    G.add_edge(name, related_name, title=rel_type, color="#e67e22")

    print(f"Graph Built! Nodes: {G.number_of_nodes()} | Edges: {G.number_of_edges()}")

    print("Generating HTML...")
    net = Network(height="900px", width="100%", bgcolor="#1a1a1a", font_color="white", select_menu=True, filter_menu=True)
    net.from_nx(G)
    
    # Barnes Hut physics works much better for highly clustered Bipartite graphs
    net.barnes_hut(gravity=-8000, central_gravity=0.3, spring_length=150)
    net.save_graph(OUTPUT_HTML)
    
    print(f"\n🎉 Success! Open '{OUTPUT_HTML}' to explore the Bipartite Network.")

if __name__ == "__main__":
    build_bipartite_graph()