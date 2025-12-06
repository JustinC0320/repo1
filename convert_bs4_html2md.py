import re
from bs4 import BeautifulSoup, NavigableString


def convert_lists_recursive(soup):

    if isinstance(soup, str):
        soup = BeautifulSoup(soup, 'html.parser')
    
    for ul in soup.find_all('ul'):
        process_list_recursive(ul, ordered=False)
    
    for ol in soup.find_all('ol'):
        process_list_recursive(ol, ordered=True)
    
    return soup


def process_list_recursive(list_elem, ordered=False, depth=0):

    indent = "  " * depth
    
    md_lines = []
    counter = 1
    
    # Process each list item
    for li in list_elem.find_all('li', recursive=False):
        # Get text content of this li (before any nested lists)
        text_parts = []
        for child in li.contents:
            # Stop at nested lists
            if isinstance(child, NavigableString):
                text_parts.append(str(child).strip())
            elif child.name in ['ul', 'ol']:
                break
            else:
                text_parts.append(child.get_text().strip())
        
        text_content = ' '.join([p for p in text_parts if p]).strip()
        
        # Create markdown line for this item
        if ordered:
            prefix = f"{indent}{counter}. "
            counter += 1
        else:
            prefix = f"{indent}- "
        
        if text_content:
            md_lines.append(f"{prefix}{text_content}")
        
        # Process nested lists recursively
        for nested_list in li.find_all(['ul', 'ol'], recursive=False):
            is_nested_ordered = nested_list.name == 'ol'
            nested_md = process_list_recursive(nested_list, is_nested_ordered, depth + 1)
            md_lines.append(nested_md)
    
    # Join all lines
    markdown = "\n".join(md_lines)
    
    # Replace the list element with markdown
    if list_elem.parent is not None:
        md_string = NavigableString("\n" + markdown + "\n")
        list_elem.replace_with(md_string)
    else:
        pass
    
    return markdown

def convert_blockquotes(soup):
    for blockquote in soup.find_all('blockquote'):
        # Get the text content
        #print(blockquote)
        #print('----------')
        text = blockquote.get_text().strip()
        #print(text)
        #print('===========')
        if not text:
            blockquote.decompose()
            continue
        
        # Add > to each line
        lines = text.split('\n')
        quoted_lines = []
        for line in lines:
            line = line.strip()
            if line:
                quoted_lines.append(f'> {line}')
            else:
                quoted_lines.append('>')  # Empty line 
        
        # Replace with markdown
        markdown = '\n'.join(quoted_lines)
        #print(markdown)
        #print('~~~~~~~~~~~~~~')
        blockquote.replace_with(f'\n{markdown}\n')
    
    return soup

def convert_code_blocks(soup):
    # Handle code blocks (<pre> tags)
    for pre in soup.find_all('pre'):
        # Check for language in class
        language = ''
        for cls in pre.get('class', []):
            if isinstance(cls, str) and ('mw-highlight-lang-' in cls):
                # Extract language
                if 'mw-highlight-lang-' in cls:
                    language = cls.replace('mw-highlight-lang-', '')
                break
        
        # Get code content
        code_text = pre.get_text()
        
        # Create markdown code fence
        if language:
            markdown = f'\n```{language}\n{code_text}\n```\n'
        else:
            markdown = f'\n```\n{code_text}\n```\n'
        
        # Replace the pre tag
        pre.replace_with(markdown)
    
    # Handle inline <code> tags
    for code in soup.find_all('code'):
        if not code.find_parent('pre'):  # Only inline code
            code_text = code.get_text()
            code.replace_with(f'`{code_text}`')
    
    return soup