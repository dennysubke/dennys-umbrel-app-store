import socket
from playwright.sync_api import sync_playwright, Error


def check_error(message):
    if 'net::ERR_CONNECTION_REFUSED' not in message:
        raise ValueError('Port check failed')


def launch(p):
    return p.chromium.launch(channel='chrome', chromium_sandbox=True, args=['--no-proxy-server'])


if __name__ == '__main__':
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 6962))
    with sync_playwright() as p:
        b = launch(p)
        page = b.new_page()
        page.goto('chrome://sandbox')
        page.get_by_text('You are adequately sandboxed.', exact=False).wait_for(timeout=10000)
        try:
            page.goto('https://127.0.0.1:6962/')
        except Error as e:
            check_error(str(e))
            print('Sandbox enabled; Chromium permits port 6962')
        else:
            raise AssertionError('Unexpected listener')
        b.close()
