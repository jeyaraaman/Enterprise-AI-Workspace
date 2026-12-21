\# Enterprise AI Workspace



An AI-powered workspace designed to bring document intelligence, retrieval-augmented generation (RAG), and conversational AI into a unified application.



\## Overview



Enterprise AI Workspace combines a modern web interface with a Python backend and a PostgreSQL database to support document-based interactions and AI-assisted workflows.

## Screenshots

### AI Assistant
The central workspace for AI-powered conversations, document analysis, knowledge retrieval, and web research.

![AI Assistant](docs/screenshots/ai-assistant.png)

### Knowledge Base
Upload and manage enterprise documents to build a searchable knowledge base with semantic retrieval.

![Knowledge Base](docs/screenshots/knowledge-base.png)

### Authentication
Secure login interface for accessing the enterprise workspace.

![Login](docs/screenshots/login.png)

\## Technology Stack



\### Frontend

\- Next.js

\- React

\- TypeScript

\- Tailwind CSS

\- Axios

\- React Markdown



\### Backend

\- Python

\- FastAPI

\- SQLAlchemy

\- Pydantic Settings

\- Alembic

\- JWT authentication



\### Database and Infrastructure

\- PostgreSQL 16

\- pgvector

\- Docker Compose



\### AI and Document Processing

\- Ollama with a locally hosted language model

\- Retrieval-Augmented Generation (RAG)

\- PDF and DOCX document processing

\- Vector-based document retrieval



\## Architecture



```text

Enterprise AI Workspace

│

├── frontend/

│   ├── app/

│   │   ├── login/

│   │   └── documents/

│   ├── lib/

│   └── types/

│

├── backend/

│   ├── app/

│   │   ├── api/

│   │   ├── core/

│   │   ├── db/

│   │   ├── models/

│   │   ├── schemas/

│   │   └── services/

│   ├── alembic/

│   ├── scripts/

│   └── requirements.txt

│

├── docker-compose.yml

├── .env.example

└── README.md

```



\## Prerequisites



\- Python 3.11 or compatible version

\- Node.js and npm

\- Docker Desktop

\- Ollama

\- Git



\## Getting Started



\### 1. Clone the repository



```bash

git clone YOUR\_REPOSITORY\_URL

cd Enterprise-AI-Workspace

```



\### 2. Configure PostgreSQL



Create your root environment file:



```bash

copy .env.example .env

```



Update the database username, password, and database name in `.env`.



Start PostgreSQL:



```bash

docker compose up -d

```



\### 3. Configure the backend



```bash

cd backend

copy .env.example .env

```



Update `DATABASE\_URL` and `SECRET\_KEY` in `backend/.env` with your local configuration.



Create and activate a virtual environment:



```bash

python -m venv venv

venv\\Scripts\\activate

```



Install dependencies:



```bash

pip install -r requirements.txt

```



Run database migrations:



```bash

alembic upgrade head

```



Start the API:



```bash

uvicorn app.main:app --reload

```



\### 4. Configure the frontend



Open another terminal:



```bash

cd frontend

npm install

npm run dev

```



Open the application:



http://localhost:3000



The FastAPI interactive API documentation is available at:



http://localhost:8000/docs



\## Environment Variables



Environment files are intentionally excluded from version control.



Use the provided `.env.example` files as templates and configure your own credentials locally.



Never commit database passwords, JWT secrets, API keys, or private documents.



\## Security and Data Protection



\- Authentication uses JWT-based configuration.

\- Database credentials are supplied through environment variables.

\- Local environment files are excluded from Git.

\- User-uploaded documents and local database files are excluded from version control.



\## Development



Frontend commands:



```bash

npm run dev

npm run build

npm run lint

```



Backend dependencies:



```bash

pip install -r requirements.txt

```



\## Project Status



This project is under active development. Features, architecture, and documentation may evolve as the workspace progresses.



\## License



No license has been specified yet.
