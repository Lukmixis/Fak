import os
import glob

TEMPLATE_DIR = r"c:\Users\Oficina\Desktop\CRM_Ferronik\templates"
NEW_LINE = '            <li><a href="/presupuestos">Presupuestos</a></li>'

def update_templates():
    files = glob.glob(os.path.join(TEMPLATE_DIR, "*.html"))
    for file_path in files:
        if "presupuestos.html" in file_path: continue 
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if 'href="/presupuestos"' in content:
            print(f"Skipping {os.path.basename(file_path)} (already has link)")
            continue
            
        # Insertar despues de comisiones
        if 'href="/comisiones"' in content:
            lines = content.split('\n')
            new_lines = []
            for line in lines:
                new_lines.append(line)
                if 'href="/comisiones"' in line and '</li>' in line:
                    # Detectar indentación simple
                    indent = line.split('<')[0] if '<' in line else '            '
                    new_lines.append(f'{indent}<li><a href="/presupuestos">Presupuestos</a></li>')
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(new_lines))
            print(f"Updated: {os.path.basename(file_path)}")

if __name__ == "__main__":
    update_templates()
