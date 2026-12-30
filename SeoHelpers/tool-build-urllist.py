#
# tool-build-urllist - download URL for `urllist.txt`
#
import argparse

import requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Print the links on a web page.')
    parser.add_argument('--url', required=True, help='URL of the page to read')
    args = parser.parse_args()

    response = requests.get(args.url)
    soup = BeautifulSoup(response.text, 'html.parser')
    for link in soup.find_all('a'):
        full_url = urljoin(args.url, link.get('href'))
        print(full_url) # https://domain.tld/page/

        
