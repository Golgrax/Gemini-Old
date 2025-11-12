import os
import random
import string
import argparse
import re
from bs4 import BeautifulSoup

def get_random_name(length=10):
    return ''.join(random.choice(string.ascii_letters) for i in range(length))

def shuffle_css_rules(css_content):
    rules = re.findall(r'[^@{}]+{[^}]+}', css_content)
    at_rules = re.findall(r'@media[^{]+\{[^}]+\}', css_content)
    all_rules = rules + at_rules
    all_rules = [rule.strip() for rule in all_rules if rule.strip()]
    random.shuffle(all_rules)
    return '\n\n'.join(all_rules)

def obfuscate_css(css_content, name_map, shuffle_rules=False):
    for old_name, new_name in name_map.items():
        css_content = re.sub(r'([\.&#])' + re.escape(old_name) + r'(?=\s|\{|,|:|\$)', r'\1' + new_name, css_content)
    if shuffle_rules:
        css_content = shuffle_css_rules(css_content)
    return css_content

def obfuscate_js(js_content, name_map):
    def replace_selector(match):
        selector = match.group(1)
        for old_name, new_name in name_map.items():
            selector = re.sub(r'#' + re.escape(old_name) + r'(?=\s|\.|#|$)', '#' + new_name, selector)
            selector = re.sub(r'\.' + re.escape(old_name) + r'(?=\s|\.|#|$)', '.' + new_name, selector)
        return f'querySelector("{selector}")'
    js_content = re.sub(r'querySelector\s*\(\s*["\\](.*?)["\\]\s*\)', replace_selector, js_content)
    js_content = re.sub(r'querySelectorAll\s*\(\s*["\\](.*?)["\\]\s*\)', replace_selector, js_content)
    for old_name, new_name in name_map.items():
        js_content = js_content.replace(f'"{old_name}"', f'"{new_name}"')
        js_content = js_content.replace(f'\'{old_name}\'', f'\'{new_name}\'')
    return js_content

def obfuscate_html(html_content, name_map, shuffle_rules=False):
    soup = BeautifulSoup(html_content, 'html.parser')
    for element in soup.find_all(class_=True):
        classes = element.get('class', [])
        new_classes = [name_map.get(c, c) for c in classes]
        element['class'] = new_classes
    for element in soup.find_all(id=True):
        old_id = element['id']
        if old_id in name_map:
            element['id'] = name_map[old_id]
    for style_tag in soup.find_all('style'):
        if style_tag.string:
            style_tag.string = obfuscate_css(style_tag.string, name_map, shuffle_rules)
    for script_tag in soup.find_all('script'):
        if script_tag.string:
            script_tag.string = obfuscate_js(script_tag.string, name_map)
    return str(soup)

def _get_all_names_from_soup(soup):
    all_names = set()
    for element in soup.find_all(class_=True):
        all_names.update(element.get('class', []))
    for element in soup.find_all(id=True):
        all_names.add(element['id'])
    for style_tag in soup.find_all('style'):
        if style_tag.string:
            names = re.findall(r'[\.#]([a-zA-Z0-9_-]+)', style_tag.string)
            all_names.update(names)
    return all_names

def _create_name_map(all_names, wordlist=None):
    name_map = {}
    shuffled_wordlist = list(wordlist or [])
    random.shuffle(shuffled_wordlist)
    names_list = list(all_names)
    random.shuffle(names_list)
    for i, name in enumerate(names_list):
        if i < len(shuffled_wordlist):
            name_map[name] = shuffled_wordlist[i]
        else:
            name_map[name] = get_random_name()
    return name_map

