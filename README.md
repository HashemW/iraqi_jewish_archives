# Historical Network Analysis: The Iraqi Jewish Archive

<img width="1016" height="889" alt="image" src="https://github.com/user-attachments/assets/954a631c-38ba-4b04-a497-0d2c035aaefc" />

An end-to-end data engineering and NLP pipeline that transforms 79,000 pages of unstructured, translated historical documents into a fully relational Bipartite Graph Database. (Image demo of only 400 documents)

## 📖 Project Overview
The Iraqi Jewish Archive contains tens of thousands of recovered documents, ranging from school rosters to administrative letters and newspaper clippings. This project bypasses standard frontend scraping by mapping the archive's backend REST API, extracting the raw text, and utilizing Large Language Models (LLMs) to perform massive-scale Named Entity Recognition (NER) and relationship mapping.

The result is a physics-based, searchable network graph that visually maps the social, educational, and administrative web of a historical community.

## 🏗️ Architecture & Tech Stack
* **Data Extraction:** REST API mapping and asynchronous downloading.
* **NLP & NER:** `OpenAI API (gpt-4o-mini)` and `Qwen 2.5 7B (Local GPU)`.
* **Data Modeling:** Custom Bipartite JSON schema capturing Document-to-Person and Person-to-Person edges.
* **Graph Database:** `Neo4j` and `Cypher` query language.
* **Visualization:** `Pyvis` and `NetworkX`.

## ⚙️ The Engineering Pipeline

### 1. The Extraction & Batching Engine
Processing 79,000 documents sequentially is computationally expensive and prone to API rate limits. This pipeline utilizes **Micro-Batching**:
* Packages unstructured `.txt` files into 2,500-request `.jsonl` chunks to strictly manage Enqueued Token Limits.
* Leverages OpenAI's Batch API for asynchronous, high-volume processing at a 50% cost reduction.
* Features a master unpacker script that sanitizes LLM JSON outputs, handles schema hallucinations, and injects data provenance (source tracking) into every node.

### 2. The NLP Entity Disambiguation
The LLM prompt is heavily constrained using negative prompting to prevent the hallucination of non-human entities. 
* **The Institution Rule:** Prevents the model from tagging names acting as buildings (e.g., "Frank Iny" in "Frank Iny School").
* **Implied Entities:** Captures partial historical data (e.g., "Unnamed Spouse of Marcelle") to preserve graph integrity without corrupting the database with generic "Unknown" nodes.

### 3. Bipartite Graph Database (Neo4j)
Data is ingested into Neo4j using idempotent `MERGE` queries to prevent node duplication. The graph is bipartite, consisting of:
* **Document Nodes:** The historical source material.
* **Person Nodes:** Individuals extracted from the text.
* **Edges:** `MENTIONED_IN` (connecting people to documents) and dynamically generated relationship labels (e.g., `SPOUSE`, `SIBLING`, `ASSOCIATE`).

## 🔍 Proof of Concept (Visualizer)
A lightweight 400-document sample was rendered using `Pyvis` to validate the Bipartite schema. The visualization clearly identified massive administrative "hubs" (such as Acting Principal Isaac Cohen) through mathematically proven Degree Centrality. 

*(Note: The full 79,000 document database is housed locally in Neo4j to manage the extreme computational load of rendering the physics engine).*
