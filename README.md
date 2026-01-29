# 🤖 AI Customer Support Bot

An intelligent **AI-powered customer support assistant** built with **Azure OpenAI**, **Pinecone**, and **Chainlit**.  
It supports **multi-user sessions**, **long-term memory**, **issue tracking**, and works in **CLI, Streamlit, and Chainlit UI**.

---

## ✨ Features

- 🔐 User-based login (session-aware)
- 🧠 Long-term memory using **Pinecone vector database**
- 💬 Natural conversational chat powered by **Azure OpenAI**
- 📜 Session history stored locally with SQLite
- 🔁 Restore unresolved issues on login
- 🧾 Automatic session summarization & storage
- 🔄 `/end` command saves session and restarts login
- 🚪 `/exit` command exits without saving
- 🌐 Multiple interfaces:
  - Terminal (CLI)
  - Chainlit Chat UI (recommended)

---

## 📁 Project Structure

```
Customer_Support_Bot/
├── .chainlit/
├── .files/
├── src/
│   ├── __init__.py
│   ├── bot.py
│   ├── config.py
│   ├── memory_manager.py
│   ├── models.py
│   ├── prompts.py
│
├── .env
├── app.py
├── main.py
├── chainlit.md
├── README.md
├── recreate_index.py
├── requirements.txt
├── session_cache.db
└── .gitignore
```

---

## ⚙️ Prerequisites

- Python **3.10+**
- Azure OpenAI account
- Pinecone account

---

## 🔐 Environment Variables (`.env`)

```env
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_DEPLOYMENT_NAME=gpt-4.1
AZURE_EMBEDDING_DEPLOYMENT=text-embedding-3-small

PINECONE_API_KEY=your_pinecone_key
PINECONE_INDEX_NAME=customer-support
PINECONE_ENV=us-east-1
```

---

## 🧠 Pinecone Index Setup

Run once:

```bash
python recreate_index.py
```

Ensure Pinecone index dimension matches embedding model.

---

## ▶️ Run the Bot

### Terminal (CLI)
```bash
python main.py
```





### Chainlit UI
```bash
chainlit run app.py
Open: http://localhost:8000
```

---

## 🧠 Memory Design

- Session summaries stored in Pinecone
- User-isolated namespaces
- Vector similarity for recall
- SQLite for short-term history

---

