import os
import subprocess
import argparse
import shutil
import json

def process_glb(input_file, output_gltf, texture_format="webp", use_draco=True):
    # 1. Setup paths
    input_file = os.path.abspath(input_file)
    output_gltf = os.path.abspath(output_gltf)
    out_dir = os.path.dirname(output_gltf)
    base_name = os.path.basename(output_gltf)
    
    # Create a temporary workspace
    temp_dir = os.path.join(out_dir, "temp_gltf_process")
    os.makedirs(temp_dir, exist_ok=True)
    temp_gltf = os.path.join(temp_dir, base_name)
    
    print(f"Unpacking and processing {input_file}...")
    
    # 2. Run glTF-Transform to extract, optimize, compress textures, and apply Draco
    cmd = [
        "gltf-transform", "optimize",
        input_file, temp_gltf,
        "--texture-compress", texture_format,
        "--simplify", "false" # Important: prevents unwanted polygon reduction
    ]
    
    if use_draco:
        cmd.extend(["--compress", "draco"])
    
    try:
        subprocess.run(cmd, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        print("Error during conversion. Check if glTF-Transform is installed.")
        print(e.stderr.decode())
        return
    except FileNotFoundError:
        print("Error: glTF-Transform not found. Run: npm install -g @gltf-transform/cli")
        return

    print("Organizing files and restructuring JSON...")
    
    # 3. Create the final textures directory
    tex_dir = os.path.join(out_dir, "textures")
    os.makedirs(tex_dir, exist_ok=True)
    
    # 4. Modify the GLTF JSON to point to the new folder and move the files
    with open(temp_gltf, 'r') as f:
        gltf_data = json.load(f)
        
    # Move textures and update URIs
    for image in gltf_data.get('images', []):
        old_uri = image.get('uri')
        if old_uri:
            old_path = os.path.join(temp_dir, old_uri)
            new_path = os.path.join(tex_dir, old_uri)
            
            # Physically move the compressed image
            if os.path.exists(old_path):
                shutil.move(old_path, new_path)
                
            # Update the JSON reference to use the subfolder
            image['uri'] = f"textures/{old_uri}"
            
    # Move the .bin file (which is now Draco compressed)
    for buffer in gltf_data.get('buffers', []):
        bin_uri = buffer.get('uri')
        if bin_uri:
            shutil.move(os.path.join(temp_dir, bin_uri), os.path.join(out_dir, bin_uri))
            
    # 5. Save the updated GLTF file to the final destination
    with open(output_gltf, 'w') as f:
        json.dump(gltf_data, f, indent=2)
        
    # 6. Cleanup the temporary workspace
    shutil.rmtree(temp_dir)
    
    print(f"Success! Saved to {output_gltf}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Unpack GLB, compress textures, apply Draco, and organize into folders.")
    parser.add_argument("input", help="Path to the input .glb file")
    parser.add_argument("output", help="Path to the output .gltf file")
    parser.add_argument("--format", choices=['webp', 'jpeg', 'png', 'ktx2'], default='webp', 
                        help="Texture compression format (default: webp)")
    parser.add_argument("--no-draco", action="store_true", help="Disable Draco mesh compression")
    
    args = parser.parse_args()
    process_glb(args.input, args.output, texture_format=args.format, use_draco=not args.no_draco)