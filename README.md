# AVC Group Corporate Assistant

An intelligent multi-agent corporate chatbot designed to streamline internal operations for Finance, Legal, and Project Management departments.

## Overview

This system leverages Large Language Models (LLMs) and Retrieval-Augmented Generation (RAG) to provide accurate, context-aware answers based on internal AVC Group documentation. It features specialized agents that route queries to the appropriate domain expert.

## Key Features

*   **Multi-Agent Architecture**: Dedicated agents for **Finance**, **Legal**, and **Project Management**, plus an intelligent router to dispatch queries.
*   **RAG Pipeline**: Advanced document retrieval using **Pinecone** vector database and OpenAI embeddings to answer from uploaded knowledge bases.
*   **Telegram Integration**: Seamless interaction via a robust Telegram bot interface.
*   **Feedback Loop**: Integrated user feedback mechanism (Like/Dislike/Comments) to improve system performance.
*   **Multilingual Support**: Automatically detects and responds in **Russian**, **Kazakh**, or **English**.

## Architecture Setup

### Prerequisites

*   Python 3.10+
*   Docker & Docker Compose (optional)
*   Pinecone API Key
*   OpenAI API Key
*   Telegram Bot Token

### Installation

1.  **Clone the repository**
    ```bash
    git clone <repository_url>
    cd <repository_name>
    ```

2.  **Environment Configuration**
    Create a `.env` file based on `.env.example`:
    ```bash
    cp .env.example .env
    # Edit .env with your API keys
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Ingest Knowledge Base**
    Place your corporate documents (PDF, DOCX, TXT) in the `data/` directory.
    ```bash
    python scripts/ingest_documents.py
    ```

### Running the Application

**Local Development:**
```bash
uvicorn backend.main:app --reload
```

**Docker Deployment:**
```bash
docker-compose up --build
```

### Telegram Webhook Setup (Crucial for Bot to Work)

Since Telegram needs to send messages to your local machine, you need a public URL.

1.  **Install & Start ngrok**
    Expose your local backend port (default 8000):
    ```bash
    ngrok http 8000
    ```
    Copy the `https` URL (e.g., `https://xyz.ngrok-free.app`).

2.  **Set the Webhook**
    Run the setup script and paste your ngrok URL when prompted:
    ```bash
    python scripts/set_webhook.py
    ```

3.  **Verify**
    The script will confirm if the webhook was set successfully. Your bot is now live!

## Usage

1.  Start the bot service.
2.  Open your Telegram bot.
3.  Send a message / start query (e.g., "What is the budget for Project X?", "Draft a widely used NDA").
4.  The system will route your request to the correct agent and provide an answer with citations.

## Tech Stack

*   **Backend**: FastAPI
*   **AI orchestration**: LangChain
*   **Vector DB**: Pinecone
*   **LLM**: GPT-4o-mini
*   **Language**: Python
