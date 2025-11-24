from __future__ import annotations

from pathlib import Path


def main() -> None:
    print("Loading secrets from Notion (stub) ...")
    secrets_path = Path(".env.local")
    secrets_path.write_text("NOTION_API_TOKEN=dummy-token\n")
    print(f"Wrote placeholder secrets to {secrets_path.resolve()}")


if __name__ == "__main__":
    main()
