import re

def convert_headings(content):
    header_pattern = re.compile(r'<h(?P<number>[1-6])[^>]*>(?P<content>.*?)</h\1>', re.DOTALL | re.IGNORECASE)

    def format_header(match):
        number = int(match.group('number'))
        raw_content = match.group('content')
        
        return f"{'#' * number} {raw_content.strip()}\n\n"

    content = re.sub(header_pattern, format_header, content)
    return content


def convert_paragraph(content):

    paragraph_pattern = re.compile(r'<p[^>]*>(?P<content>.*?)</p>', re.DOTALL)

    def format_paragraph(match):
        raw_content = match.group('content')
        
        content = raw_content.strip()
        
        if not content:
            return ""
            
        return f"{content}\n\n"

    content = re.sub(paragraph_pattern, format_paragraph, content)
    return content


def convert_links(content):

    a_pattern = re.compile(r'<a(?P<attributes>[^>]*)>(?P<content>.*?)</a>', re.DOTALL)


    href_pattern = re.compile(r'href\s*=\s*["\'](?P<link>[^"\']*)["\']')

    def format_link(match):
        raw_content = match.group('content')
        attributes = match.group('attributes')
        
        # Extract href (handle both single and double quotes)
        href_match = re.search(href_pattern, attributes)
        
        if href_match:
            link = href_match.group('link').strip()
        else:
            link = ""
        
        # Clean the content - remove HTML tags but keep text
        content = re.sub(r'<[^>]+>', '', raw_content).strip()
        
        # If content is empty after cleaning, use link as text
        if not content and link:
            content = link
        
        return f"[{content}]({link})"

    content = re.sub(a_pattern, format_link, content)
    return content


def convert_bold(content):
    # Handle <b> and <strong> tags
    bold_pattern = re.compile(r'<(b|strong)(?P<attributes>[^>]*)>(?P<content>.*?)</\1>', re.DOTALL | re.IGNORECASE)

    def format_bold(match):
        content = match.group('content')
        
        # Remove any nested HTML tags
        content = re.sub(r'<[^>]+>', '', content)
        
        return f"**{content.strip()}**"

    content = re.sub(bold_pattern, format_bold, content)
    return content


def convert_italise(content):
    # Handle <i> and <em> tags
    italise_pattern = re.compile(r'<(i|em)(?P<attributes>[^>]*)>(?P<content>.*?)</\1>', re.DOTALL | re.IGNORECASE)

    def format_italise(match):
        content = match.group('content')
        
        # Remove any nested HTML tags
        content = re.sub(r'<[^>]+>', '', content)
        
        return f"*{content.strip()}*"

    content = re.sub(italise_pattern, format_italise, content)
    return content


# Additional helper functions you might need:

def convert_all_formatting(content):

    content = convert_bold(content)
    content = convert_italise(content)
    content = convert_links(content)
    content = convert_paragraph(content)
    content = convert_headings(content)
    
    # Clean up extra whitespace
    content = re.sub(r'\n{3,}', '\n\n', content)
    
    return content.strip()

