# 🚀 CodeScout

An autonomous AI research assistant built with Python and the OpenAI SDK. CodeScout can search the web, read webpages, discover research papers, summarize academic content, maintain persistent notes, and safely execute actions through a human approval workflow.

---

## ✨ Features

- 🤖 Autonomous AI agent with tool calling
- 🌐 Web search using the Serper API
- 📄 Webpage extraction using Trafilatura
- 📚 Academic paper search using Hugging Face Papers
- 📖 Read full research papers in Markdown
- 🧠 Persistent local memory (save, search, and read notes)
- ✅ Human approval workflow for sensitive tool execution
- 🛠 Modular tool architecture for easy extension

---

## 🏗️ Project Structure

```text
CodeScout/
│
├── agent.py
├── requirements.txt
├── README.md
├── .env.example
├── notes/
│
└── tools/
    ├── web.py
    ├── papers.py
    ├── memory.py
    └── files.py
```

---

## ⚙️ Architecture

```text
                    User
                      │
                      ▼
              OpenAI Reasoning Model
                      │
          Chooses the appropriate tool
                      │
──────────────────────┼──────────────────────
                      │
     ┌────────────────┼────────────────┐
     ▼                ▼                ▼
 Web Search      Paper Search      Memory
     │                │                │
     ▼                ▼                ▼
 Web Fetch       Read Paper      Read Note
                      │
                      ▼
                Final Response
```

---

## 🛠 Available Tools

| Tool | Purpose |
|------|---------|
| `calculate()` | Mathematical calculations |
| `get_weather()` | Retrieve weather information |
| `web_search()` | Search the web using Serper |
| `web_fetch()` | Extract clean webpage content |
| `paper_search()` | Search research papers |
| `read_paper()` | Read full paper content |
| `save_note()` | Save persistent notes |
| `search_notes()` | Search saved notes |
| `read_note()` | Read saved notes |

---

## 🔒 Human Approval Workflow

Sensitive tools require user approval before execution.

Example:

```
Tool: save_note

Arguments:
{
    "title": "Python",
    "content": "Python supports object-oriented programming."
}

Approve this tool call? (yes/no):
```

This keeps the user in control of actions that modify local data.

---

## 📦 Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/code-scout.git

cd code-scout/CodeScout
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
OPENROUTER_API_KEY=your_openrouter_key
SERPER_API_KEY=your_serper_key
```

Run the agent:

```bash
python agent.py
```

---

## 💬 Example Conversation

### Web Research

```
User:
What are the latest OpenAI announcements?

Agent:
→ web_search()
→ web_fetch()
→ Final Answer
```

### Research Paper

```
User:
Summarize the FlashAttention paper.

Agent:
→ paper_search()
→ read_paper()
→ Final Answer
```

### Memory

```
User:
Save a note titled Python.

Agent:
→ save_note()

Later...

User:
Show my Python note.

Agent:
→ search_notes()
→ read_note()
```

---

## 🧰 Technologies Used

- Python 3.12
- OpenAI SDK
- OpenRouter
- Serper API
- Trafilatura
- Hugging Face Papers API



- Vector database memory
- RAG with embeddings
- Streaming responses
- MCP server support
- Multi-agent collaboration
- Conversation memory

---

## 📄 License

This project is for learning and educational purposes.

---

## 👨‍💻 Author

Developed by **Rahul** as a hands-on project to explore autonomous AI agents, tool calling, retrieval systems, and persistent memory.
