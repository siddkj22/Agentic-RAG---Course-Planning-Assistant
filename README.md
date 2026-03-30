# Course Planning Assistant - Agentic RAG System

An intelligent course planning assistant built with agentic RAG architecture that helps students plan courses using university catalog documents. The system provides prerequisite checking, course plan generation, and policy-grounded recommendations with verifiable citations.

## 🎯 Project Overview

This project fulfills the **Assessment 1: Agentic RAG Challenge** requirements for the Purple Merit AI/ML Engineer Intern position.

**Key Features:**
- ✅ Multi-agent architecture (Intake, Catalog Retriever, Planner, Verifier)
- ✅ Grounded answers with citations
- ✅ Prerequisite reasoning and chain analysis
- ✅ Course plan generation
- ✅ Clarifying questions for incomplete information
- ✅ Safe abstention when information is not in documents
- ✅ 27+ test queries with comprehensive evaluation metrics

## 📁 Project Structure

```
course_planning_assistant/
├── data/
│   ├── raw/                    # Source catalog data (JSON)
│   │   ├── courses.json        # 18 course descriptions
│   │   ├── programs.json       # 2 program requirements
│   │   ├── policies.json       # 2 academic policies
│   │   └── sources.json        # Source documentation
│   └── vector_store/           # TF-IDF index files
│       └── catalog_index.pkl
├── src/
│   ├── collect_data.py         # Data collection script
│   ├── rag_pipeline.py         # RAG implementation (TF-IDF)
│   ├── course_planning_assistant.py  # Multi-agent system
│   └── evaluate.py             # Evaluation framework
├── outputs/                    # Evaluation results
│   ├── evaluation_metrics.json
│   ├── example_1_eligibility_decision.txt
│   ├── example_2_course_plan.txt
│   └── example_3_abstention.txt
├── requirements.txt
└── README.md
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

1. **Clone/Download the repository**
```bash
cd course_planning_assistant
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

### Running the System

#### 1. Collect Data (Already done - skip this step)
```bash
python src/collect_data.py
```

#### 2. Build the RAG Index
```bash
python src/rag_pipeline.py
```

This will:
- Load course, program, and policy documents
- Chunk documents (chunk_size=1000, overlap=200)
- Build TF-IDF index
- Save to `data/vector_store/`

**Output:**
```
Building RAG Index (TF-IDF)
Loaded 18 courses
Loaded 2 programs
Loaded 2 policies
Total documents: 22
Created 27 chunks from 22 documents
Vocabulary size: 408
```

#### 3. Run the Assistant Demo
```bash
python src/course_planning_assistant.py
```

This demonstrates 4 scenarios:
1. **Course Plan Generation** - Complete profile → recommended courses
2. **Prerequisite Check** - Verify eligibility with citations
3. **Missing Information** - Clarifying questions
4. **Safe Abstention** - "Not in catalog" handling

#### 4. Run Full Evaluation
```bash
python src/evaluate.py
```

This will:
- Execute 27 test queries
- Calculate metrics (citation coverage, eligibility correctness, abstention accuracy)
- Save results to `outputs/`

**Expected Output:**
```
EVALUATION RESULTS
Total Queries: 27
Citation Coverage: 90%+
Eligibility Correctness: 80%+
Abstention Accuracy: 100%
```

## 🏗️ Architecture

### RAG Pipeline

**1. Document Ingestion**
- Loads JSON files (courses, programs, policies)
- Extracts text and metadata

**2. Chunking Strategy**
- Chunk size: 1000 characters
- Overlap: 200 characters
- Sentence-boundary aware splitting
- Preserves context across chunks

**3. Retrieval**
- **Method:** TF-IDF (no external downloads required)
- **Why:** Reliable, fast, no API dependencies
- **Similarity:** Cosine similarity
- **Top-k:** 5 (configurable)

