import questionary
import os
from obfuscator import (
    process_directory,
    obfuscate_and_separate_single_file,
    obfuscate_single_file_no_separation,
)

def get_wordlist():
    """Asks the user if they want to use a wordlist and gets the path."""
    use_wordlist = questionary.confirm("Do you want to use a custom wordlist?").ask()
    if not use_wordlist:
        return None

    wordlist_path = questionary.path(
        "Enter the path to your wordlist file:",
        validate=lambda path: os.path.isfile(path) or "File not found."
    ).ask()

    if not wordlist_path:
        return None

    try:
        with open(wordlist_path, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Error: Wordlist file not found at {wordlist_path}")
        return None

def main_menu():
    """Displays the main CLI menu and orchestrates the obfuscation process."""
    print("====================================")
    print("  HTML/CSS/JS Obfuscator CLI Menu")
    print("====================================")

    action = questionary.select(
        "What would you like to do?",
        choices=[
            "Obfuscate a project directory",
            "Obfuscate a single HTML file",
            "Exit"
        ]
    ).ask()

    if not action or action == "Exit":
        print("Goodbye!")
        return

    shuffle_rules = questionary.confirm("Do you want to shuffle the order of CSS rules?").ask()
    wordlist = get_wordlist()

    if action == "Obfuscate a project directory":
        path = questionary.path(
            "Enter the path to the project directory:",
            validate=lambda path: os.path.isdir(path) or "Directory not found."
        ).ask()
        if path:
            process_directory(path, wordlist, shuffle_rules)
            print("\nDirectory obfuscation complete!")

    elif action == "Obfuscate a single HTML file":
        path = questionary.path(
            "Enter the path to the HTML file:",
            validate=lambda path: (os.path.isfile(path) and path.endswith('.html')) or "Invalid HTML file."
        ).ask()
        if not path:
            return

        separate_files = questionary.confirm(
            "Do you want to separate inline CSS and JS into external files?"
        ).ask()
        
        if separate_files:
            obfuscate_and_separate_single_file(path, wordlist, shuffle_rules)
        else:
            obfuscate_single_file_no_separation(path, wordlist, shuffle_rules)
        print("\nSingle file obfuscation complete!")

if __name__ == '__main__':
    main_menu()