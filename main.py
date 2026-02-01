from agent import Agent


def main():

    agent = Agent()

    while True:
        try:
            user_content = input("> ")
        except KeyboardInterrupt:
            break
        
        if not user_content:
            continue
        elif user_content.lower().strip() == "/quit":
            break
        
        print("=" * 10)
        agent.invoke(user_content)
        print("=" * 10)


if __name__ == "__main__":
    main()
