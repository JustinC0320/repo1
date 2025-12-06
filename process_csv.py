import sys, csv, re, os, requests
import time
import hashlib
from random import uniform
from datetime import datetime, date
from bs4 import BeautifulSoup, Comment
from copy import deepcopy

import convert_re_html2md, convert_bs4_html2md

def proccess_csv(csv_path):
    entries = []
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f, delimiter='|')
            for i, row in enumerate(reader):
                if len(row) != 3:
                    print(f"Error: Row {i}-Invalid Row: {row}", file=sys.stderr)
                    continue
                
                title, url, date_str = [field.strip() for field in row]
                try:
                    parsed_datetime = datetime.strptime(date_str, '%Y-%m-%d')
                    download_date = parsed_datetime.date()
                    entries.append({
                        'title': title,
                        'url': url,
                        'download_date': download_date,
                        'date_str': date_str
                    })
                except ValueError:
                    print(f"Error: Row {i}-Invalid date format: {date_str}", file=sys.stderr)

    except Exception as e:
        print(f"Error: Parsing failed: {str(e)}", file=sys.stderr)
        sys.exit(1)

    return entries

def sanitize(title: str):
    cleaned = re.sub(r'[^\w\s\.-]', '', title)

    cleaned = re.sub(r'\s+', '_', cleaned)

    return cleaned if cleaned else datetime.now()

def file2html(url):
    url = re.sub(r'^file://', '', url)
    html_content=""
    try:
        with open(url, 'r', encoding='utf-8') as f:
            html_content = f.read()
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)

    return html_content

def url2html(url):
    time.sleep(uniform(1, 3))
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        print(f"Error:(url2html) reponse status code is ({response.status_code}) not (200)", file=sys.stderr)
        return ""

    print(f"Reponse status code is {response.status_code}")

    response.encoding = 'utf-8'
    html_content = response.text
    # if len(html_content) < 1000:
    #     print(len(html_content))
    
    return html_content

def decompose_div_by_class(content, array):
    for class_ in array:
        for element in content.find_all('div', class_=class_):
            element.decompose()

