import os
import zipfile
from pathlib import Path

def create_submission_zip(output_filename="ERP_submission.zip"):
    root_dir = Path(__file__).resolve().parent.parent
    output_path = root_dir.parent / output_filename
    
    print(f"Packaging repository from: {root_dir}")
    print(f"Target archive: {output_path}")
    
    exclude_dirs = {'__pycache__', '.pytest_cache', 'venv', '.venv', 'env', '.env'}
    exclude_extensions = {'.pyc', '.pyo', '.pyd', '.tmp'}
    
    total_files = 0
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            for file in files:
                if any(file.endswith(ext) for ext in exclude_extensions):
                    continue
                if file == output_filename or file.endswith('.zip'):
                    continue
                
                full_path = Path(root) / file
                rel_path = full_path.relative_to(root_dir)
                
                zipf.write(full_path, arcname=str(rel_path))
                total_files += 1

    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"\n[SUCCESS] Archive created: {output_path}")
    print(f"Total files packaged: {total_files}")
    print(f"Archive size: {size_mb:.2f} MB")
    print("Includes .git directory, commit history, and PR merges.")
    return output_path

if __name__ == '__main__':
    create_submission_zip()
