# The Ontology Engineering for Agentic AI Handbook — Companion Code

Official chapter-wise companion repository for **The Ontology Engineering for Agentic AI Handbook** by **Rajesh Ranjan Mahapatra**.

Every chapter has its own directory (`ch01/` through `ch30/`) containing executable Python laboratories, OWL/RDFS/SHACL/ShEx/SKOS/RDF 1.2 artefacts, fixtures and automated `pytest` verification suites. Shared Saffron Appliances teaching ontologies, datasets and shapes live in [`shared/pack/`](./shared/pack/).

> **Teaching-case note:** Saffron Appliances, Harbour Clinic, Northline Engineering and all associated customer, unit and warranty records are fictional teaching cases created solely to make every ontology, constraint, query and agent tool reproducible end to end.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q ch01/ ch02/ ch03/ ch04/ ch05/
```

Some OWL 2 DL reasoning laboratories (Chapters 3 and 5) also invoke [ROBOT](http://robot.obolibrary.org/) with HermiT/ELK (`java -jar robot.jar`).

## Chapter-Wise Code Index

| Chapter | Title & Folder | Contents |
|---|---|---|
| Chapter 01 | [1. Ontology Engineering: Foundations, Meaning and History](./ch01/) | 2 lab(s) / script(s) |
| Chapter 02 | [2. Why Enterprise Agents Need Shared Meaning](./ch02/) | 4 lab(s) / script(s) |
| Chapter 03 | [3. Conceptual Modeling, Identity and Foundational Ontologies](./ch03/) | 9 lab(s) / script(s) |
| Chapter 04 | [4. RDF, Turtle and RDFS](./ch04/) | 4 lab(s) / script(s) |
| Chapter 05 | [5. OWL, SKOS and Shared Vocabularies](./ch05/) | 4 lab(s) / script(s) |
| Chapter 06 | [6. SHACL, Validation and Closed-World Constraints](./ch06/) | Shared pack (`shared/pack/`) |
| Chapter 07 | [7. SPARQL, Querying and Reasoning Engines](./ch07/) | Shared pack (`shared/pack/`) |
| Chapter 08 | [8. Knowledge Graph Architecture and Graph Databases](./ch08/) | Shared pack (`shared/pack/`) |
| Chapter 09 | [9. Building, Integrating and Enriching Knowledge Graphs](./ch09/) | Shared pack (`shared/pack/`) |
| Chapter 10 | [10. Graph Machine Learning and Knowledge Graphs for Agents](./ch10/) | Shared pack (`shared/pack/`) |
| Chapter 11 | [11. Embeddings, Vector Search and RAG Foundations](./ch11/) | Shared pack (`shared/pack/`) |
| Chapter 12 | [12. Production, Agentic and Multimodal RAG](./ch12/) | Shared pack (`shared/pack/`) |
| Chapter 13 | [13. GraphRAG Architectures and Ontology-Grounded Retrieval](./ch13/) | Shared pack (`shared/pack/`) |
| Chapter 14 | [14. Semantic Layers, Operational Ontologies and Agent Tools](./ch14/) | Shared pack (`shared/pack/`) |
| Chapter 15 | [15. Graph Architecture, Knowledge Modeling and Agent Memory](./ch15/) | Shared pack (`shared/pack/`) |
| Chapter 16 | [16. Graph-Based Reasoning, Orchestration and Agent Evaluation](./ch16/) | 4 lab(s) / script(s) |
| Chapter 17 | [17. Ontology Engineering Methodologies](./ch17/) | 14 lab(s) / script(s) |
| Chapter 18 | [18. Requirements, Competency Questions and Conceptual Design](./ch18/) | 11 lab(s) / script(s) |
| Chapter 19 | [19. The Twelve-Step Method, Alignment and LLM-Assisted Engineering](./ch19/) | 25 lab(s) / script(s) |
| Chapter 20 | [20. Ontology Design Patterns and Pattern Languages](./ch20/) | 15 lab(s) / script(s) |
| Chapter 21 | [21. Applied Patterns, Anti-Patterns and Ontology Quality](./ch21/) | 53 lab(s) / script(s) |
| Chapter 22 | [22. Python, SHACL, Reasoning and Protégé](./ch22/) | 8 lab(s) / script(s) |
| Chapter 23 | [23. Neo4j, Modeling and Query Operations](./ch23/) | 4 lab(s) / script(s) |
| Chapter 24 | [24. GraphRAG, MCP, Hybrid Retrieval and Evaluation](./ch24/) | 5 lab(s) / script(s) |
| Chapter 25 | [25. Healthcare and Biomedical Knowledge Graphs](./ch25/) | 3 lab(s) / script(s) |
| Chapter 26 | [26. Industry Applications and Cross-Industry Patterns](./ch26/) | 4 lab(s) / script(s) |
| Chapter 27 | [27. Evaluating Ontologies, GraphRAG and Agentic Systems](./ch27/) | 1 lab(s) / script(s) |
| Chapter 28 | [28. Governance, Data Protection, Security and Operations](./ch28/) | Shared pack (`shared/pack/`) |
| Chapter 29 | [29. Vendors, Careers, Team Design and Build-versus-Buy](./ch29/) | 3 lab(s) / script(s) |
| Chapter 30 | [30. Pitfalls, Myths and the Road Ahead](./ch30/) | 1 lab(s) / script(s) |

## Author & Links

- **Author:** Rajesh Ranjan Mahapatra — Enterprise AI & Agentic Systems Architect (**B.Tech in Computer Science**, **MBA from XLRI Jamshedpur**)
- **Website:** https://rajeshrmahapatra.com
- **LinkedIn:** https://linkedin.com/in/rajeshranjanmahapatra
- **Amazon Author Page:** https://amazon.com/stores/author/B0HQPJXTBD
- **Repository:** https://github.com/rajesh1008/ontology-engineering-for-agentic-ai