def clean_html(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')

    # find main content area (this is specific to Wikipedia article pages)
    content_div = soup.find('div', attrs={
        'class': 'mw-content-ltr mw-parser-output',
        'dir': 'ltr',
        'lang': 'en'
    })
    # print(f"Original soup has {len(content_div.find_all())} elements")
    
    content = deepcopy(content_div)

    # print(content.prettify())
    if not content:
        print("Error: couldnt find main article")

    # 'script', 'table', 'style', 'link',  'sup', 'figure', 'img', 'meta', 'math', 'abbr'
    # decomposes all tags in array
    for element in content.find_all(['script', 'table', 'style', 'sup', 'figure', 'img', 'math', 'abbr']):
        if len(element.find_all()) > 0:
            pass
            # print(f'{element.name} decomposed with: {len(element.find_all())}')
        element.decompose()
    # print(f"After deccomposes all tags soup has {len(content.find_all())} elements")
    for element in content.find_all(['link', 'meta']):
        element.unwrap()
    
    # print(f"After unwraping link & meta tags soup has {len(content.find_all())} elements")
    # print(content.prettify())
    decompose_div_by_class(content, ['reflist', 'hatnote', 'side-box', re.compile(r'^navbox-?'), 'refbegin'])
    # print(f"After decompose div by class has {len(content.find_all())} elements")

    # finds div with style="display:none"
    for element in content.find_all('div', style="display:none"):
        # print(f"Removing display:none element: {element.name}, text: {element.get_text()[:50]}...")
        element.decompose()
    # print(f"After style=none soup has {len(content.find_all())} elements")
    header_pattern = re.compile(r'h[1-6]')
    # removes changes removes the div wrapper and the "[edit]" from headers
    for element in content.find_all('div', class_="mw-heading"):
        header = element.find(header_pattern)
        
        if header:
            header_id = header.get('id', '').lower()
            
            # Check if id contains "notes" or "references" - if its not replace with header
            if 'notes' not in header_id and 'references' not in header_id and 'citations' not in header_id:
                # print(f"Replacing: '{element.name}' with header: {header_id}")
                element.replace_with(header)
            else: # if it contains "notes" or "references" - decompose
                # print(f"Removing: '{element.name}', text: {element.get_text()[:25]}...")
                element.decompose()
        else:
            print(f"no header found in: {element}")
    # print(f"After div header wrappers has {len(content.find_all())} elements")
    # print(content.prettify())
    # finds all headers and removes unwanted ones + the following unwanted list
    for header in content.find_all(header_pattern):
        header_id = header.get('id', '').lower()
        headers_to_remove = ['notes', 'sources', 'further_reading', 'external_links']
        if any(remove in header_id for remove in headers_to_remove):
            next_ul = header.find_next_sibling('ul')

            if next_ul:
                # print(f"Removing UL after header: {header_id}, 1st item:{next_ul.contents[0].get_text()[:25]}...")
                next_ul.decompose()
            else:
                pass
                # print(f"Header '{header_id}' has no following UL")
            
            # Still remove the header even if no UL
            header.decompose()
    # print(f"After remove headers and lists soup has {len(content.find_all())} elements")
    # find div with class="mw-highlight" (multi-line code blocks) and removes wrapper div
    for element in content.find_all('div', class_="mw-highlight"):
        pre = element.find('pre')

        if pre:
            # print(f"replacing: '{element.name}', with pre:{pre.get_text()[:20]}")
            element.replace_with(pre)
        else:
            print(f'no pre found in: {element}')
    # print(f"After unwrap div class=mw-highlight: {len(content.find_all())} elements")
    # remove div wrapper with class_="div-col" (should have un ordered list inside)
    for div in content.find_all('div', class_="div-col"):
        div.unwrap()
    # print(f"remove div-col wrap {len(content.find_all())} elements")

    # Unwraps <span> tags
    for span in content.find_all('span'):
        span.unwrap()
    # print(content.prettify())
    # print(f"remove span wrap {len(content.find_all())} elements")
    # Remove all HTML comments
    for comment in content.find_all(string=lambda string: isinstance(string, Comment)):
        comment.extract()
    # print(f"remove comments {len(content.find_all())} elements")
    # Removes any empty divs
    for div in content.find_all('div'):
        # Get text content (stripped of whitespace)
        text_content = div.get_text(strip=True)
        
        # Check if it has any non-empty child elements
        has_content = False
        for child in div.children:
            if child.name and child.get_text(strip=True):
                has_content = True
                break
        
        # Remove if no text AND no content-bearing children
        if not text_content and not has_content:
            # print(f"Removing empty div: {str(div)[:50]}")
            div.decompose()
    # print(f"remove empty divs {len(content.find_all())} elements")
    # print(content.prettify())

    return content


def bs4_process(content_soup):
    # Convert lists, blockquotes, code blocks with BeautifulSoup
    content_soup = convert_bs4_html2md.convert_lists_recursive(content_soup)
    content_soup = convert_bs4_html2md.convert_blockquotes(content_soup)
    content_soup = convert_bs4_html2md.convert_code_blocks(content_soup)
    
    # Find all divs and replace with their children
    all_divs = list(content_soup.find_all('div'))
    
    for div in all_divs:
        # Check if div is still in the tree
        if div.parent is not None:
            div.unwrap()

    # Convert to string 
    # print(content_soup.prettify())
    return str(content_soup)

def re_html2md(content):
    
    content = convert_re_html2md.convert_all_formatting(content)

    # check and remove outer div
    outer_div_pattern = re.compile(r'<div class="mw-content-ltr mw-parser-output" dir="ltr" lang="en">(?P<content>.*)</div>', re.DOTALL)
    match = re.search(outer_div_pattern, content)
    if match:
        content = match.group('content')
    else: 
        print('couldnt find outer div')

    # replace
    pattern = re.compile(r'&gt;')
    content = re.sub(pattern, '>', content)

    pattern = re.compile(r'&lt;')
    content = re.sub(pattern, '<', content)

    # content = re.sub(r'\n{3,}', '\n\n', content.strip()) + '\n'

    return content

def main():
    csv_path = sys.argv[1]
    output_dir = sys.argv[2]

    entries = proccess_csv(csv_path)
    for entry in entries:
        # downloads html page
        if entry['download_date'] > date.today():
            continue
            
        url = entry['url']
        html_content=""
        if re.match(r'^file:///', url):
            print('gathering from local file')
            html_content = file2html(url)
        else:
            print('gathering from web')
            html_content = url2html(url)

        if html_content == "":
            continue

        content_soup = clean_html(html_content)
        if content_soup is None:
            print(f"Error: content is NoneType", file=sys.stderr)
            continue

        # Process with BS4 first (for complex structures)
        content_after_bs4 = bs4_process(content_soup)
        
        # Then process with regex (for simple inline elements)
        text = re_html2md(content_after_bs4)

        soup = BeautifulSoup(html_content, 'html.parser')
        header = soup.find('h1')
        
        title = entry['title']
        try:
            cleaned_title = sanitize(title)
            full_path= os.path.join(output_dir, cleaned_title)

            url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
            short_hash = url_hash[:8]  # First 8 characters

            full_path=f'{full_path}_{short_hash}.md'
            print(full_path)
            with open(full_path, "w") as md_file:
                print(f"<!-- {title}({url}) -->", file=md_file)
                if header:
                    header = f"# {header.get_text().strip()}\n"
                    print(header, file=md_file)
                print(text, file=md_file)

        except IOError as e:
            print(f"Error writing to file: {e}", file=sys.stderr)

        except Exception as e:
            print(f"Error(main): {str(e)}", file=sys.stderr)


if __name__ == "__main__":
    main()