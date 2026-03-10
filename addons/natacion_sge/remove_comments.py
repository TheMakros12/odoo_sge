import os
import re

dir_path = r"d:\odoo\addons\natacion_sge"

for root, dirs, files in os.walk(dir_path):
    for file in files:
        if file.endswith('.py') and file != 'remove_comments.py':
            filepath = os.path.join(root, file)
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            new_lines = []
            for line in lines:
                if line.strip().startswith('#') and not line.strip().startswith('# -*-'):
                    continue
                if ' #' in line:
                    line = line.split(' #')[0] + '\n'
                new_lines.append(line)
                
            with open(filepath, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
                
        elif file.endswith('.xml'):
            filepath = os.path.join(root, file)
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            content = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
            
            # Remove empty lines left by comments (optional, but keeps it clean)
            content = os.linesep.join([s for s in content.splitlines() if s.strip()]) + '\n'
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)

print("Comments removed successfully.")
