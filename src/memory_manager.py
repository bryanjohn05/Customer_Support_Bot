


import time
import re
from langchain_community.chat_message_histories import SQLChatMessageHistory
from src.config import get_embeddings, get_pinecone_index, get_azure_llm
from src.models import SessionSummary

class MemoryManager:
    def __init__(self):
        self.embeddings = get_embeddings()
        self.index = get_pinecone_index()
        self.llm = get_azure_llm()
        # This connection string creates the file automatically
        self.db_connection = "sqlite:///session_cache.db"

    def get_session_history(self, session_id: str):
        """
        Factory function: Returns the history object for a specific user.
        """
        return SQLChatMessageHistory(
            session_id=session_id,
            connection=self.db_connection
        )

    def get_relevant_history(self, user_id, query, k=3):
        """
        Smart RAG with Time-Awareness:
        1. If user asks "What was my last issue?", we fetch many and SORT BY DATE.
        2. If user asks "Fix my Docker", we search by SIMILARITY.
        """

        # 🛡REQUIRED SAFETY GUARD
        if not query or not isinstance(query, str):
            return ""

        # 1. DETECTION: Is this a generic history request?
        history_keywords = ["previous", "last", "past", "history", "earlier", "before", "remember", "recall"]
        is_history_request = any(word in query.lower() for word in history_keywords)

        if is_history_request:
            search_term = "technical issue summary status resolved unresolved error fix"
            fetch_k = 10
            print(f"[Memory] History request detected. Fetching top {fetch_k} recent items.")
        else:
            search_term = query
            fetch_k = k

        # ALWAYS embed before Pinecone query
        query_vector = list(self.embeddings.embed_query(search_term))

        if not query_vector:
            print("[Memory] Empty embedding vector. Skipping Pinecone lookup.")
            return ""


        # 2. QUERY PINECONE (VALID IN v7)
        results = self.index.query(
            namespace=str(user_id),
            vector=query_vector,
            top_k=fetch_k,
            include_metadata=True
        )

        if not results["matches"]:
            return "No relevant past history found."

        matches = results["matches"]

        # 3. POST-PROCESSING
        if is_history_request:
            matches.sort(key=lambda x: x["metadata"].get("timestamp", 0), reverse=True)
            matches = matches[:k]
        else:
            matches = [m for m in matches if m["score"] > 0.45]
            matches.sort(key=lambda x: x["metadata"].get("timestamp", 0), reverse=True)

        if not matches:
            return "No relevant past history found."

        # 4. FORMAT OUTPUT
        context_text = "--- PAST INTERACTIONS ---\n"
        for match in matches:
            meta = match["metadata"]
            context_text += f"- Date: {meta.get('date', 'Unknown')}\n"
            context_text += f"- Issue: {meta.get('topic', 'Unknown')}\n"
            context_text += f"- Summary: {meta.get('summary', 'Unknown')}\n"
            context_text += f"- Status: {meta.get('status', 'Unknown')}\n\n"

        return context_text



    def check_unresolved_issues(self, user_id):
        """Checks if the LAST session ended badly."""
        # Generic query to fetch recent stuff
        query_vector = list(self.embeddings.embed_query("technical issue"))

        if not query_vector:
            return None


        results = self.index.query(
            namespace=str(user_id),
            vector=query_vector,
            top_k=5,
            include_metadata=True
        )

        if not results['matches']:
            return None

        # Sort by timestamp (Newest first)
        matches = results['matches']
        matches.sort(key=lambda x: x['metadata'].get('timestamp', 0), reverse=True)

        latest_memory = matches[0]['metadata']

        if latest_memory.get('status') == 'UNRESOLVED':
            return latest_memory

        return None

    def summarize_and_store(self, user_id, chat_history_messages):
        """
        Summarizes session.
        If RESOLVED, it checks for a linked Issue ID in the text to close it 100% accurately.
        """
        if not chat_history_messages:
            return

        # Prepare transcript
        transcript = "\n".join([f"{msg.type}: {msg.content}" for msg in chat_history_messages])

        # --- NEW LOGIC: Look for the Breadcrumb ---
        # We scan the text for "(Issue ID: user_123_456)"
        linked_issue_id = None
        id_match = re.search(r"\(Issue ID: (.*?)\)", transcript)
        if id_match:
            linked_issue_id = id_match.group(1)
            print(f"[System] Found linked Issue ID in context: {linked_issue_id}")

        # 1. Generate Summary (Standard Logic)
        structured_llm = self.llm.with_structured_output(SessionSummary)
        prompt = f"Analyze the following support transcript. Extract the topic, summary, and status (RESOLVED/UNRESOLVED).\n\nTRANSCRIPT:\n{transcript}"

        try:
            result = structured_llm.invoke(prompt)
        except Exception as e:
            print(f"[Azure Error] Could not summarize: {e}")
            return

        # 2. Embed & Save Current Session (Standard Logic)
        text_to_embed = f"{result.topic}: {result.summary}"
        vector = self.embeddings.embed_query(text_to_embed)
        timestamp = time.time()
        record_id = f"{user_id}_{int(timestamp)}"

        self.index.upsert(
            vectors=[{
                "id": record_id,
                "values": vector,
                "metadata": {
                    "user_id": user_id,
                    "summary": result.summary,
                    "topic": result.topic,
                    "status": result.status,
                    "date": time.strftime("%Y-%m-%d"),
                    "timestamp": timestamp
                }
            }],
            namespace=str(user_id)
        )
        print(f"[System] Saved current session: {result.topic} ({result.status})")


        # 4. HYPER-ACCURATE AUTO-CLOSE LOGIC
        if result.status == "RESOLVED":
            print(f"[System] Resolution detected. Checking for cleanup...")


            if linked_issue_id:
                print(f"    Direct Hit! Closing linked ticket: {linked_issue_id}")
                try:
                    self.index.update(
                        id=linked_issue_id,
                        set_metadata={"status": "RESOLVED"},
                        namespace=str(user_id)
                    )
                except Exception as e:
                    print(f"   -> Error updating linked ticket: {e}")

            else:
                matches = self.index.query(
                    namespace=str(user_id),
                    vector=vector,
                    filter={"status": "UNRESOLVED"},
                    top_k=5,
                    include_metadata=True
                )

                for match in matches['matches']:
                    old_topic = match['metadata'].get('topic', '').lower()
                    new_topic = result.topic.lower()
                    score = match['score']

                    old_words = set(w for w in old_topic.split() if len(w) > 3)
                    new_words = set(w for w in new_topic.split() if len(w) > 3)
                    has_common_word = not old_words.isdisjoint(new_words)

                    if score > 0.70 or (has_common_word and score > 0.60):
                        print(f"   -> 🧹 Auto-closing similar ticket: {match['id']} (Score: {score:.2f})")
                        self.index.update(
                            id=match['id'],
                            set_metadata={"status": "RESOLVED"},
                            namespace=str(user_id)
                        )






    # Add this inside class MemoryManager:

    def get_all_active_issues(self, user_id):
        """Fetches UNRESOLVED issues with their unique IDs."""
        dummy_vector = self.embeddings.embed_query("technical issue")

        results = self.index.query(
            namespace=str(user_id),
            vector=dummy_vector,
            filter={"status": "UNRESOLVED"},  # Simple filter is enough now!
            top_k=10,
            include_metadata=True
        )

        issues = []
        if results['matches']:
            for match in results['matches']:
                meta = match['metadata']
                # Sort by timestamp locally if needed, or rely on top_k
                issues.append({
                    "id": match['id'],  # <--- CRITICAL: WE NEED THIS ID
                    "topic": meta.get('topic', 'Unknown Issue'),
                    "date": meta.get('date', 'Unknown Date'),
                    "timestamp": meta.get('timestamp', 0)
                })

        # Sort by newest first
        issues.sort(key=lambda x: x['timestamp'], reverse=True)
        return issues

    def update_issue_status(self, user_id, issue_id, new_status="RESOLVED"):
        """Directly updates the metadata in Pinecone without re-embedding."""
        try:
            self.index.update(
                id=issue_id,
                set_metadata={"status": new_status},
                namespace=str(user_id)
            )
            return True
        except Exception as e:
            print(f"Error updating issue: {e}")
            return False