"""
Agriverse Platform - Satellite Image Analysis Tools
"""
import os
import json
import logging
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
from datetime import datetime
from io import BytesIO
import matplotlib.cm as cm
from matplotlib.colors import Normalize

# Setup logging
logger = logging.getLogger(__name__)

class SatelliteImageAnalyzer:
    """
    Provides analysis functionality for satellite images
    """
    
    def __init__(self, image_path=None, image_data=None):
        """
        Initialize the analyzer with an image
        
        Args:
            image_path (str, optional): Path to the image file
            image_data (bytes, optional): Raw image data
        """
        self.image_path = image_path
        self.image_data = image_data
        self.image = None
        self.metadata = {}
        
        if image_path and os.path.exists(image_path):
            self._load_from_path()
        elif image_data:
            self._load_from_data()
    
    def _load_from_path(self):
        """Load image from file path"""
        try:
            self.image = Image.open(self.image_path)
            self.metadata['format'] = self.image.format
            self.metadata['mode'] = self.image.mode
            self.metadata['size'] = self.image.size
            self.metadata['filename'] = os.path.basename(self.image_path)
            logger.info(f"Loaded image from {self.image_path}")
        except Exception as e:
            logger.error(f"Error loading image from {self.image_path}: {str(e)}")
            raise
    
    def _load_from_data(self):
        """Load image from raw data"""
        try:
            self.image = Image.open(BytesIO(self.image_data))
            self.metadata['format'] = self.image.format
            self.metadata['mode'] = self.image.mode
            self.metadata['size'] = self.image.size
            logger.info("Loaded image from raw data")
        except Exception as e:
            logger.error(f"Error loading image from raw data: {str(e)}")
            raise
    
    def get_basic_info(self):
        """
        Get basic information about the image
        
        Returns:
            dict: Basic image information
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        return {
            'width': self.image.width,
            'height': self.image.height,
            'format': self.image.format,
            'mode': self.image.mode,
            'bands': self.image.getbands(),
            'metadata': self.metadata
        }
    
    def get_histogram_data(self, band=None):
        """
        Calculate histogram data for the image
        
        Args:
            band (int, optional): Specific band to analyze. If None, analyze all bands.
            
        Returns:
            dict: Histogram data for each band
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        result = {}
        
        if band is not None:
            # Get histogram for specific band
            bands = [band]
        else:
            # Get histogram for all bands
            bands = range(len(self.image.getbands()))
            
        for b in bands:
            try:
                if b >= len(self.image.getbands()):
                    continue
                    
                band_name = self.image.getbands()[b]
                hist = self.image.getchannel(b).histogram()
                
                # Convert to list for JSON serialization
                result[band_name] = list(map(int, hist))
            except Exception as e:
                logger.error(f"Error calculating histogram for band {b}: {str(e)}")
                
        return result
    
    def generate_histogram(self, output_path=None, band=None, figsize=(10, 6), dpi=100):
        """
        Generate histogram visualization
        
        Args:
            output_path (str, optional): Path to save the histogram image
            band (int, optional): Specific band to analyze. If None, analyze all bands.
            figsize (tuple): Figure size (width, height) in inches
            dpi (int): DPI for the output image
            
        Returns:
            BytesIO: Image data if output_path is None, else None
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        plt.figure(figsize=figsize)
        
        if band is not None:
            # Plot histogram for specific band
            if band < len(self.image.getbands()):
                band_name = self.image.getbands()[band]
                hist = self.image.getchannel(band).histogram()
                plt.bar(range(256), hist[:256], color=self._get_band_color(band_name), alpha=0.7)
                plt.title(f"Histogram for {band_name} Band")
            else:
                raise ValueError(f"Band index {band} out of range")
        else:
            # Plot histogram for all bands
            for b in range(len(self.image.getbands())):
                band_name = self.image.getbands()[b]
                hist = self.image.getchannel(b).histogram()
                plt.plot(range(256), hist[:256], color=self._get_band_color(band_name), alpha=0.7, label=band_name)
            
            plt.title("Histogram by Band")
            plt.legend()
            
        plt.xlabel("Pixel Value")
        plt.ylabel("Frequency")
        plt.grid(True, alpha=0.3)
        
        if output_path:
            plt.savefig(output_path, dpi=dpi, bbox_inches='tight')
            plt.close()
            return None
        else:
            buf = BytesIO()
            plt.savefig(buf, format='png', dpi=dpi, bbox_inches='tight')
            plt.close()
            buf.seek(0)
            return buf
    
    def generate_thumbnail(self, size=(256, 256), output_path=None):
        """
        Generate a thumbnail of the image
        
        Args:
            size (tuple): Size (width, height) of the thumbnail
            output_path (str, optional): Path to save the thumbnail
            
        Returns:
            BytesIO: Image data if output_path is None, else None
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        # Create a copy to avoid modifying the original
        thumb = self.image.copy()
        thumb.thumbnail(size)
        
        if output_path:
            thumb.save(output_path)
            return None
        else:
            buf = BytesIO()
            thumb.save(buf, format='PNG')
            buf.seek(0)
            return buf
    
    def calculate_ndvi(self, red_band=0, nir_band=3, output_path=None):
        """
        Calculate Normalized Difference Vegetation Index (NDVI)
        
        Args:
            red_band (int): Index of the red band
            nir_band (int): Index of the near-infrared band
            output_path (str, optional): Path to save the NDVI visualization
            
        Returns:
            tuple: (ndvi_array, visualization_bytes)
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        try:
            # Convert image to numpy array
            img_array = np.array(self.image, dtype=np.float32)
            
            # Check if we have enough bands
            if img_array.shape[2] <= max(red_band, nir_band):
                raise ValueError(f"Image does not have enough bands. Shape: {img_array.shape}")
            
            # Extract bands
            red = img_array[:, :, red_band]
            nir = img_array[:, :, nir_band]
            
            # Avoid division by zero
            numerator = nir - red
            denominator = nir + red
            mask = denominator > 0
            
            # Initialize NDVI array
            ndvi = np.zeros_like(red)
            
            # Calculate NDVI where denominator > 0
            ndvi[mask] = numerator[mask] / denominator[mask]
            
            # Visualization
            plt.figure(figsize=(10, 8))
            
            # Use a colormap suitable for NDVI (green for vegetation)
            cmap = cm.RdYlGn
            norm = Normalize(vmin=-1, vmax=1)
            
            plt.imshow(ndvi, cmap=cmap, norm=norm)
            plt.colorbar(label='NDVI')
            plt.title('Normalized Difference Vegetation Index (NDVI)')
            plt.axis('off')
            
            if output_path:
                plt.savefig(output_path, dpi=150, bbox_inches='tight')
                plt.close()
                viz_data = None
            else:
                buf = BytesIO()
                plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
                plt.close()
                buf.seek(0)
                viz_data = buf
                
            return ndvi, viz_data
            
        except Exception as e:
            logger.error(f"Error calculating NDVI: {str(e)}")
            raise
    
    def calculate_statistics(self, band=None):
        """
        Calculate basic statistics for the image
        
        Args:
            band (int, optional): Specific band to analyze. If None, analyze all bands.
            
        Returns:
            dict: Statistics for each band
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        result = {}
        
        try:
            # Convert to numpy array for statistics
            img_array = np.array(self.image)
            
            if band is not None:
                # Calculate for specific band
                bands = [band]
            else:
                # Calculate for all bands
                bands = range(len(self.image.getbands()))
                
            for b in bands:
                if b >= len(self.image.getbands()):
                    continue
                    
                band_name = self.image.getbands()[b]
                band_data = img_array[:, :, b].flatten()
                
                # Calculate statistics
                result[band_name] = {
                    'min': float(np.min(band_data)),
                    'max': float(np.max(band_data)),
                    'mean': float(np.mean(band_data)),
                    'median': float(np.median(band_data)),
                    'std': float(np.std(band_data)),
                    'percentile_25': float(np.percentile(band_data, 25)),
                    'percentile_75': float(np.percentile(band_data, 75))
                }
                
            return result
            
        except Exception as e:
            logger.error(f"Error calculating statistics: {str(e)}")
            raise
    
    def create_false_color_composite(self, band_order=(3, 2, 1), output_path=None):
        """
        Create a false color composite image using the specified bands
        
        Args:
            band_order (tuple): Order of bands to use (RGB)
            output_path (str, optional): Path to save the false color image
            
        Returns:
            BytesIO: Image data if output_path is None, else None
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        try:
            # Check if image has enough bands
            if len(self.image.getbands()) < max(band_order):
                raise ValueError(f"Image does not have enough bands. Available: {self.image.getbands()}")
            
            # Extract specified bands
            bands = [self.image.getchannel(i) for i in band_order]
            
            # Create composite image
            composite = Image.merge('RGB', bands)
            
            if output_path:
                composite.save(output_path)
                return None
            else:
                buf = BytesIO()
                composite.save(buf, format='PNG')
                buf.seek(0)
                return buf
                
        except Exception as e:
            logger.error(f"Error creating false color composite: {str(e)}")
            raise
    
    def _get_band_color(self, band_name):
        """Get appropriate color for a band name"""
        color_map = {
            'R': 'red',
            'G': 'green',
            'B': 'blue',
            'A': 'gray',
            'L': 'black',
            'NIR': 'darkred',
            'SWIR': 'purple'
        }
        
        # Try exact match
        if band_name in color_map:
            return color_map[band_name]
            
        # Try prefix match
        for prefix, color in color_map.items():
            if band_name.startswith(prefix):
                return color
                
        # Default colors for unknown bands
        return 'darkblue'


# Helper functions for analysis outside of class context
def analyze_image(image_path, output_dir=None):
    """
    Analyze an image and generate a comprehensive report
    
    Args:
        image_path (str): Path to the image file
        output_dir (str, optional): Directory to save output files
        
    Returns:
        dict: Analysis results
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")
        
    # Create output directory if specified
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    analyzer = SatelliteImageAnalyzer(image_path=image_path)
    
    # Collect basic info
    info = analyzer.get_basic_info()
    
    # Calculate statistics for all bands
    stats = analyzer.calculate_statistics()
    
    # Generate histogram visualization
    histogram_path = None
    if output_dir:
        histogram_path = os.path.join(output_dir, "histogram.png")
        analyzer.generate_histogram(output_path=histogram_path)
    
    # Generate thumbnail
    thumbnail_path = None
    if output_dir:
        thumbnail_path = os.path.join(output_dir, "thumbnail.png")
        analyzer.generate_thumbnail(output_path=thumbnail_path)
    
    # Try to calculate NDVI if the image has at least 4 bands
    ndvi_result = None
    ndvi_path = None
    if len(info['bands']) >= 4:
        try:
            if output_dir:
                ndvi_path = os.path.join(output_dir, "ndvi.png")
                ndvi_array, _ = analyzer.calculate_ndvi(output_path=ndvi_path)
            else:
                ndvi_array, _ = analyzer.calculate_ndvi()
                
            # Calculate NDVI statistics
            ndvi_stats = {
                'min': float(np.min(ndvi_array)),
                'max': float(np.max(ndvi_array)),
                'mean': float(np.mean(ndvi_array)),
                'median': float(np.median(ndvi_array)),
                'std': float(np.std(ndvi_array))
            }
            
            ndvi_result = {
                'statistics': ndvi_stats,
                'visualization_path': ndvi_path
            }
            
        except Exception as e:
            logger.warning(f"Could not calculate NDVI: {str(e)}")
    
    # Prepare result
    result = {
        'basic_info': info,
        'statistics': stats,
        'histogram_path': histogram_path,
        'thumbnail_path': thumbnail_path,
        'ndvi': ndvi_result,
        'analysis_time': datetime.utcnow().isoformat()
    }
    
    # Save results to JSON if output directory specified
    if output_dir:
        result_path = os.path.join(output_dir, "analysis_results.json")
        with open(result_path, 'w') as f:
            # First convert paths to relative paths or URLs for better portability
            result_json = json.dumps(result, indent=2)
            f.write(result_json)
        
        result['result_json_path'] = result_path
    
    return result