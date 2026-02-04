# fix_all_scripts.py
"""Corriger automatiquement tous les scripts"""
import os
import glob

# Code à ajouter au début de chaque script
PATH_FIX = """import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

"""

def fix_script(filepath):
    """Corriger un script Python"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Vérifier si déjà corrigé
    if 'sys.path.insert(0' in content:
        return False
    
    # Trouver la première ligne qui n'est pas un commentaire ou docstring
    lines = content.split('\n')
    insert_pos = 0
    
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped and not stripped.startswith('#') and not stripped.startswith('"""') and not stripped.startswith("'''"):
            insert_pos = i
            break
    
    # Insérer le fix
    new_lines = lines[:insert_pos] + PATH_FIX.split('\n') + lines[insert_pos:]
    new_content = '\n'.join(new_lines)
    
    # Écrire le fichier
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    return True

# Corriger tous les scripts Python dans scripts/
script_files = glob.glob('scripts/*.py')
fixed_count = 0

for script in script_files:
    if os.path.basename(script) == '__init__.py':
        continue
    
    if fix_script(script):
        print(f"✅ Corrigé: {script}")
        fixed_count += 1
    else:
        print(f"⏭️  Déjà OK: {script}")

print(f"\n✨ {fixed_count} fichiers corrigés!")