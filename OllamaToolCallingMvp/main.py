
from tools.request_reader import read_request


def main():
    content = read_request()
    print(content)


if __name__ == "__main__":
    main()
