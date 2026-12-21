# Enterprise AI Workspace

An AI-powered enterprise workspace combining document intelligence, Retrieval-Augmented Generation (RAG), conversational AI, intelligent agent orchestration, and web research in a unified application.

## Overview

Enterprise AI Workspace is a full-stack application designed to make enterprise information more accessible through AI-powered conversations and document-based knowledge retrieval.

The application combines a Next.js frontend, FastAPI backend, PostgreSQL database with pgvector, and locally hosted language models through Ollama.

Users can interact with the AI assistant, manage documents, retrieve relevant information, and access AI-assisted research workflows.

## Screenshots

### AI Assistant

The central workspace for AI-powered conversations, document analysis, knowledge retrieval, and web research.

![AI Assistant](docs/screenshots/ai-assistant.png)

### Knowledge Base

Upload and manage enterprise documents to build a searchable knowledge base with semantic retrieval.

![Knowledge Base](docs/screenshots/knowledge-base.png)

### Authentication

Login interface for accessing the enterprise workspace.

![Login](docs/screenshots/login.png)

## Key Features

- **AI-powered conversations:** Interact with an AI assistant through a conversational interface.
- **Document intelligence:** Process and manage PDF and DOCX documents.
- **Retrieval-Augmented Generation (RAG):** Retrieve relevant document information to support AI-generated responses.
- **Semantic search:** Use vector-based retrieval to find relevant document content.
- **Agent orchestration:** Coordinate AI services and tools through an agent orchestration layer.
- **Web research:** Integrate web search tools into AI-assisted workflows.
- **Source extraction:** Extract information from retrieved web sources.
- **Local AI inference:** Integrate locally hosted language models through Ollama.
- **Authentication:** JWT-based authentication for application access.

## Technology Stack

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS
- Axios
- React Markdown

### Backend

- Python
- FastAPI
- SQLAlchemy
- Pydantic Settings
- Alembic
- JWT Authentication

### Database and Infrastructure

- PostgreSQL 16
- pgvector
- Docker Compose

### AI and Document Processing

- Ollama with a locally hosted language model
- Retrieval-Augmented Generation (RAG)
- Embedding Service
- PDF and DOCX document processing
- Vector-based document retrieval
- Agent Orchestration
- Web Search Integration
- Source Extraction

## System Architecture

The application follows a frontend-backend architecture with dedicated services for document processing, retrieval, AI orchestration, and external research.

```mermaid
flowchart TB
    USER["User"]

    subgraph FRONTEND["Frontend Layer"]
        UI["Next.js Application"]
        CHATUI["AI Assistant"]
        DOCUI["Document Management"]
        UI --> CHATUI
        UI --> DOCUI
    end

    subgraph BACKEND["Backend Layer"]
        API["FastAPI REST API"]
        AUTH["Authentication - JWT"]
        CHAT["Chat API"]
        DOC["Document API"]
        AGENT["Agent Orchestrator"]

        API --> AUTH
        API --> CHAT
        API --> DOC
        CHAT --> AGENT
    end

    subgraph AI["AI and Retrieval Services"]
        RAG["RAG Service"]
        EMB["Embedding Service"]
        LLM["LLM Service"]
        OLLAMA["Ollama - Local LLM"]
        SEARCH["Web Search Tools"]
        SOURCE["Source Extraction"]

        AGENT --> RAG
        AGENT --> LLM
        AGENT --> SEARCH
        SEARCH --> SOURCE
        LLM --> OLLAMA
    end

    subgraph DATA["Database Layer"]
        DB[("PostgreSQL 16 + pgvector")]
    end

    USER --> UI
    UI --> API
    DOC --> EMB
    EMB --> DB
    RAG --> DB
    AUTH --> DB
    CHAT --> DB
```

## Project Structure

