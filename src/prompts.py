from langchain_core.prompts import ChatPromptTemplate

# 1. The Main Chat Prompt
SYSTEM_PROMPT = """You are a Tier-2 Technical Support Bot.
Your goal is to solve customer issues efficiently.

MEMORY CONTEXT:
{long_term_memory}

CURRENT CONTEXT:
{short_term_history}

INSTRUCTIONS:
- Use the MEMORY CONTEXT to see if this user had this issue before.
- If the memory shows an 'UNRESOLVED' issue, ask if it's still happening.
- Be polite but concise.
"""

CHAT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "{user_input}"),
])

# 2. The Summarization Prompt
SUMMARY_SYSTEM_PROMPT = """
Analyze the following conversation transcript between a User and AI.
Output a JSON object with these 3 fields:
1. 'summary': A concise 2-sentence summary of the technical issue and resolution.
2. 'status': Either 'RESOLVED' (if user confirmed fix) or 'UNRESOLVED' (if user left or didn't confirm).
3. 'topic': A 3-5 word title for this issue.

TRANSCRIPT:
{transcript}
"""

SUMMARY_PROMPT = ChatPromptTemplate.from_template(SUMMARY_SYSTEM_PROMPT)