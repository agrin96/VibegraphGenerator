import os
import tempfile
import subprocess



def get_user_input_from_editor(message: str) -> str:
    """Open $EDITOR for multiline input. Falls back to nano, then vi."""
    editor = os.environ.get('EDITOR', os.environ.get('VISUAL', 'nano'))

    # Format the input message so that it starts with comment lines.
    message = '\n'.join([f'# {m.strip()}' for m in message.splitlines()])
    
    f = tempfile.NamedTemporaryFile(suffix = '.md', mode = 'w', delete = False)
    f.write(f'{message}\n# Lines starting with # are ignored.\n')
    f.close()

    subprocess.run([editor, f.name])
    with open(f.name, 'r') as file:
        content = file.read()

    os.remove(f.name)

    # Strip comment lines
    lines = [
        line.strip()
        for line in content.splitlines()
        if not line.strip().startswith('#')
    ]
    return '\n'.join(lines).strip()



if __name__ == '__main__':
    result = get_user_input_from_editor('Type something below\n---\n')
    print(result)
