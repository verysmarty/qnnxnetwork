"""
Agriverse Platform - File Upload Utilities
"""
import os
import hashlib
import uuid
import logging
from datetime import datetime

# Set up logging
logger = logging.getLogger(__name__)

def ensure_upload_dirs():
    """Ensure that upload directories exist"""
    os.makedirs("uploads/chunks", exist_ok=True)
    os.makedirs("uploads/completed", exist_ok=True)
    return True

def calculate_md5(file_path):
    """
    Calculate MD5 hash of a file
    
    Args:
        file_path: Path to the file
        
    Returns:
        MD5 hash as a hexadecimal string
    """
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def save_chunk(upload_id, chunk_index, file_data):
    """
    Save a file chunk to disk
    
    Args:
        upload_id: Unique ID for the upload
        chunk_index: Index of the chunk
        file_data: Binary data of the chunk
        
    Returns:
        Dictionary with status information
    """
    ensure_upload_dirs()
    
    chunk_path = os.path.join("uploads", "chunks", f"{upload_id}_{chunk_index}")
    
    try:
        with open(chunk_path, "wb") as f:
            f.write(file_data)
        
        # Calculate MD5 hash
        chunk_hash = calculate_md5(chunk_path)
        
        result = {
            "status": "success",
            "chunk_index": chunk_index,
            "chunk_size": len(file_data),
            "chunk_hash": chunk_hash,
            "saved_path": chunk_path
        }
        
        logger.info(f"Saved chunk {chunk_index} for upload {upload_id}")
        return result
    
    except Exception as e:
        logger.error(f"Error saving chunk {chunk_index} for upload {upload_id}: {str(e)}")
        return {
            "status": "error",
            "chunk_index": chunk_index,
            "error": str(e)
        }

def assemble_file(upload_id, total_chunks, output_filename):
    """
    Assemble file chunks into a complete file
    
    Args:
        upload_id: Unique ID for the upload
        total_chunks: Total number of chunks
        output_filename: Name for the assembled file
        
    Returns:
        Dictionary with assembly status information
    """
    ensure_upload_dirs()
    
    output_path = os.path.join("uploads", "completed", output_filename)
    
    try:
        with open(output_path, "wb") as outfile:
            for i in range(total_chunks):
                chunk_path = os.path.join("uploads", "chunks", f"{upload_id}_{i}")
                
                if not os.path.exists(chunk_path):
                    raise FileNotFoundError(f"Chunk {i} is missing")
                
                with open(chunk_path, "rb") as chunk_file:
                    outfile.write(chunk_file.read())
        
        # Calculate MD5 hash for the complete file
        file_hash = calculate_md5(output_path)
        file_size = os.path.getsize(output_path)
        
        logger.info(f"Successfully assembled file {output_filename} from {total_chunks} chunks")
        
        return {
            "status": "success",
            "file_path": output_path,
            "file_size": file_size,
            "file_hash": file_hash
        }
    
    except Exception as e:
        logger.error(f"Error assembling file for upload {upload_id}: {str(e)}")
        
        if os.path.exists(output_path):
            os.remove(output_path)
            
        return {
            "status": "error",
            "error": str(e)
        }

def get_chunk_status(upload_id, total_chunks):
    """
    Get the status of all chunks for an upload
    
    Args:
        upload_id: Unique ID for the upload
        total_chunks: Total number of chunks
        
    Returns:
        Dictionary with status of each chunk
    """
    chunk_status = {}
    
    for i in range(total_chunks):
        chunk_path = os.path.join("uploads", "chunks", f"{upload_id}_{i}")
        
        if os.path.exists(chunk_path):
            chunk_status[i] = {
                "status": "received",
                "size": os.path.getsize(chunk_path)
            }
        else:
            chunk_status[i] = {
                "status": "missing"
            }
    
    # Calculate overall progress
    received_chunks = sum(1 for c in chunk_status.values() if c["status"] == "received")
    progress = received_chunks / total_chunks if total_chunks > 0 else 0
    
    return {
        "upload_id": upload_id,
        "total_chunks": total_chunks,
        "received_chunks": received_chunks,
        "progress": progress,
        "complete": received_chunks == total_chunks,
        "chunks": chunk_status
    }

def generate_upload_id():
    """Generate a unique ID for a new upload"""
    return str(uuid.uuid4())

def cleanup_chunks(upload_id, total_chunks=None):
    """
    Clean up chunks after assembly or failed upload
    
    Args:
        upload_id: Unique ID for the upload
        total_chunks: Total number of chunks (if known)
        
    Returns:
        Dictionary with cleanup status
    """
    if total_chunks is not None:
        # Clean up specific chunks
        for i in range(total_chunks):
            chunk_path = os.path.join("uploads", "chunks", f"{upload_id}_{i}")
            
            if os.path.exists(chunk_path):
                os.remove(chunk_path)
    else:
        # Clean up all chunks for this upload_id
        chunk_dir = os.path.join("uploads", "chunks")
        for filename in os.listdir(chunk_dir):
            if filename.startswith(f"{upload_id}_"):
                os.remove(os.path.join(chunk_dir, filename))
    
    logger.info(f"Cleaned up chunks for upload {upload_id}")
    
    return {
        "status": "success",
        "message": f"Cleaned up chunks for upload {upload_id}"
    }

def extract_image_metadata(file_path):
    """
    Extract basic metadata from image file (placeholder for more robust implementation)
    
    Args:
        file_path: Path to the image file
        
    Returns:
        Dictionary with basic image metadata
    """
    # In a production environment, this would use libraries like GDAL/rasterio
    # to extract detailed metadata from satellite images
    
    # For this demonstration, we'll return basic file information
    try:
        from PIL import Image
        
        # Check if it's a readable image format
        try:
            with Image.open(file_path) as img:
                width, height = img.size
                format_name = img.format
                mode = img.mode
                
                metadata = {
                    "width": width,
                    "height": height,
                    "format": format_name,
                    "mode": mode,
                    "file_size": os.path.getsize(file_path),
                    "extraction_time": datetime.utcnow().isoformat()
                }
                
                return {
                    "status": "success",
                    "metadata": metadata
                }
        except Exception as e:
            # Not a standard image format, return basic file info
            return {
                "status": "partial",
                "metadata": {
                    "file_size": os.path.getsize(file_path),
                    "extraction_time": datetime.utcnow().isoformat(),
                    "error": "Could not open as image format, specialized parsing required"
                },
                "message": str(e)
            }
            
    except Exception as e:
        logger.error(f"Error extracting metadata from {file_path}: {str(e)}")
        return {
            "status": "error",
            "error": str(e)
        }