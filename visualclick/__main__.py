import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="VisualClick 本地视觉自动化助手")
    parser.add_argument("--demo", action="store_true", help="仅打开无害验收窗口")
    parser.add_argument("--version", action="store_true")
    args = parser.parse_args()
    if args.version:
        from . import __version__
        print(__version__)
        return 0
    if args.demo:
        from .demo import run
        run()
        return 0
    from .gui import run
    return run()


if __name__ == "__main__":
    sys.exit(main())
