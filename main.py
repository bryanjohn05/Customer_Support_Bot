import threading
from src.bot import CustomerSupportBot


def end_session_async(bot):
    print("\n[System] Saving session in background...")
    bot.end_session()
    print("[System] Session saved successfully.\n")


def print_help():
    print("\nCommands:")
    print("  /end   → End session and save memory")
    print("  /exit  → Exit immediately (no save)")
    print("  /help  → Show this help\n")


def main():
    bot = CustomerSupportBot()

    print("=== AI Customer Support (Terminal Chat Mode) ===")
    user_id = input("Enter User ID to login: ").strip()

    if not user_id:
        print("User ID is required. Exiting.")
        return

    print("\n[System] Logging in...")
    welcome_msg = bot.login(user_id)
    print(f"\n[Assistant]: {welcome_msg}")

    print_help()

    # 🔁 CONTINUOUS CHAT LOOP
    while True:
        user_input = input("\nYou: ").strip()

        if not user_input:
            continue

        # -------- COMMANDS --------
        if user_input.lower() == "/help":
            print_help()
            continue

        if user_input.lower() == "/exit":
            print("\n[System] Exiting without saving session.")
            break

        if user_input.lower() == "/end":
            print("\n[System] Ending session...")
            threading.Thread(
                target=end_session_async,
                args=(bot,),
                daemon=True
            ).start()
            print("You may safely close the app. Goodbye 👋")
            break

        # -------- NORMAL CHAT --------
        print("\n[Assistant] Thinking...")
        try:
            response = bot.chat(user_input)
            print(f"\n[Assistant]: {response}")
        except Exception as e:
            print(f"\n❌ [Error] {e}")
            print("The assistant is still running. Try again.")


if __name__ == "__main__":
    main()
