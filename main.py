# Copyright (C) 2026 Jesus Nava
# SPDX-License-Identifier: AGPL-3.0-only

import argparse
import time
from core.brain import Brain

def main():
    parser = argparse.ArgumentParser(description='OZKIU Community - local text assistant')
    parser.add_argument('--text', help='Ask one question and exit')
    args = parser.parse_args()
    try:
        brain = Brain()
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'Configuration error: {error}\nRun python3 tools/bootstrap.py first.\n')

    def respond(text):
        start = time.monotonic()
        answer = brain.ask(text)
        print(f'OZKIU: {answer}\nTime: {time.monotonic() - start:.2f}s')
    if args.text is not None:
        try:
            respond(args.text)
        except Exception as error:
            parser.exit(1, f'Error: {error}\n')
        return
    print('OZKIU Community - development preview | exit / salir')
    while True:
        try:
            text = input('Tu / You: ').strip()
            if text.casefold() in ('exit', 'salir'):
                break
            if text:
                respond(text)
        except (EOFError, KeyboardInterrupt):
            break
        except Exception as error:
            print(f'Error: {error}')

if __name__ == '__main__':
    main()
