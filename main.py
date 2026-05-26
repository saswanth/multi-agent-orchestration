import os
import sys
from dotenv import load_dotenv
from orchestrator import Orchestrator

load_dotenv()


def main():
    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        print("Error: SARVAM_API_KEY is not set. Copy .env.example to .env and add your key.")
        sys.exit(1)

    model = os.getenv("SARVAM_MODEL", "sarvam-m")
    max_revisions = int(os.getenv("MAX_REVISIONS", "3"))

    topic = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "The impact of artificial intelligence on the future of work"

    orchestrator = Orchestrator(api_key=api_key, model=model, max_revisions=max_revisions)
    orchestrator.run(topic)


if __name__ == "__main__":
    main()