```text
Enterprise-AI-Workspace/
│
├── frontend/
│   ├── app/
│   │   ├── login/
│   │   └── documents/
│   ├── lib/
│   ├── types/
│   ├── package.json
│   └── README.md
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   │       ├── agent/
│   │       └── tools/
│   ├── alembic/
│   ├── scripts/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── docs/
│   └── screenshots/
│       ├── ai-assistant.png
│       ├── knowledge-base.png
│       └── login.png
│
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## Prerequisites

Make sure the following tools are installed:

- Python 3.11 or compatible version
- Node.js and npm
- Docker Desktop
- Ollama
- Git

## Getting Started

Follow these steps to run the project locally.

### 1. Clone the Repository

```bash
git clone https://github.com/jeyaraaman/Enterprise-AI-Workspace.git
cd Enterprise-AI-Workspace
```

### 2. Configure PostgreSQL

Create the root environment file from the provided template.

**Windows CMD:**

```cmd
copy .env.example .env
```

Update the database username, password, and database name in `.env`.

Start PostgreSQL using Docker Compose:

```bash
docker compose up -d
```

The database uses PostgreSQL 16 with pgvector and is exposed on port `5433`.

Check the container status:

```bash
docker compose ps
```

### 3. Configure the Backend

Navigate to the backend directory:

```bash
cd backend
```

Create the backend environment file:

```cmd
copy .env.example .env
```

Update the following settings in `backend/.env`:

- `DATABASE_URL`
- `SECRET_KEY`
- Other application settings as required.

Create a Python virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```cmd
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run database migrations:

```bash
alembic upgrade head
```

Start the FastAPI development server:

```bash
uvicorn app.main:app --reload
```

Backend API:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

### 4. Configure Ollama

Install and start Ollama on your machine.

Make sure the language model configured in your backend is available locally.

You can check available models using:

```bash
ollama list
```

If the configured model has not been downloaded, obtain the corresponding model using Ollama before using the AI features.

### 5. Configure the Frontend

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the Next.js development server:

```bash
npm run dev
```

Open the application:

```text
http://localhost:3000
```

## Environment Variables

Environment files are intentionally excluded from version control.

The repository includes example environment files:

- `.env.example`
- `backend/.env.example`

Use these files as templates and configure your own local credentials.

Important configuration values include:

| Variable | Purpose |
|---|---|
| `POSTGRES_USER` | PostgreSQL username |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_DB` | Database name |
| `DATABASE_URL` | Backend database connection |
| `SECRET_KEY` | JWT signing secret |
| `ALGORITHM` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiration setting |

Never commit database passwords, JWT secrets, API keys, access tokens, or private documents.

## API Documentation

The backend exposes REST API endpoints through FastAPI.

Once the backend is running, access the interactive API documentation at:

```text
http://localhost:8000/docs
```

The API supports the application's authentication, document management, chat, and conversation workflows.

## Development

### Frontend Commands

Run these commands inside the `frontend` directory.

Start the development server:

```bash
npm run dev
```

Create a production build:

```bash
npm run build
```

Run ESLint:

```bash
npm run lint
```

### Backend Commands

Run these commands inside the `backend` directory with the virtual environment activated.

Install dependencies:

```bash
pip install -r requirements.txt
```

Run database migrations:

```bash
alembic upgrade head
```

Start the development server:

```bash
uvicorn app.main:app --reload
```

Run the test suite:

```bash
pytest
```

## Security and Data Protection

- Authentication uses JWT-based configuration.
- Database credentials are supplied through environment variables.
- Local environment files are excluded from Git.
- User-uploaded documents and local database files are excluded from version control.
- Example environment files contain placeholders rather than real credentials.

Always keep production credentials and private user data outside the public repository.

## Project Status

**Status: Under Active Development**

Enterprise AI Workspace is an evolving full-stack AI application. Features, architecture, integrations, and documentation may change as development progresses.

## Future Improvements

Potential areas for continued development include:

- Enhanced RAG retrieval and response quality.
- Improved agent tool orchestration.
- Expanded document processing capabilities.
- Better source attribution and web research workflows.
- Automated testing and deployment.
- Production-ready security and monitoring.

## License

No license has been specified yet.