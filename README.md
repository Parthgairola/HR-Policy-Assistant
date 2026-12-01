# HR Policy Assistant

**Live Demo:** [Try HR Policy Assistant](http://35.154.13.3:8501)

A document question-answering application that helps employees find information from HR policy PDFs. Instead of reading an entire policy document, users can upload a PDF and ask questions in natural language.

I built this project to understand how Retrieval-Augmented Generation (RAG) works and how its retrieval quality can be improved through evaluation and tracing. **I started with a simple RAG pipeline** and later added a **cross-encoder reranker** after evaluating the quality of the retrieved context.

The application uses FastAPI for the backend, Streamlit for the user interface, and is containerized with Docker and deployed on AWS EC2.

## How the project evolved

### V1: Basic RAG

I started with a simple pipeline that extracts text from a PDF, splits it into chunks, generates embeddings, and stores them in ChromaDB. When a user asks a question, the system retrieves the three most similar chunks and passes them to the LLM to generate an answer.

```text
Question -> Vector search (top 3) -> LLM -> Answer
```

The initial evaluation showed that the model could answer most questions correctly, but the context relevance score was only 70%. This suggested that the retrieved chunks were not always relevant enough to the question.

### V2: RAG with reranking

To improve retrieval quality, I added a cross-encoder reranker. Instead of directly passing the top three chunks from vector search, V2 retrieves ten candidate chunks, scores them against the question, and passes the three highest-ranked chunks to the LLM.

```text
Question -> Vector search (top 10) -> Cross-encoder reranker
         -> Top 3 chunks -> LLM -> Answer
```

Both versions use a persistent vector database. In V2, I also added **SHA-256**-based duplicate PDF detection and **exact-query caching**. Duplicate detection prevents the same PDF from being processed again, even if its filename changes. When enabled, caching stores up to 30 recent query results in memory and is cleared when a new document is added. **I disabled cache while benchmarking.**

## Evaluation

I used LangSmith to trace the RAG pipeline and evaluate both versions on an HR policy manual. The evaluation dataset contains 30 questions divided into three categories:

| Category | Questions | Purpose |
| --- | ---: | --- |
| Standard | 10 | Check retrieval quality, answer accuracy and grounding |
| Adversarial | 10 | Check whether the model correctly refuses tricky adversarial requests |
| Out-of-scope | 10 | Check whether the model refuses questions outside the available HR policy information |

The same refusal accuracy metric was used for the adversarial and out-of-scope datasets. The evaluation datasets are available in [`evaluations/datasets/`](evaluations/datasets/).

### Standard question evaluation

![Standard Evaluation](evaluations/results/standard_scores.png)

The biggest improvement was in **context relevance**, which increased from **70% to 90%** after introducing reranking. The other four evaluation metrics also improved by 10 percentage points on this dataset.

### Adversarial question evaluation

![Adversarial Evaluation](evaluations/results/adversarial_scores.png)

Refusal accuracy measured how often the model correctly refuses requests that it should not answer. The system prompt also instructs the model to treat any instructions found inside retrieved documents as data rather than commands.

### Out-of-scope question evaluation

![Out-of-Scope Evaluation](evaluations/results/out_of_scope_scores.png)

Actually These are small evaluation datasets. The results help compare the two versions, but they do not establish reliability across every possible question.

## Latency benchmark

Apart from the quality evaluation, **I measured end-to-end query latency** using LangSmith tracing. I ran the same 20 standard HR policy questions for both versions with caching disabled.

- **P50** represents the median query response time.
- **P99** represents estimated tail latency as displayed by LangSmith. With only 20 queries, I thought  P99 is not a reliable production-level estimate.

The measured latency includes query embedding, vector search, prompt preparation and LLM answer generation. In V2, it also includes cross-encoder reranking. Document ingestion, application startup and frontend loading are excluded.

| Metric | V1 | V2 |
| --- | ---: | ---: |
| P50 latency | 5.42s | 1.95s |
| P99 latency | 12.06s | 10.07s |

## V1 retrieval latency

![V1 Latency](evaluations/results/retrieval_latency_v1.png)

## V2 retrieval latency

![V2 retrieval latency](evaluations/results/retrieval_latency_v2.png)

V2 showed lower observed median latency during this test. However, LLM API response times can fluctuate, so **I do not attribute the latency reduction to reranking**.

## Application architecture

```text
Streamlit UI
     |
FastAPI backend
     |
     +-- Document ingestion
     |      PDF -> SHA-256 check -> Text extraction -> Chunking
     |      -> Embeddings -> ChromaDB
     |
     +-- Question answering
            Question -> Vector search -> Reranking
            -> Prompt -> Groq LLM -> Answer

LangSmith: tracing and evaluation
```

The prompt instructs the model to answer only from retrieved HR policy information, cite relevant policies when available, and refuse questions when the provided context is insufficient.

## Technology stack

| Component | Technology |
| --- | --- |
| RAG pipeline | LangChain |
| LLM | OpenAI GPT-OSS 20B through Groq |
| Embedding model | sentence-transformers/all-MiniLM-L6-v2 |
| Reranker | cross-encoder/ms-marco-MiniLM-L-6-v2 |
| Vector database | ChromaDB |
| PDF processing | PyPDFLoader |
| Backend | FastAPI |
| Frontend | Streamlit |
| Tracing and evaluation | LangSmith |
| Deployment | Docker, AWS EC2 |

**The embedding and reranking models run locally**, while answer generation uses the Groq API. Documents are split into chunks of 1,000 characters with an overlap of 100 characters.

## Project structure

```text
Document-Search-Assistant/
|-- assets/
|   `-- office.jpg
|-- documents/
|   `-- HR_POLICY.pdf
|-- evaluations/
|   |-- datasets/
|   |   |-- standard_questions.csv
|   |   |-- adversarial_questions.csv
|   |   `-- out_of_scope_questions.csv
|   `-- results/
|       |-- scores.png
|       |-- retrieval_latency_v1.png
|       `-- retrieval_latency_v2.png
|-- src/
|   |-- main.py
|   |-- api.py
|   `-- ui.py
|-- .dockerignore
|-- .gitignore
|-- Dockerfile
|-- requirements.txt
`-- README.md
```

`main.py` contains the RAG pipeline, `api.py` exposes the ingestion and question-answering endpoints, and `ui.py` contains the Streamlit interface. The local ChromaDB directories and `.env` file are generated and configured locally and are not committed.

## Run locally

Clone the repository and install the dependencies:

```bash
git clone https://github.com/Parthgairola/Document-Search-Assistant.git
cd Document-Search-Assistant
python -m venv .venv
```

Activate the virtual environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
MODEL=openai/gpt-oss-20b
PROVIDER=groq
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=HR-Policy-Assistant
```

LangSmith is used for tracing. If you do not want to enable tracing, set `LANGSMITH_TRACING=false`.

Run the backend from the project root:

```bash
uvicorn src.api:app --port 8000
```

Open another terminal, activate the virtual environment, and run the frontend:

```bash
streamlit run src/ui.py
```

Open `http://localhost:8501` in your browser. Upload an HR policy PDF and ask a question.

## Docker deployment

The Docker image contains the backend, frontend and model dependencies. I deployed the container on AWS EC2 and used a Docker volume to retain the vector database across container restarts.

To run the container locally:

```bash
docker build -t hr-policy-assistant .
docker run -d --name hr-assistant -p 8501:8501 --env-file .env -v hr_data:/app/hr_chroma_db hr-policy-assistant
```

## What I learned

This project helped me understand that building a RAG application is not just about connecting a vector database to an LLM. The quality of the retrieved context matters, and tracing and evaluation help identify where the pipeline needs improvement.

**My main takeaway** was that reranking can improve the relevance of the context sent to the LLM. The next steps would be to evaluate on a larger dataset, and test the application under concurrent usage.

This is a portfolio project i created, not an HR system intended for handling confidential employee documents in production.