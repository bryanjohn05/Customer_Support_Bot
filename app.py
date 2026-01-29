import chainlit as cl
import threading
from src.bot import CustomerSupportBot


# -----------------------------------
# Background save (non-blocking)
# -----------------------------------
def end_session_async(bot: CustomerSupportBot):
    bot.end_session()


# -----------------------------------
# Chat start (runs once per browser tab)
# -----------------------------------
@cl.on_chat_start
async def on_chat_start():
    bot = CustomerSupportBot()

    cl.user_session.set("bot", bot)
    cl.user_session.set("logged_in", False)
    cl.user_session.set("user_id", None)

    await cl.Message(
        content=(
            "👋 **Welcome to AI Customer Support!**\n\n"
            "Please enter your **User ID** to begin."
        )
    ).send()


# -----------------------------------
# Message handler (runs on every input)
# -----------------------------------
@cl.on_message
async def on_message(message: cl.Message):
    bot: CustomerSupportBot = cl.user_session.get("bot")
    logged_in = cl.user_session.get("logged_in")

    user_input = message.content.strip()

    if not user_input:
        return

    # =================================
    # LOGIN FLOW
    # =================================
    if not logged_in:
        user_id = user_input

        await cl.Message(content="🔐 Logging you in...").send()

        try:
            welcome_msg = bot.login(user_id)
        except Exception as e:
            await cl.Message(content=f"❌ Login failed: {e}").send()
            return

        cl.user_session.set("logged_in", True)
        cl.user_session.set("user_id", user_id)

        await cl.Message(
            content=(
                f"✅ **Logged in as `{user_id}`**\n\n"
                f"{welcome_msg}\n\n"
                "**You can now chat normally.**\n\n"
                "**Commands:**\n"
                "- `/end` → End session & save\n"
                "- `/exit` → Exit without saving"
            )
        ).send()
        return

    # =================================
    # COMMANDS
    # =================================
    if user_input.lower() == "/exit":
        await cl.Message(
            content="👋 Exiting without saving session. Goodbye!"
        ).send()
        await cl.close()
        return

    if user_input.lower() == "/end":
        await cl.Message(
            content="💾 Saving session in background..."
        ).send()

        threading.Thread(
            target=end_session_async,
            args=(bot,),
            daemon=True
        ).start()

        # 🔁 RESET STATE (THIS IS THE KEY)
        cl.user_session.set("logged_in", False)
        cl.user_session.set("user_id", None)

        await cl.Message(
            content=(
                "✅ **Session saved successfully!**\n\n"
                "👋 You can start a new session now.\n\n"
                "**Please enter your User ID to begin.**"
            )
        ).send()
        return

    # =================================
    # NORMAL CHAT
    # =================================
    thinking = cl.Message(content="🤖 Thinking...")
    await thinking.send()

    try:
        response = bot.chat(user_input)
        thinking.content = response
        await thinking.update()
    except Exception as e:
        thinking.content = f"❌ Error: {e}"
        await thinking.update()
