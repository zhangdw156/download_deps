import os
import sys
import subprocess
import argparse
import shutil

def run_command(cmd, capture_output=False):
    """Run a shell command and handle errors."""
    try:
        result = subprocess.run(
            cmd, 
            check=True, 
            shell=True, 
            stdout=subprocess.PIPE if capture_output else None, 
            stderr=subprocess.PIPE if capture_output else None,
            text=True
        )
        return result
    except subprocess.CalledProcessError as e:
        if capture_output:
            return e  # Return the error object to let caller handle it
        else:
            print(f"❌ Command failed: {cmd}")
            sys.exit(1)

def download_packages(req_file, output_dir, platform, python_version, implementation="cp"):
    """
    Orchestrates the download process:
    1. Try to download ALL packages as binaries for the specific platform.
    2. If that fails, parse the error to find which package failed.
    3. Remove the failed package from the main list, download it separately (source), and retry the rest.
    """
    
    # Ensure uv is installed
    if shutil.which("uv") is None:
        print("❌ Error: 'uv' tool is not installed or not in PATH.")
        sys.exit(1)

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    print(f"📂 Output Directory: {output_dir}")
    print(f"🐍 Python Version: {python_version}")
    print(f"💻 Platform: {platform}")
    
    # Read original requirements
    with open(req_file, 'r') as f:
        # Filter out empty lines and comments
        lines = [line.strip() for line in f if line.strip() and not line.strip().startswith('#')]

    pending_packages = lines.copy()
    source_packages = []

    print(f"📦 Total packages to process: {len(pending_packages)}")

    while pending_packages:
        # Create a temp requirements file for the current batch
        temp_req_path = "temp_requirements_batch.txt"
        with open(temp_req_path, 'w') as f:
            f.write('\n'.join(pending_packages))

        print(f"\n🔄 Attempting to download {len(pending_packages)} binary wheels...")
        
        # Construct the strict binary download command using 'uv run'
        cmd = (
            f"uv run --no-project --with pip --python {python_version} python -m pip download "
            f"-r {temp_req_path} "
            f"--dest {output_dir} "
            f"--platform {platform} "
            f"--only-binary=:all: "
            f"--implementation {implementation}"
        )

        result = run_command(cmd, capture_output=True)

        if isinstance(result, subprocess.CalledProcessError):
            # --- FAILURE ANALYSIS ---
            err_msg = result.stderr
            print("⚠️  Batch download hit a snag. Analyzing error...")
            
            # Identify the problematic package from stderr
            # Pip usually says: "No matching distribution found for package-name==version"
            found_problem = False
            for line in err_msg.split('\n'):
                if "No matching distribution found for" in line:
                    # Extract package name roughly
                    # Example line: "ERROR: No matching distribution found for antlr4-python3-runtime==4.9.3"
                    parts = line.split("for ")
                    if len(parts) > 1:
                        problem_pkg = parts[1].split(' ')[0] # Handle cases where there is extra text
                        # Locate this package in our pending list
                        # We need to do a fuzzy match because requirements.txt might say "pkg>=1.0" but error says "pkg"
                        
                        # Simplistic matching: check if error name is inside the requirement string
                        matched_req = None
                        for req in pending_packages:
                            # Normalize names roughly for matching (antlr4-python3-runtime vs antlr4-python3-runtime==4.9.3)
                            if problem_pkg in req: 
                                matched_req = req
                                break
                        
                        if matched_req:
                            print(f"🔸 Identified source-only package: {matched_req}")
                            source_packages.append(matched_req)
                            pending_packages.remove(matched_req)
                            found_problem = True
                            break
            
            if not found_problem:
                print("❌ Critical Error: Could not identify the specific package causing the failure.")
                print("--- Pip Output ---")
                print(err_msg)
                if os.path.exists(temp_req_path): os.remove(temp_req_path)
                sys.exit(1)
                
        else:
            # --- SUCCESS ---
            print("✅ Binary batch download successful!")
            break # Exit the while loop

        if os.path.exists(temp_req_path):
            os.remove(temp_req_path)

    # --- Phase 2: Download Source Packages ---
    if source_packages:
        print(f"\n📥 Downloading {len(source_packages)} packages as source (platform independent)...")
        for pkg in source_packages:
            print(f"   Downloading source for: {pkg}")
            # Relaxed command: No platform, no --only-binary
            cmd = (
                f"uv run --no-project --with pip --python {python_version} python -m pip download "
                f"\"{pkg}\" "  # Quote package to handle > < = symbols safely
                f"--dest {output_dir}"
            )
            run_command(cmd)

    # Cleanup
    if os.path.exists("temp_requirements_batch.txt"):
        os.remove("temp_requirements_batch.txt")
        
    print(f"\n🎉 All Done! Packages are located in: {output_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Auto-download wheels and source packages for offline installation.")
    parser.add_argument("--requirements", "-r", required=True, help="Path to requirements.txt")
    parser.add_argument("--dest", "-d", required=True, help="Output directory for wheels")
    parser.add_argument("--platform", "-p", default="manylinux_2_28_x86_64", help="Platform tag (e.g., manylinux_2_28_x86_64)")
    parser.add_argument("--python", "-v", default="3.12", help="Python version (e.g., 3.12)")
    
    args = parser.parse_args()
    
    download_packages(args.requirements, args.dest, args.platform, args.python)