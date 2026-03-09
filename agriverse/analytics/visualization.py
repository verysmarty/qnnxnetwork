"""
Agriverse Platform - Data Visualization Utilities
"""
import json
import base64
from io import BytesIO
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime, timedelta

def generate_time_series_chart(data, title, y_label, colors=None):
    """
    Generate a time series chart from the provided data
    
    Args:
        data: Dictionary with 'timestamps' and series data
        title: Title of the chart
        y_label: Label for the y-axis
        colors: Optional list of colors for each series
        
    Returns:
        Base64 encoded PNG image
    """
    if 'timestamps' not in data or len(data['timestamps']) == 0:
        return None
    
    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Convert timestamps to datetime objects
    timestamps = [datetime.fromisoformat(ts) for ts in data['timestamps']]
    
    # Plot each series
    series_names = [key for key in data.keys() if key != 'timestamps']
    
    if not colors:
        colors = plt.cm.tab10.colors
    
    for i, series_name in enumerate(series_names):
        series_data = data[series_name]
        color = colors[i % len(colors)]
        ax.plot(timestamps, series_data, label=series_name, color=color)
    
    # Format the chart
    ax.set_title(title)
    ax.set_xlabel('Time')
    ax.set_ylabel(y_label)
    ax.grid(True, linestyle='--', alpha=0.7)
    ax.legend()
    
    # Format the x-axis with proper date formatting
    fig.autofmt_xdate()
    
    # Save the figure to a BytesIO object
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=100)
    plt.close(fig)
    
    # Encode the image as base64
    buf.seek(0)
    img_str = base64.b64encode(buf.read()).decode('utf-8')
    
    return img_str

def generate_bar_chart(categories, values, title, x_label, y_label, color=None):
    """
    Generate a bar chart from the provided data
    
    Args:
        categories: List of category names
        values: List of values for each category
        title: Title of the chart
        x_label: Label for the x-axis
        y_label: Label for the y-axis
        color: Optional color for the bars
        
    Returns:
        Base64 encoded PNG image
    """
    if not categories or not values or len(categories) != len(values):
        return None
    
    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Create the bar chart
    if color:
        bars = ax.bar(categories, values, color=color)
    else:
        bars = ax.bar(categories, values)
    
    # Add value labels on top of each bar
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}',
                ha='center', va='bottom')
    
    # Format the chart
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.grid(True, axis='y', linestyle='--', alpha=0.7)
    
    # Rotate x-axis labels for better readability if needed
    if max(len(str(cat)) for cat in categories) > 8:
        plt.xticks(rotation=45, ha='right')
    
    plt.tight_layout()
    
    # Save the figure to a BytesIO object
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=100)
    plt.close(fig)
    
    # Encode the image as base64
    buf.seek(0)
    img_str = base64.b64encode(buf.read()).decode('utf-8')
    
    return img_str

def generate_pie_chart(labels, sizes, title, colors=None, explode=None):
    """
    Generate a pie chart from the provided data
    
    Args:
        labels: List of category labels
        sizes: List of values for each category
        title: Title of the chart
        colors: Optional list of colors for each slice
        explode: Optional list of values to "explode" slices from the pie
        
    Returns:
        Base64 encoded PNG image
    """
    if not labels or not sizes or len(labels) != len(sizes):
        return None
    
    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(8, 8))
    
    # Create the pie chart
    if explode is None:
        explode = [0] * len(labels)
    
    patches, texts, autotexts = ax.pie(
        sizes, 
        explode=explode,
        labels=labels,
        colors=colors,
        autopct='%1.1f%%',
        shadow=True,
        startangle=90
    )
    
    # Make the percentage text readable
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontsize(10)
    
    # Format the chart
    ax.set_title(title)
    ax.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle
    
    plt.tight_layout()
    
    # Save the figure to a BytesIO object
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=100)
    plt.close(fig)
    
    # Encode the image as base64
    buf.seek(0)
    img_str = base64.b64encode(buf.read()).decode('utf-8')
    
    return img_str

def generate_scatter_plot(x_data, y_data, title, x_label, y_label, color=None, marker='o', size=None, labels=None):
    """
    Generate a scatter plot from the provided data
    
    Args:
        x_data: List of x-coordinates
        y_data: List of y-coordinates
        title: Title of the chart
        x_label: Label for the x-axis
        y_label: Label for the y-axis
        color: Optional color for the points
        marker: Marker style
        size: Optional point sizes
        labels: Optional point labels
        
    Returns:
        Base64 encoded PNG image
    """
    if not x_data or not y_data or len(x_data) != len(y_data):
        return None
    
    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Create the scatter plot
    if size is None:
        size = [30] * len(x_data)
    
    scatter = ax.scatter(x_data, y_data, s=size, c=color, marker=marker, alpha=0.6)
    
    # Add labels if provided
    if labels:
        for i, txt in enumerate(labels):
            ax.annotate(txt, (x_data[i], y_data[i]), xytext=(5, 5), textcoords='offset points')
    
    # Format the chart
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.grid(True, linestyle='--', alpha=0.7)
    
    plt.tight_layout()
    
    # Save the figure to a BytesIO object
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=100)
    plt.close(fig)
    
    # Encode the image as base64
    buf.seek(0)
    img_str = base64.b64encode(buf.read()).decode('utf-8')
    
    return img_str