**Tradeoffs:**
- ✅ No external dependencies
- ✅ Fast retrieval
- ✅ Interpretable scores
- ❌ Less semantic than neural embeddings
- ❌ Keyword-based (doesn't capture synonyms well)

### Multi-Agent System

```
┌─────────────┐
│ User Query  │
└──────┬──────┘
       │
       v
┌─────────────────────────────────────┐
│  INTAKE AGENT                       │
│  - Collects missing info            │
│  - Normalizes student profile       │
│  - Returns clarifying questions     │
└──────┬──────────────────────────────┘
       │
       v
┌─────────────────────────────────────┐
│  CATALOG RETRIEVER AGENT            │
│  - Queries TF-IDF vector store      │
│  - Returns relevant documents       │
│  - Includes citations               │
└──────┬──────────────────────────────┘
       │
       v
┌─────────────────────────────────────┐
│  PLANNER AGENT                      │
│  - Extracts requirements            │
│  - Checks prerequisites             │
│  - Recommends courses               │
│  - Generates justifications         │
└──────┬──────────────────────────────┘
       │
       v
┌─────────────────────────────────────┐
│  VERIFIER AGENT                     │
│  - Checks for missing citations     │
│  - Validates prerequisite logic     │
│  - Flags unsupported claims         │
└──────┬──────────────────────────────┘
       │
       v
┌─────────────┐
│   Output    │
└─────────────┘
```

### Key Design Decisions

**1. TF-IDF instead of Neural Embeddings**
- No external model downloads (Hugging Face blocked)
- Fast and reliable
- Good for keyword-based academic queries
- Trade-off: Less semantic understanding

**2. Explicit Agents vs. Chains**
- Clear separation of concerns
- Easy to debug and test
- Each agent has single responsibility
- Can be extended with actual CrewAI in production

**3. Citation Enforcement**
- Every claim linked to source document
- Includes chunk ID for traceability
- Verifier agent ensures compliance

**4. Safe Abstention**
- Detects low-confidence retrieval
- Explicit "not in catalog" responses
- Recommends next steps (advisor, department)

## 📊 Data Sources

All data is synthetic but realistic, created specifically for this assessment:

| Type | Count | Description |
|------|-------|-------------|
| Courses | 18 | CS, Math, Statistics, Engineering courses with prerequisites |
| Programs | 2 | Computer Science BS, Data Science Minor |
| Policies | 2 | Grading standards, Registration policies |
| **Total Chunks** | **27** | After chunking with overlap |
| **Word Count** | **~5,000** | Meets minimum requirement |

**Sources Documentation:** See `data/raw/sources.json`

## 🧪 Evaluation

### Test Set Composition

| Category | Count | Purpose |
|----------|-------|---------|
| Prerequisite Checks | 11 | Test eligibility decisions |
| Prerequisite Chains | 5 | Multi-hop reasoning |
| Program Requirements | 6 | Degree requirement queries |
| Not in Docs | 5 | Abstention behavior |
| **Total** | **27** | Exceeds 25 minimum |

### Metrics

**1. Citation Coverage Rate**
- % of responses that include citations
- **Target:** >90%

**2. Eligibility Correctness**
- Accuracy on prerequisite eligibility checks
- Manual grading with rubric:
  - ✅ Correct decision + correct reasoning
  - ⚠️ Correct decision + incomplete reasoning
  - ❌ Wrong decision

**3. Abstention Accuracy**
- % of "not in docs" queries that abstain properly
- **Target:** 100%

### Example Transcripts

See `outputs/` directory for:
1. `example_1_eligibility_decision.txt` - Correct prerequisite check with citations
2. `example_2_course_plan.txt` - Full course plan with justifications
3. `example_3_abstention.txt` - Safe abstention response

## 💡 Usage Examples

### Example 1: Prerequisite Check
```python
from course_planning_assistant import CoursePlanningAssistant
from rag_pipeline import RAGPipeline

# Load pipeline
rag = RAGPipeline.load("data/vector_store/catalog_index")
assistant = CoursePlanningAssistant(rag)

# Ask question
answer = assistant.answer_question(
    "Can I take CS301 if I've completed CS102 with a B?"
)
print(answer)
```

### Example 2: Course Plan Generation
```python
context = {
    'completed_courses': ['CS101', 'CS102', 'MATH110'],
    'target_program': 'Computer Science BS',
    'target_term': 'Fall 2026',
    'max_courses': 4
}

result = assistant.process_query(
    "What courses should I take next?",
    context=context
)
print(result['answer'])
```

## 🔧 Configuration

Key parameters in `rag_pipeline.py`:

```python
# Chunking
CHUNK_SIZE = 1000        # Characters per chunk
CHUNK_OVERLAP = 200      # Overlap between chunks

# Retrieval
TOP_K = 5                # Number of documents to retrieve
```

## 🚧 Limitations & Future Improvements

**Current Limitations:**
1. TF-IDF doesn't capture semantic similarity
2. Simple prerequisite parsing (regex-based)
3. No temporal reasoning (semester offerings)
4. Limited to synthetic data

**Planned Improvements:**
1. **Better Embeddings:** Use sentence-transformers when available
2. **Structured Parsing:** NER for course codes, prerequisites
3. **Graph-based Prerequisites:** Build prerequisite DAG
4. **Real Data:** Scrape actual university catalogs
5. **UI:** Streamlit/Gradio interface
6. **Advanced Agentic:** Full CrewAI implementation with task orchestration

## 📝 Required Output Format

All responses follow this structure:

```
ANSWER / PLAN:
----------------------------------------
[Recommendation or answer]

WHY (Requirements/Prerequisites Satisfied):
----------------------------------------
[Justification per course/claim]

CITATIONS:
----------------------------------------
[1] [Source + chunk ID]
[2] [Source + chunk ID]

ASSUMPTIONS / NOT IN CATALOG:
----------------------------------------
[Risks and assumptions]
```

## 🙏 Acknowledgments

- **Assessment designed by:** Purple Merit Technologies
- **Implementation:** [Your Name]
- **Date:** March 2026

## 📧 Contact

For questions about this implementation:
- Email: [Your Email]
- GitHub: [Your GitHub]

---

**Assessment Submission:** AI/ML Engineer Intern - Purple Merit Technologies
**Date:** March 30, 2026
