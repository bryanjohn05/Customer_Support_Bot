from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.messages import SystemMessage, trim_messages, HumanMessage
from src.memory_manager import MemoryManager
from src.config import get_azure_llm


class CustomerSupportBot:
    def __init__(self):
        self.llm = get_azure_llm()
        self.memory_manager = MemoryManager()
        self.current_user_id = None

        # --- PROMPT SETUP ---
        system_prompt = """You are a Tier-2 Technical Support Bot.
        Your goal is to solve customer issues efficiently.

        MEMORY CONTEXT:
        {long_term_memory}
        """

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{user_input}"),
        ])

        # --- SAFETY: TOKEN TRIMMER ---
        self.trimmer = trim_messages(
            max_tokens=2000,
            strategy="last",
            token_counter=self.llm,
            include_system=True,
        )

        # --- CHAIN ---
        chain = (
                self.prompt
                | self.trimmer
                | self.llm
        )

        # --- HISTORY WRAPPER ---
        self.chain_with_history = RunnableWithMessageHistory(
            chain,
            self.memory_manager.get_session_history,
            input_messages_key="user_input",
            history_messages_key="history",
        )

    def login(self, user_id):
        self.current_user_id = user_id
        print(f"\n--- User {user_id} Logged In ---")

        # 1. Check Active Session (SQLite)
        history_obj = self.memory_manager.get_session_history(user_id)
        messages = history_obj.messages

        if len(messages) > 0:
            short_transcript = "\n".join([f"{m.type}: {m.content}" for m in messages[:5]])
            topic_prompt = f"Identify the specific technical topic of this conversation in 3 to 5 words. Do not use quotes. Conversation:\n{short_transcript}"
            topic = self.llm.invoke(topic_prompt).content.strip()
            return f"Welcome back! I've restored your active session regarding **{topic}**."

        # 2. Check Unresolved Past Issues (Pinecone)
        unresolved = self.memory_manager.check_unresolved_issues(user_id)
        if unresolved:
            topic = unresolved.get('topic', 'previous issue')
            # Inject context so the bot knows to ask about it
            history_obj.add_message(
                SystemMessage(content=f"CONTEXT: User has an unresolved issue '{topic}'. Ask if it is fixed."))
            return f"Welcome back! Last time we were working on **{topic}**. Is this now resolved?"

        return "Welcome! How can I help you today?"

    def chat(self, user_input):
        # 1. Fetch Long-Term Context (RAG)
        long_term_context = self.memory_manager.get_relevant_history(
            self.current_user_id, user_input
        )

        # 2. Run the Chain
        response = self.chain_with_history.invoke(
            {
                "user_input": user_input,
                "long_term_memory": long_term_context
            },
            config={"configurable": {"session_id": self.current_user_id}}
        )

        return response.content

    def end_session(self):
        if not self.current_user_id:
            return

        print("\n[System] Ending session...")

        # 1. Get messages from SQLite
        history_obj = self.memory_manager.get_session_history(self.current_user_id)
        messages = history_obj.messages

        if messages:
            # 2. Save to Pinecone
            # (Make sure src/memory_manager.py has the try/except block to catch Azure errors!)
            self.memory_manager.summarize_and_store(self.current_user_id, messages)

            # 3. Wipe SQLite
            history_obj.clear()
            print("[System] Session cleared and saved.")

    # --- NEW METHODS BELOW (These were missing!) ---

    def get_active_issues(self):
        """
        Fetches the list of unresolved issues for the sidebar.
        This fixes the AttributeError.
        """
        if not self.current_user_id:
            return []

        # Calls the function we added to MemoryManager
        return self.memory_manager.get_all_active_issues(self.current_user_id)

    def mark_issue_resolved(self, issue_id):
        """
        Handles the 'Fixed' button click.
        Updates Pinecone AND injects a note into chat history.
        """
        if not self.current_user_id:
            return

        # 1. Update Pinecone
        self.memory_manager.update_issue_status(self.current_user_id, issue_id, "RESOLVED")

        # 2. Update Chat History (using HumanMessage to avoid Azure Safety Filter errors)
        history_obj = self.memory_manager.get_session_history(self.current_user_id)

        history_obj.add_message(
            HumanMessage(
                content="(User Action: I have clicked the 'Fixed' button on the dashboard to resolve this issue.)")
        )