def generate_heatmap(data, row_labels, col_labels, title, cmap='viridis'):
    """
    Generate a heatmap from the provided data
    
    Args:
        data: 2D array of values
        row_labels: Labels for rows
        col_labels: Labels for columns
        title: Title of the chart
        cmap: Colormap name
        
    Returns:
        Base64 encoded PNG image
    """
    if not data or not row_labels or not col_labels:
        return None
    
    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Create the heatmap
    im = ax.imshow(data, cmap=cmap)
    
    # Add colorbar
    cbar = ax.figure.colorbar(im, ax=ax)
    
    # Set tick labels
    ax.set_xticks(np.arange(len(col_labels)))
    ax.set_yticks(np.arange(len(row_labels)))
    ax.set_xticklabels(col_labels)
    ax.set_yticklabels(row_labels)
    
    # Rotate the tick labels and set their alignment
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")
    
    # Add value annotations
    for i in range(len(row_labels)):
        for j in range(len(col_labels)):
            text = ax.text(j, i, f"{data[i][j]:.1f}", ha="center", va="center", color="white")
    
    # Format the chart
    ax.set_title(title)
    fig.tight_layout()
    
    # Save the figure to a BytesIO object
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=100)
    plt.close(fig)
    
    # Encode the image as base64
    buf.seek(0)
    img_str = base64.b64encode(buf.read()).decode('utf-8')
    
    return img_str

def generate_soil_radar_chart(soil_data, field_name):
    """
    Generate a radar chart for soil metrics
    
    Args:
        soil_data: Dictionary with soil metrics
        field_name: Name of the field for the title
        
    Returns:
        Base64 encoded PNG image
    """
    # Normalize the soil data for the radar chart
    # Each metric has a different scale, so we normalize them
    
    # Reference ranges for normalization
    reference_ranges = {
        'ph': (5.5, 7.5),           # typical good range for pH
        'nitrogen': (0, 100),        # ppm
        'phosphorus': (0, 50),       # ppm
        'potassium': (0, 300),       # ppm
        'organic_matter': (0, 10)    # percentage
    }
    
    # Extract the latest values or use average if multiple values
    metrics = {}
    for metric in reference_ranges.keys():
        if metric in soil_data and soil_data[metric]:
            # Filter out None values
            values = [val for val in soil_data[metric] if val is not None]
            if values:
                metrics[metric] = sum(values) / len(values)
            else:
                metrics[metric] = None
        else:
            metrics[metric] = None
    
    # If we don't have enough data, return None
    if all(value is None for value in metrics.values()):
        return None
    
    # Replace None values with 0 for plotting
    for metric in metrics:
        if metrics[metric] is None:
            metrics[metric] = 0
    
    # Normalize the values between 0 and 1 based on reference ranges
    normalized_metrics = {}
    for metric, value in metrics.items():
        min_val, max_val = reference_ranges[metric]
        # Clip to range and normalize
        normalized_value = max(0, min(value, max_val))
        normalized_value = (normalized_value - min_val) / (max_val - min_val)
        normalized_metrics[metric] = normalized_value
    
    # Prepare data for radar chart
    categories = list(normalized_metrics.keys())
    values = [normalized_metrics[cat] for cat in categories]
    
    # Close the polygon by repeating the first value
    values.append(values[0])
    categories.append(categories[0])
    
    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    
    # Number of variables
    N = len(categories) - 1
    
    # What will be the angle of each axis in the plot
    # (we divide the plot / number of variables)
    angles = [n / float(N) * 2 * np.pi for n in range(N)]
    angles += [angles[0]]  # Close the loop
    
    # Draw one axis per variable and add labels
    plt.xticks(angles[:-1], categories[:-1])
    
    # Draw the chart
    ax.plot(angles, values, linewidth=1, linestyle='solid')
    ax.fill(angles, values, alpha=0.1)
    
    # Add labels at each point
    for i, (angle, value, category) in enumerate(zip(angles[:-1], values[:-1], categories[:-1])):
        ax.annotate(
            f"{category}: {metrics[category]:.1f}",
            xy=(angle, value),
            xytext=(angle, value + 0.1),
            arrowprops=dict(arrowstyle='->', connectionstyle='arc3'),
            horizontalalignment='center',
            verticalalignment='bottom'
        )
    
    # Set chart title
    plt.title(f"Soil Analysis for {field_name}")
    
    # Save the figure to a BytesIO object
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=100)
    plt.close(fig)
    
    # Encode the image as base64
    buf.seek(0)
    img_str = base64.b64encode(buf.read()).decode('utf-8')
    
    return img_str

def format_for_d3(data, chart_type):
    """
    Format data for D3.js visualizations
    
    Args:
        data: The data to format
        chart_type: The type of chart to format for
        
    Returns:
        Formatted data for D3.js
    """
    if chart_type == 'time_series':
        # Expected structure: {'timestamps': [...], 'series1': [...], 'series2': [...]}
        if 'timestamps' not in data or len(data['timestamps']) == 0:
            return None
        
        series_names = [key for key in data.keys() if key != 'timestamps']
        formatted_data = []
        
        for i, timestamp in enumerate(data['timestamps']):
            point = {'date': timestamp}
            for series in series_names:
                if i < len(data[series]):
                    point[series] = data[series][i]
            formatted_data.append(point)
        
        return formatted_data
    
    elif chart_type == 'bar':
        # Expected structure: {'categories': [...], 'values': [...]}
        if 'categories' not in data or 'values' not in data:
            return None
        
        formatted_data = []
        for i, category in enumerate(data['categories']):
            if i < len(data['values']):
                formatted_data.append({
                    'category': category,
                    'value': data['values'][i]
                })
        
        return formatted_data
    
    elif chart_type == 'pie':
        # Expected structure: {'labels': [...], 'values': [...]}
        if 'labels' not in data or 'values' not in data:
            return None
        
        formatted_data = []
        for i, label in enumerate(data['labels']):
            if i < len(data['values']):
                formatted_data.append({
                    'label': label,
                    'value': data['values'][i]
                })
        
        return formatted_data
    
    # Default: return the original data
    return data