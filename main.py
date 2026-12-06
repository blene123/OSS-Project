"""실행: python main.py  /  간단 검사: python main.py --smoke-test"""
import argparse
import os
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description="신호를 보내라 / Signal Island")
    parser.add_argument("--smoke-test", action="store_true", help="화면 생성 후 자동 종료")
    args = parser.parse_args()
    if args.smoke_test:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    try:
        from signal_island.app import App
    except ModuleNotFoundError as error:
        if error.name == "pygame":
            print("pygame-ce 설치가 필요합니다.\n실행할 Python으로 다음 명령을 입력하세요:\npython -m pip install -r requirements.txt")
            return 1
        raise
    if args.smoke_test:
        import pygame
        with tempfile.TemporaryDirectory() as directory:
            app = App(save_dir=directory, headless=True)
            app.draw()
            app.present()
            app.new_game()
            app.draw()
            pygame.quit()
        print("PASS: title, new game, story screen, and temporary save.")
        return 0
    App().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
