"""Ask one question from the command line."""
import argparse
import json

from .qa import answer


def main():
    parser = argparse.ArgumentParser(description="Ask the HR handbook")
    parser.add_argument("question")
    args = parser.parse_args()
    print(json.dumps(answer(args.question), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
