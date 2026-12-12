# Company Policy Q&A Assistant

A Retrieval-Augmented Generation (RAG) application that answers employee questions using the internal company policy documents of Kestrel Nova Ltd.

The application retrieves relevant information from a collection of Markdown policy documents, generates responses using the Google Gemini API, and provides citations to support its answers. When the supplied policies do not contain sufficient information to answer a question, the assistant returns an appropriate refusal.

## 1. Project Overview

The Company Policy Q&A Assistant was developed to provide employees with a simple way to access information about company policies.

Instead of manually searching through multiple policy documents, employees can submit questions through a REST API and receive answers grounded in the supplied company documents.

### Key Features

- Retrieval-Augmented Generation (RAG) architecture.
- Document ingestion and text chunking.
- Semantic search using Sentence Transformers.
- Vector storage and retrieval using ChromaDB.
- Response generation using the Google Gemini API.
- Source citations containing document IDs, section numbers and supporting quotations.
- Refusal mechanism for questions not supported by the supplied documents.
- REST API built with FastAPI.
- Evaluation script for assessing responses against predefined test questions.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| FastAPI | REST API development |
| Google Gemini API | Answer generation |
| Sentence Transformers | Text embeddings |
| ChromaDB | Vector database and similarity search |
| Pandas | Data handling and evaluation support |
| Pydantic | Request validation and response schemas |
| Uvicorn | ASGI server |

## 3. Project Structure

```text
company-policy-assistant/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── ingestion.py
│   ├── retrieval.py
│   ├── generator.py
│   └── prompts.py
│
├── policies/
│   ├── 01_annual_leave_policy.md
│   ├── 02_sick_leave_policy.md
│   ├── 03_remote_and_hybrid_work_policy.md
│   ├── 04_business_travel_policy.md
│   ├── 05_expense_reimbursement_policy.md
│   ├── 06_it_equipment_and_security_policy.md
│   ├── 07_learning_and_development_policy.md
│   ├── 08_parental_leave_policy.md
│   ├── 09_code_of_conduct_gifts_policy.md
│   └── 10_working_hours_and_overtime_policy.md
│
├── data/
│   └── chroma_db/
│
├── evaluation/
│   ├── evaluate.py
│   └── results.csv
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 4. Installation and Setup

### Prerequisites

- Python 3.10 or later.
- A Google Gemini API key.
- Git (optional, for version control).

### Step 1: Clone the repository

```bash
git clone <your-repository-url>
cd company-policy-assistant
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file in the project root and add:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
PORT=8000
```

Replace the placeholder with your actual Google Gemini API key.

**Important:** Never commit your `.env` file or expose your API key in the repository.

### Step 5: Build the vector database

Run the document ingestion process to process the policy documents, generate embeddings and populate the ChromaDB collection.

```bash
python -m app.ingestion
```

The ingestion process prepares the policy documents for semantic retrieval.

## 5. Running the Application

Start the FastAPI server from the project root:

```bash
uvicorn app.main:app --reload
```

The application will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## 6. API Endpoints

### GET /health

Checks whether the API is running.

**Example response:**

```json
{
  "status": "ok"
}
```

### POST /ask

Accepts an employee's question and returns an answer supported by the company policy documents.

**Request body:**

```json
{
  "question": "How many annual leave days do employees receive after probation?"
}
```

**Example response:**

```json
{
  "question": "How many annual leave days do employees receive after probation?",
  "answered": true,
  "answer": "Full-time employees receive 20 working days of annual leave after probation.",
  "citations": [
    {
      "doc_id": "01_annual_leave_policy",
      "section": "3",
      "quote": "..."
    }
  ]
}
```

The quotation in each citation is taken from the retrieved policy text. The example above illustrates the response structure.

### Unsupported Questions

When the supplied policies do not contain sufficient information to answer a question, the assistant returns:

```json
{
  "question": "When do employee stock options vest?",
  "answered": false,
  "answer": "I could not find information about this in the supplied company policies.",
  "citations": []
}
```

## 7. RAG Architecture

The application follows a Retrieval-Augmented Generation workflow.

1. **Document ingestion:** The ten Markdown policy documents are loaded and divided into smaller text chunks.
2. **Embedding generation:** Sentence Transformers converts the text chunks into numerical vector representations.
3. **Vector storage:** The embeddings and associated document metadata are stored in ChromaDB.
4. **Question processing:** An employee submits a question through the `/ask` endpoint.
5. **Semantic retrieval:** The question is embedded and compared against the stored policy chunks to retrieve relevant information.
6. **Answer generation:** The retrieved content is passed to Google Gemini, which generates an answer using the supplied policy excerpts.
7. **Citation validation:** The application checks that generated citations refer to retrieved documents and that their quotations appear in the retrieved text.
8. **Response delivery:** The API returns the answer, citations and an `answered` status. Unsupported questions receive a refusal.

## 8. Evaluation

The application was evaluated using 15 predefined test questions covering the supplied company policies and topics not addressed by the documents.

The evaluation script is located at:

```text
evaluation/evaluate.py
```

Run the evaluation while the API server is running:

```bash
python -m evaluation.evaluate
```

The results are saved to:

```text
evaluation/results.csv
```

### Evaluation Results

| Outcome | Number |
|---|---:|
| Correct answers | 6 |
| Partially correct answers | 0 |
| Incorrect answers | 7 |
| Correct refusals | 2 |
| Wrong refusals | 0 |
| Missed refusals | 0 |
| **Total questions** | **15** |

The application achieved 8 fully successful responses out of 15 test questions, representing 53.3%.

### Evaluation Limitations

During development, the Google Gemini API free-tier daily request quota was exceeded. The API returned a `429 RESOURCE_EXHAUSTED` error, which caused affected requests to return HTTP 500 errors from the application.

After the quota reset, the evaluation was rerun successfully across all 15 questions.

The final evaluation also identified opportunities to improve retrieval relevance, answer accuracy and evaluation performance. These results are reported transparently rather than treating unsuccessful responses as successful.

## 9. Security and Configuration

- API credentials are stored in environment variables.
- The `.env` file is excluded from version control.
- The API validates incoming questions using Pydantic.
- Questions must contain between 1 and 1,000 characters.
- Generated citations are checked against retrieved policy content.

## 10. Future Improvements

Potential improvements include:

- Improving retrieval relevance and ranking.
- Evaluating alternative embedding models.
- Adding more robust citation and answer validation.
- Implementing response caching to reduce repeated API calls.
- Improving handling of external API rate limits.
- Expanding the evaluation dataset.
- Adding automated unit and integration tests.

## 11. Author

Developed as a take-home technical assignment demonstrating the implementation of a Retrieval-Augmented Generation application using Python, vector search, large language models and REST API development.