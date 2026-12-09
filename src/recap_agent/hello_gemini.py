import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


def main() -> None:
    load_dotenv()
    model = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    response = model.invoke("Responda em uma frase curta: o que é uma daily meeting?")
    print(response.text)


if __name__ == "__main__":
    main()
