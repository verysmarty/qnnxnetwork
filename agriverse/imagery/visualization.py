"""
Agriverse Platform - Satellite Imagery Visualization Tools
"""
import os
import json
import logging
from io import BytesIO
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from matplotlib.colors import Normalize
from PIL import Image, ImageOps, ImageEnhance
import math

# Setup logging
logger = logging.getLogger(__name__)

class SatelliteImageVisualizer:
    """
    Provides visualization tools for satellite imagery
    """
    
    def __init__(self, image_path=None, image_data=None, analysis_data=None):
        """
        Initialize the visualizer with an image
        
        Args:
            image_path (str, optional): Path to the image file
            image_data (bytes, optional): Raw image data
            analysis_data (dict, optional): Pre-computed analysis data
        """
        self.image_path = image_path
        self.image_data = image_data
        self.image = None
        self.analysis_data = analysis_data
        
        if image_path and os.path.exists(image_path):
            self._load_from_path()
        elif image_data:
            self._load_from_data()
    
    def _load_from_path(self):
        """Load image from file path"""
        try:
            self.image = Image.open(self.image_path)
            logger.info(f"Loaded image from {self.image_path}")
        except Exception as e:
            logger.error(f"Error loading image from {self.image_path}: {str(e)}")
            raise
    
    def _load_from_data(self):
        """Load image from raw data"""
        try:
            self.image = Image.open(BytesIO(self.image_data))
            logger.info("Loaded image from raw data")
        except Exception as e:
            logger.error(f"Error loading image from raw data: {str(e)}")
            raise
    
    def create_enhanced_visualization(self, enhancement_factor=1.5, output_path=None):
        """
        Create an enhanced visualization of the image
        
        Args:
            enhancement_factor (float): Factor to enhance contrast and brightness
            output_path (str, optional): Path to save the enhanced image
            
        Returns:
            BytesIO: Image data if output_path is None, else None
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        try:
            # Convert to RGB if not already
            if self.image.mode != 'RGB':
                if self.image.mode == 'RGBA':
                    # Handle alpha channel
                    img = Image.new('RGB', self.image.size, (0, 0, 0))
                    img.paste(self.image, mask=self.image.split()[3])
                else:
                    img = self.image.convert('RGB')
            else:
                img = self.image.copy()
            
            # Enhance contrast
            enhancer = ImageEnhance.Contrast(img)
            img = enhancer.enhance(enhancement_factor)
            
            # Enhance brightness
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(enhancement_factor)
            
            # Enhance color
            enhancer = ImageEnhance.Color(img)
            img = enhancer.enhance(enhancement_factor)
            
            if output_path:
                img.save(output_path)
                return None
            else:
                buf = BytesIO()
                img.save(buf, format='PNG')
                buf.seek(0)
                return buf
                
        except Exception as e:
            logger.error(f"Error creating enhanced visualization: {str(e)}")
            raise
    
    def create_ndvi_visualization(self, red_band=0, nir_band=3, output_path=None):
        """
        Create an NDVI visualization of the image
        
        Args:
            red_band (int): Index of the red band
            nir_band (int): Index of the near-infrared band
            output_path (str, optional): Path to save the NDVI visualization
            
        Returns:
            BytesIO: Image data if output_path is None, else None
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        try:
            # Convert image to numpy array
            img_array = np.array(self.image, dtype=np.float32)
            
            # Check if we have enough bands
            if len(img_array.shape) < 3 or img_array.shape[2] <= max(red_band, nir_band):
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
                return None
            else:
                buf = BytesIO()
                plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
                plt.close()
                buf.seek(0)
                return buf
                
        except Exception as e:
            logger.error(f"Error creating NDVI visualization: {str(e)}")
            raise
    
    def create_band_composite(self, band_indices=(0, 1, 2), output_path=None):
        """
        Create a composite image using the specified bands
        
        Args:
            band_indices (tuple): Order of bands to use for RGB display
            output_path (str, optional): Path to save the composite image
            
        Returns:
            BytesIO: Image data if output_path is None, else None
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        try:
            # Check if image has enough bands
            if len(self.image.getbands()) < max(band_indices) + 1:
                raise ValueError(f"Image does not have enough bands. Available: {self.image.getbands()}")
            
            # Extract specified bands
            bands = [self.image.getchannel(i) for i in band_indices]
            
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
            logger.error(f"Error creating band composite: {str(e)}")
            raise
    
    def create_multi_band_visualization(self, output_dir=None, individual=False):
        """
        Create visualizations for all bands in the image
        
        Args:
            output_dir (str, optional): Directory to save the visualizations
            individual (bool): Whether to create individual band visualizations
            
        Returns:
            dict: Paths to the created visualizations or BytesIO objects
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        result = {}
        
        try:
            # Get the number of bands
            bands = self.image.getbands()
            num_bands = len(bands)
            
            # Create directory if specified and doesn't exist
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
                
            # If we have more than 3 bands, create different false color composites
            if num_bands >= 3:
                # Traditional RGB
                rgb_path = os.path.join(output_dir, "rgb.png") if output_dir else None
                rgb_bytes = self.create_band_composite(band_indices=(0, 1, 2), output_path=rgb_path)
                result['rgb'] = rgb_path if output_dir else rgb_bytes
                
                # Other common band combinations if available
                if num_bands >= 4:
                    # NIR composite (NIR, Red, Green)
                    nir_path = os.path.join(output_dir, "nir_composite.png") if output_dir else None
                    nir_bytes = self.create_band_composite(band_indices=(3, 0, 1), output_path=nir_path)
                    result['nir_composite'] = nir_path if output_dir else nir_bytes
                    
                    # NDVI
                    ndvi_path = os.path.join(output_dir, "ndvi.png") if output_dir else None
                    ndvi_bytes = self.create_ndvi_visualization(red_band=0, nir_band=3, output_path=ndvi_path)
                    result['ndvi'] = ndvi_path if output_dir else ndvi_bytes
            
            # Create individual band visualizations
            if individual:
                band_results = {}
                for i, band_name in enumerate(bands):
                    band_path = os.path.join(output_dir, f"band_{band_name}.png") if output_dir else None
                    
                    # Extract the band
                    band = self.image.getchannel(i)
                    
                    # Create visualization
                    plt.figure(figsize=(8, 8))
                    plt.imshow(band, cmap='gray')
                    plt.colorbar(label=f'Band {band_name} Value')
                    plt.title(f'Band {band_name}')
                    plt.axis('off')
                    
                    if band_path:
                        plt.savefig(band_path, dpi=150, bbox_inches='tight')
                        plt.close()
                        band_results[band_name] = band_path
                    else:
                        buf = BytesIO()
                        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
                        plt.close()
                        buf.seek(0)
                        band_results[band_name] = buf
                
                result['individual_bands'] = band_results
            
            return result
            
        except Exception as e:
            logger.error(f"Error creating multi-band visualization: {str(e)}")
            raise
    
    def create_timelapse_visualization(self, image_list, output_path=None, duration=100, loop=0):
        """
        Create a timelapse GIF from a list of images
        
        Args:
            image_list (list): List of Image objects or image paths
            output_path (str, optional): Path to save the GIF
            duration (int): Duration between frames in milliseconds
            loop (int): Number of times to loop (0 for infinite)
            
        Returns:
            BytesIO: GIF data if output_path is None, else None
        """
        if not image_list:
            raise ValueError("Empty image list")
            
        try:
            # Load images if paths are provided
            frames = []
            for img in image_list:
                if isinstance(img, str):
                    # It's a path
                    if os.path.exists(img):
                        frames.append(Image.open(img))
                    else:
                        logger.warning(f"Image not found: {img}")
                elif isinstance(img, Image.Image):
                    # It's already an image
                    frames.append(img)
                else:
                    logger.warning(f"Unsupported image type: {type(img)}")
            
            if not frames:
                raise ValueError("No valid images loaded")
                
            # Ensure all images have the same size
            size = frames[0].size
            for i in range(1, len(frames)):
                if frames[i].size != size:
                    frames[i] = frames[i].resize(size)
            
            # Create GIF
            if output_path:
                frames[0].save(
                    output_path,
                    format='GIF',
                    append_images=frames[1:],
                    save_all=True,
                    duration=duration,
                    loop=loop
                )
                return None
            else:
                buf = BytesIO()
                frames[0].save(
                    buf,
                    format='GIF',
                    append_images=frames[1:],
                    save_all=True,
                    duration=duration,
                    loop=loop
                )
                buf.seek(0)
                return buf
                
        except Exception as e:
            logger.error(f"Error creating timelapse visualization: {str(e)}")
            raise
    
    def create_visualization_dashboard(self, output_path=None, include_ndvi=True, include_enhanced=True):
        """
        Create a comprehensive visualization dashboard
        
        Args:
            output_path (str, optional): Path to save the dashboard image
            include_ndvi (bool): Whether to include NDVI visualization
            include_enhanced (bool): Whether to include enhanced visualization
            
        Returns:
            BytesIO: Image data if output_path is None, else None
        """
        if not self.image:
            raise ValueError("No image loaded")
            
        try:
            # Number of visualizations
            num_viz = 1  # Original image
            if include_ndvi:
                num_viz += 1
            if include_enhanced:
                num_viz += 1
                
            # Calculate grid dimensions
            grid_size = math.ceil(math.sqrt(num_viz))
            rows = grid_size
            cols = math.ceil(num_viz / rows)
            
            # Create figure
            fig, axes = plt.subplots(rows, cols, figsize=(cols*6, rows*6))
            
            # Flatten axes if it's a grid
            if num_viz > 1:
                axes = axes.flatten()
            else:
                axes = [axes]
            
            # Original image
            axes[0].imshow(np.array(self.image))
            axes[0].set_title("Original Image")
            axes[0].axis('off')
            
            viz_index = 1
            
            # Enhanced visualization
            if include_enhanced and viz_index < len(axes):
                enhanced_buf = self.create_enhanced_visualization()
                enhanced_img = Image.open(enhanced_buf)
                axes[viz_index].imshow(np.array(enhanced_img))
                axes[viz_index].set_title("Enhanced Visualization")
                axes[viz_index].axis('off')
                viz_index += 1
            
            # NDVI visualization
            if include_ndvi and viz_index < len(axes):
                try:
                    ndvi_buf = self.create_ndvi_visualization()
                    ndvi_img = Image.open(ndvi_buf)
                    axes[viz_index].imshow(np.array(ndvi_img))
                    axes[viz_index].set_title("NDVI Visualization")
                    axes[viz_index].axis('off')
                    viz_index += 1
                except ValueError as e:
                    logger.warning(f"Could not create NDVI visualization: {str(e)}")
            
            # Hide any unused subplots
            for i in range(viz_index, len(axes)):
                axes[i].axis('off')
            
            plt.tight_layout()
            
            if output_path:
                plt.savefig(output_path, dpi=150, bbox_inches='tight')
                plt.close()
                return None
            else:
                buf = BytesIO()
                plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
                plt.close()
                buf.seek(0)
                return buf
                
        except Exception as e:
            logger.error(f"Error creating visualization dashboard: {str(e)}")
            raise


# Helper functions for visualization outside of class context
def visualize_image(image_path, output_dir=None):
    """
    Create a comprehensive set of visualizations for an image
    
    Args:
        image_path (str): Path to the image file
        output_dir (str, optional): Directory to save visualizations
        
    Returns:
        dict: Paths to the created visualizations
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")
        
    # Create output directory if specified
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    visualizer = SatelliteImageVisualizer(image_path=image_path)
    
    result = {}
    
    # Create dashboard visualization
    dashboard_path = os.path.join(output_dir, "dashboard.png") if output_dir else None
    visualizer.create_visualization_dashboard(output_path=dashboard_path)
    result['dashboard'] = dashboard_path
    
    # Create multi-band visualizations
    multi_band_result = visualizer.create_multi_band_visualization(output_dir=output_dir, individual=True)
    result.update(multi_band_result)
    
    # Create enhanced visualization
    enhanced_path = os.path.join(output_dir, "enhanced.png") if output_dir else None
    visualizer.create_enhanced_visualization(output_path=enhanced_path)
    result['enhanced'] = enhanced_path
    
    # Save visualization index if output directory specified
    if output_dir:
        index_path = os.path.join(output_dir, "visualization_index.json")
        with open(index_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        result['index_path'] = index_path
    
    return result