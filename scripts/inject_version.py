#!/usr/bin/env python3
"""
Build script to inject VERSION into files before packaging
"""
import sys
import os

def update_version():
    # Read VERSION file
    with open('VERSION', 'r') as f:
        version = f.read().strip()
    
    print(f"Injecting version {version}...")
    
    files_to_update = [
        'config.json',
        'CHANGELOG.md', 
        'README.md',
        'src/manifest.json',
        'src/index.html'
    ]
    
    for filepath in files_to_update:
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                content = f.read()
            
            # Replace {{VERSION}} placeholder
            updated = content.replace('{{VERSION}}', version)
            
            with open(filepath, 'w') as f:
                f.write(updated)
            
            print(f"  ✓ {filepath}")
    
    print(f"\nVersion {version} injected successfully")

if __name__ == '__main__':
    update_version()
