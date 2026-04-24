# Transfusion Reaction Case Similarity Search System

## Project Background

Transfusion reactions are dangerous situations that require emergency intervention in clinical work. When nurses and doctors face suspected transfusion reactions, they often need to quickly determine the reaction type and take corresponding measures. This system builds a symptom vector library, connects the transfusion department's reaction records and HIS nursing records, inputs the current patient's symptom sequence, retrieves similar historical cases, and recommends the "most likely reaction type" and "disposal plan" to help medical staff make quick decisions.

## Features

- **Symptom Vector Construction**: Converts symptom lists into 8-dimensional weighted vectors, supporting severity weighting
- **Case-Based Retrieval**: KNN retrieval based on cosine similarity, returning Top-K most similar historical cases
- **Reaction Type Classification**: Rule-based four-class classification: allergic/hemolytic/febrile/other
- **Match Explanation**: Generates readable symptom match/mismatch descriptions
- **CLI Color Report**: Terminal color output, including patient information, predicted type, similar cases, and disposal suggestions
- **HTML Visualization Dashboard**: Includes symptom heatmap, reaction type distribution chart, similarity bar chart

## Tech Stack

- Python 3.9+ (core engine: symptom vector, CBR, classifier)
- Node.js / TypeScript (CLI wrapper)
- scikit-learn (vector similarity calculation)
- Jinja2 (HTML templates)
- Chart.js (visualization charts)

## Installation

### Python Dependencies

```bash
pip install -r requirements.txt
```

### Node.js Dependencies

```bash
npm install
```

## Usage Examples

### Text Report

```bash
cd src && python cli.py --input ../data/sample_patient.json --format text
```

### JSON Output

```bash
cd src && python cli.py --input ../data/sample_patient.json --format json --output output.json
```

### HTML Report

```bash
cd src && python cli.py --input ../data/sample_patient.json --html --output report.html
```

### Interactive Input

```bash
cd src && python cli.py --interactive
```

### TypeScript CLI

```bash
cd src && npx ts-node cli.ts --input ../data/sample_patient.json --format text
```

## Output Format

### Text Report Structure

1. Basic patient information (Patient ID, blood product, transfusion volume)
2. Reaction type prediction (predicted type + confidence)
3. Top-K similar cases list
   - case_id, similarity score
   - matched symptoms / unmatched symptoms
   - reaction type, disposal steps
4. Disposal suggestions

### JSON Field Description

```json
{
  "patient_id": "P001",
  "predicted_reaction_type": "ALLERGIC",
  "predicted_confidence": 0.85,
  "results": [
    {
      "case_id": "C001",
      "similarity": 0.92,
      "reaction_type": "ALLERGIC",
      "matched_symptoms": ["RASH", "DYSPNEA"],
      "disposal_steps": ["Stop transfusion", "Anti-allergy treatment"]
    }
  ]
}
```

## Directory Structure

```
transfusion-reaction-similarity-search/
├── src/                        # Python source code
│   ├── __init__.py             # Package exports
│   ├── symptom_types.py        # Symptom type definitions (enums)
│   ├── models.py               # Data models (ReactionCase, CurrentPatient, SearchResult)
│   ├── symptom_vector_engine.py # Symptom vector construction engine
│   ├── cbr_engine.py           # Case-Based Retrieval engine
│   ├── reaction_classifier.py  # Reaction type classifier (rule engine)
│   ├── match_explainer.py      # Symptom match explainer
│   ├── result_ranker.py        # Search result ranking and filtering
│   ├── search_service.py       # Main search service (integrates all modules)
│   ├── data_adapter.py         # Data adapter layer (historical case loading/simulated data generation)
│   ├── config_manager.py       # Configuration manager (YAML loading, validation, hot reload)
│   ├── data_validator.py       # Data validation module
│   ├── logger.py               # Log management
│   ├── error_handler.py        # Unified error handling
│   ├── report_formatter.py     # CLI color report formatter
│   ├── report_generator.py      # HTML visualization report generator
│   └── cli.py                  # Python CLI main entry
├── scripts/                     # Auxiliary scripts
│   ├── generate_cases.py       # Generate simulated cases
│   └── eval_recall.py          # Retrieval recall evaluation
├── tests/                       # Unit tests
│   ├── test_symptom_vector.py
│   ├── test_cbr_engine.py
│   ├── test_reaction_classifier.py
│   ├── test_search_service.py
│   └── test_data_validator.py
├── templates/                   # HTML templates
│   └── report_template.html    # Jinja2 HTML report template
├── data/                        # Data directory
│   ├── reaction_cases.json     # Historical transfusion reaction cases (≥100 records)
│   └── sample_patient.json     # Sample patient data (3 symptom combinations)
├── config.yaml                  # Configuration file (symptom type weights, reaction type rules, thresholds)
├── src/cli.ts                   # TypeScript CLI entry (wraps Python engine)
├── tsconfig.json                # TypeScript configuration
├── requirements.txt             # Python dependencies
├── package.json                 # Node.js dependencies
├── .gitignore                   # Git ignore configuration
├── README.md                    # Project documentation (this file)
└── buymeacoffee.png             # Donation QR code
```

## License

MIT License