def process_directory(directory, wordlist=None, shuffle_rules=False):
    html_files, css_files, js_files = [], [], []
    for root, _, files in os.walk(directory):
        for file in files:
            path = os.path.join(root, file)
            if file.endswith('.html'):
                html_files.append(path)
            elif file.endswith('.css'):
                css_files.append(path)
            elif file.endswith('.js'):
                js_files.append(path)
    all_names = set()
    for file_path in html_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'html.parser')
            all_names.update(_get_all_names_from_soup(soup))
    for file_path in css_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            names = re.findall(r'[\.#]([a-zA-Z0-9_-]+)', content)
            all_names.update(names)
    name_map = _create_name_map(all_names, wordlist)
    output_dir = os.path.join(directory, 'obfuscated')
    os.makedirs(output_dir, exist_ok=True)
    for file_path in html_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            new_content = obfuscate_html(f.read(), name_map, shuffle_rules)
        new_path = os.path.join(output_dir, os.path.basename(file_path))
        with open(new_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
    for file_path in css_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            new_content = obfuscate_css(f.read(), name_map, shuffle_rules)
        new_path = os.path.join(output_dir, os.path.basename(file_path))
        with open(new_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
    for file_path in js_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            new_content = obfuscate_js(f.read(), name_map)
        new_path = os.path.join(output_dir, os.path.basename(file_path))
        with open(new_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
    print(f"Obfuscated files are saved in: {output_dir}")
    return output_dir

def obfuscate_and_separate_single_file(file_path, wordlist=None, shuffle_rules=False):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    soup = BeautifulSoup(content, 'html.parser')
    all_names = _get_all_names_from_soup(soup)
    name_map = _create_name_map(all_names, wordlist)
    new_content = obfuscate_html(content, name_map, shuffle_rules)
    base, ext = os.path.splitext(file_path)
    output_dir = f"{base}_obfuscated"
    os.makedirs(output_dir, exist_ok=True)
    final_soup = BeautifulSoup(new_content, 'html.parser')
    for i, style_tag in enumerate(final_soup.find_all('style')):
        if style_tag.string:
            css_filename = f"style_{i}.css"
            css_path = os.path.join(output_dir, css_filename)
            with open(css_path, 'w', encoding='utf-8') as f:
                f.write(style_tag.string)
            new_link = final_soup.new_tag('link', rel='stylesheet', href=css_filename)
            style_tag.replace_with(new_link)
    for i, script_tag in enumerate(final_soup.find_all('script')):
        if script_tag.string:
            js_filename = f"script_{i}.js"
            js_path = os.path.join(output_dir, js_filename)
            with open(js_path, 'w', encoding='utf-8') as f:
                f.write(script_tag.string)
            new_script = final_soup.new_tag('script', src=js_filename)
            script_tag.replace_with(new_script)
    new_html_path = os.path.join(output_dir, os.path.basename(base) + ext)
    with open(new_html_path, 'w', encoding='utf-8') as f:
        f.write(str(final_soup))
    print(f"Obfuscated and separated files are saved in: {output_dir}")
    return output_dir

def obfuscate_single_file_no_separation(file_path, wordlist=None, shuffle_rules=False):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    soup = BeautifulSoup(content, 'html.parser')
    all_names = _get_all_names_from_soup(soup)
    name_map = _create_name_map(all_names, wordlist)
    new_content = obfuscate_html(content, name_map, shuffle_rules)
    base, ext = os.path.splitext(file_path)
    new_path = f"{base}_obfuscated{ext}"
    with open(new_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print(f"Obfuscated file saved as: {new_path}")
    return new_path

def main():
    parser = argparse.ArgumentParser(description="Obfuscate HTML, CSS, and JS files.")
    parser.add_argument('path', help="Path to a directory or a single HTML file.")
    parser.add_argument('--separate', action='store_true', help="For a single file, separate CSS/JS into files.")
    parser.add_argument('--wordlist', help="Path to a file with a list of names to use for obfuscation.")
    parser.add_argument('--shuffle-rules', '-s', action='store_true', help="Shuffle the order of CSS rules.")
    args = parser.parse_args()
    wordlist = []
    if args.wordlist:
        try:
            with open(args.wordlist, 'r') as f:
                wordlist = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"Error: Wordlist file not found at {args.wordlist}")
            return
    if os.path.isdir(args.path):
        process_directory(args.path, wordlist, args.shuffle_rules)
    elif os.path.isfile(args.path) and args.path.endswith('.html'):
        if args.separate:
            obfuscate_and_separate_single_file(args.path, wordlist, args.shuffle_rules)
        else:
            obfuscate_single_file_no_separation(args.path, wordlist, args.shuffle_rules)
    else:
        print("Error: Path is not a valid directory or .html file.")

if __name__ == '__main__':
    main()