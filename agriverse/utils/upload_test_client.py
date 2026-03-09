"""
Agriverse Platform - Test client for satellite image uploads
"""
import os
import json
import hashlib
import requests
import argparse
import datetime
from tqdm import tqdm


def calculate_md5(file_path):
    """Calculate MD5 hash of a file"""
    hash_md5 = hashlib.md5()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def split_file(file_path, chunk_size=1024*1024):
    """Split a file into chunks"""
    file_size = os.path.getsize(file_path)
    total_chunks = (file_size + chunk_size - 1) // chunk_size
    
    chunks = []
    with open(file_path, 'rb') as f:
        chunk_index = 0
        while chunk_index < total_chunks:
            chunk_data = f.read(chunk_size)
            if not chunk_data:
                break
                
            chunk_file = f"{file_path}.chunk{chunk_index}"
            with open(chunk_file, 'wb') as chunk_f:
                chunk_f.write(chunk_data)
                
            chunks.append({
                'index': chunk_index,
                'path': chunk_file,
                'size': len(chunk_data),
                'md5': calculate_md5(chunk_file)
            })
            
            chunk_index += 1
            
    return chunks


def upload_file(base_url, token, file_path, name=None, source="Test Upload", 
                description=None, chunk_size=1024*1024):
    """Upload a file using the chunked upload API"""
    
    print(f"Preparing to upload: {file_path}")
    
    # Calculate file size
    file_size = os.path.getsize(file_path)
    
    # Generate file name if not provided
    if not name:
        name = os.path.basename(file_path)
        
    # Generate description if not provided
    if not description:
        description = f"Uploaded with test client on {datetime.datetime.now().isoformat()}"
        
    # Split file into chunks
    print("Splitting file into chunks...")
    chunks = split_file(file_path, chunk_size)
    
    # Initialize upload
    print("Initializing upload...")
    headers = {'Authorization': f'Bearer {token}'}
    init_data = {
        'name': name,
        'description': description,
        'source': source,
        'acquisition_date': datetime.datetime.now().isoformat(),
        'file_size': file_size,
        'file_format': os.path.splitext(file_path)[1][1:].upper(),
        'total_chunks': len(chunks)
    }
    
    response = requests.post(
        f"{base_url}/imagery/satellite-images/initialize-upload",
        json=init_data,
        headers=headers
    )
    
    if response.status_code != 201:
        print(f"Failed to initialize upload: {response.text}")
        return None
        
    init_result = response.json()
    upload_id = init_result['upload_id']
    image_id = init_result['satellite_image_id']
    
    print(f"Upload initialized with ID: {upload_id}, Image ID: {image_id}")
    
    # Upload chunks
    print("Uploading chunks:")
    for chunk in tqdm(chunks):
        # Create multipart form data
        files = {'file': open(chunk['path'], 'rb')}
        
        # Upload chunk
        response = requests.post(
            f"{base_url}/imagery/satellite-images/upload-chunk/{upload_id}/{chunk['index']}",
            files=files,
            headers=headers
        )
        
        # Close file
        files['file'].close()
        
        # Check for errors
        if response.status_code != 200:
            print(f"Failed to upload chunk {chunk['index']}: {response.text}")
            return None
    
    # Complete upload
    print("Completing upload...")
    response = requests.post(
        f"{base_url}/imagery/satellite-images/complete-upload/{upload_id}",
        headers=headers
    )
    
    if response.status_code != 200:
        print(f"Failed to complete upload: {response.text}")
        return None
        
    # Clean up chunk files
    print("Cleaning up chunk files...")
    for chunk in chunks:
        os.remove(chunk['path'])
        
    # Get final result
    response = requests.get(
        f"{base_url}/imagery/satellite-images/{image_id}",
        headers=headers
    )
    
    if response.status_code != 200:
        print(f"Failed to get uploaded image: {response.text}")
        return None
        
    print(f"Upload completed successfully! Image ID: {image_id}")
    return response.json()


def main():
    parser = argparse.ArgumentParser(description='Upload a file using the chunked upload API')
    parser.add_argument('file', help='Path to the file to upload')
    parser.add_argument('--url', default='http://localhost:5000', help='Base URL for the API')
    parser.add_argument('--token', required=True, help='JWT token for authentication')
    parser.add_argument('--name', help='Name for the uploaded file')
    parser.add_argument('--source', default='Test Upload', help='Source of the file')
    parser.add_argument('--description', help='Description of the file')
    parser.add_argument('--chunk-size', type=int, default=1024*1024, help='Chunk size in bytes')
    
    args = parser.parse_args()
    
    result = upload_file(
        args.url, 
        args.token, 
        args.file, 
        args.name, 
        args.source, 
        args.description, 
        args.chunk_size
    )
    
    if result:
        print(json.dumps(result, indent=2))
        

if __name__ == "__main__":
    main()