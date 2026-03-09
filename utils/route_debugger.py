"""
Route Debugger Utility

This module provides an AI-powered route debugging system for Flask applications,
with visual path mapping capabilities to diagnose and troubleshoot routing issues.
"""

import json
import re
import os
from collections import defaultdict
from flask import Flask, url_for, request
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from io import BytesIO
import base64

class RouteDebugger:
    """AI-powered route debugger with visual path mapping for Flask applications."""
    
    def __init__(self, app):
        """Initialize the route debugger with a Flask application.
        
        Args:
            app: A Flask application instance
        """
        self.app = app
        self.graph = None
        self.route_map = {}
        self.route_usage = defaultdict(int)
        self.error_routes = set()
        self.route_patterns = []
    
    def analyze_routes(self):
        """Analyze all registered routes in the Flask application."""
        self.route_map = {}
        with self.app.test_request_context():
            for rule in self.app.url_map.iter_rules():
                # Skip static routes or admin routes
                if 'static' in rule.endpoint or rule.rule.startswith('/admin'):
                    continue
                
                methods = ','.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))
                try:
                    # Try to get the function name for each route
                    func = self.app.view_functions[rule.endpoint]
                    function_name = func.__name__
                    module_name = func.__module__
                    docstring = func.__doc__ or ''
                except (KeyError, AttributeError):
                    function_name = rule.endpoint
                    module_name = 'unknown'
                    docstring = ''
                
                self.route_map[rule.rule] = {
                    'endpoint': rule.endpoint,
                    'methods': methods,
                    'function': function_name,
                    'module': module_name,
                    'docstring': docstring.strip() if docstring else '',
                    'parameters': [p for p in rule.arguments],
                    'usage_count': self.route_usage.get(rule.rule, 0),
                    'error_rate': 1.0 if rule.rule in self.error_routes else 0.0
                }
        
        # Extract common route patterns
        self._analyze_route_patterns()
        
        return self.route_map
    
    def _analyze_route_patterns(self):
        """Analyze route patterns and group similar routes."""
        self.route_patterns = []
        
        # Group routes by pattern
        patterns = defaultdict(list)
        
        for route in self.route_map:
            # Replace route parameters with placeholders
            pattern = re.sub(r'<[^>]+>', '<param>', route)
            patterns[pattern].append(route)
        
        # Store patterns with multiple routes
        for pattern, routes in patterns.items():
            if len(routes) > 1:
                self.route_patterns.append({
                    'pattern': pattern,
                    'routes': routes,
                    'count': len(routes)
                })
        
        # Sort patterns by count descending
        self.route_patterns.sort(key=lambda x: x['count'], reverse=True)
    
    def log_request(self, route, status_code):
        """Log a request to a specific route with its status code.
        
        Args:
            route: The route path
            status_code: HTTP status code of the response
        """
        self.route_usage[route] += 1
        
        if status_code >= 400:
            self.error_routes.add(route)
    
    def build_route_graph(self):
        """Build a graph visualization of the application's routes.
        
        Returns:
            A base64 encoded PNG image of the route graph
        """
        # Create a directed graph
        G = nx.DiGraph()
        
        # First, collect all route segments
        segments = {}
        for route in self.route_map:
            parts = [p for p in route.split('/') if p]
            
            current_path = ''
            for i, part in enumerate(parts):
                parent_path = current_path
                current_path = f"{current_path}/{part}" if current_path else f"/{part}"
                
                if current_path not in segments:
                    segments[current_path] = {
                        'name': part,
                        'parent': parent_path,
                        'is_endpoint': current_path in self.route_map,
                        'usage': self.route_usage.get(current_path, 0),
                        'error': current_path in self.error_routes
                    }
        
        # Add root node
        G.add_node('/', label='/', size=800, color='#1f77b4')
        
        # Add all segments to the graph
        for path, data in segments.items():
            # Skip root as it's already added
            if path == '/':
                continue
                
            # Determine node color based on whether it's an endpoint and error status
            if data['is_endpoint']:
                color = '#d62728' if data['error'] else '#2ca02c'  # Red for errors, green for valid endpoints
            else:
                color = '#7f7f7f'  # Gray for intermediate nodes
            
            # Calculate node size based on usage
            size = 300 + (data['usage'] * 50)
            
            G.add_node(path, label=data['name'], size=size, color=color)
            G.add_edge(data['parent'] or '/', path)
        
        self.graph = G
        
        # Generate the visualization
        return self._generate_graph_image()
    
    def _generate_graph_image(self):
        """Generate an image of the route graph.
        
        Returns:
            A base64 encoded PNG image
        """
        plt.figure(figsize=(12, 10))
        
        # Use a spring layout instead of graphviz (doesn't require pygraphviz)
        pos = nx.spring_layout(self.graph, k=0.15, iterations=50, seed=42)
        
        # Extract node attributes
        node_colors = [self.graph.nodes[n]['color'] for n in self.graph.nodes]
        node_sizes = [self.graph.nodes[n].get('size', 300) for n in self.graph.nodes]
        node_labels = {n: self.graph.nodes[n]['label'] for n in self.graph.nodes}
        
        # Draw the graph
        nx.draw_networkx_nodes(self.graph, pos, node_color=node_colors, 
                              node_size=node_sizes, alpha=0.8)
        nx.draw_networkx_edges(self.graph, pos, edge_color='gray', arrows=True, 
                              arrowsize=20, width=1.5, alpha=0.6)
        nx.draw_networkx_labels(self.graph, pos, labels=node_labels, font_size=10, 
                               font_weight='bold', font_color='white')
        
        # Add a title
        plt.title('Application Route Structure', fontsize=16)
        
        # Remove axis
        plt.axis('off')
        
        # Add a legend
        from matplotlib.lines import Line2D
        legend_elements = [
            Line2D([0], [0], marker='o', color='w', markerfacecolor='#1f77b4', 
                   label='Root', markersize=10),
            Line2D([0], [0], marker='o', color='w', markerfacecolor='#2ca02c', 
                   label='Valid Endpoint', markersize=10),
            Line2D([0], [0], marker='o', color='w', markerfacecolor='#d62728', 
                   label='Error Endpoint', markersize=10),
            Line2D([0], [0], marker='o', color='w', markerfacecolor='#7f7f7f', 
                   label='Intermediate Path', markersize=10)
        ]
        plt.legend(handles=legend_elements, loc='lower right')
        
        # Save the figure to a BytesIO object
        buffer = BytesIO()
        plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
        plt.close()
        
        # Encode the image to base64
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.read()).decode()
        
        return image_base64
    
    def identify_missing_routes(self, template_directory='templates'):
        """Identify potentially missing routes based on template files.
        
        Args:
            template_directory: Path to the Flask template directory
        
        Returns:
            A list of potentially missing routes
        """
        missing_routes = []
        
        # Get all existing routes
        existing_routes = set(self.route_map.keys())
        
        # Process template files to find href links
        for root, _, files in os.walk(template_directory):
            for file in files:
                if not file.endswith(('.html', '.jinja', '.jinja2')):
                    continue
                
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        
                        # Find all href attributes
                        # Avoid matching Jinja2 template syntax inside href
                        href_pattern = re.compile(r'href=[\'"]((?:(?!\{\{|\}\}).)+)[\'"]')
                        hrefs = href_pattern.findall(content)
                        
                        # Find all url_for patterns 
                        url_for_pattern = re.compile(r'\{\{\s*url_for\(([^}]+)\)\s*\}\}')
                        url_for_matches = url_for_pattern.findall(content)
                        
                        # Handle any improperly formatted url_for calls that might be causing issues
                        if not url_for_matches and '{{ url_for(' in content:
                            # Print line numbers of potential issues
                            lines = content.split('\n')
                            for i, line in enumerate(lines):
                                if '{{ url_for(' in line and not re.search(r'\{\{\s*url_for\(([^}]+)\)\s*\}\}', line):
                                    print(f"Potentially malformed url_for in {filepath} at line {i+1}: {line.strip()}")
                        
                        for href in hrefs:
                            # Skip external links, anchors, and static resources
                            if (href.startswith('http') or href.startswith('#') or 
                                href.startswith('tel:') or href.startswith('mailto:') or
                                '/static/' in href):
                                continue
                            
                            # Normalize route
                            route = href
                            if not route.startswith('/'):
                                route = f'/{route}'
                            
                            # Remove query parameters and hash fragments
                            route = route.split('?')[0].split('#')[0]
                            
                            # Check if route exists
                            route_exists = False
                            for existing_route in existing_routes:
                                # Check exact match
                                if route == existing_route:
                                    route_exists = True
                                    break
                                
                                # Check if the route matches a parameterized route
                                if '<' in existing_route:
                                    # Convert route pattern to regex
                                    pattern = re.sub(r'<[^>]+>', r'[^/]+', existing_route)
                                    pattern = f'^{pattern}$'
                                    if re.match(pattern, route):
                                        route_exists = True
                                        break
                            
                            if not route_exists and route not in [m['route'] for m in missing_routes]:
                                missing_routes.append({
                                    'route': route,
                                    'found_in': filepath,
                                    'href': href
                                })
                except Exception as e:
                    print(f"Error processing template {filepath}: {str(e)}")
        
        return missing_routes
    
    def suggest_missing_implementations(self):
        """Suggest implementations for missing routes based on patterns.
        
        Returns:
            A dictionary of suggestions for missing routes
        """
        missing_routes = self.identify_missing_routes()
        suggestions = {}
        
        for missing in missing_routes:
            route = missing['route']
            
            # Find similar existing routes based on patterns
            similar_routes = []
            for existing_route, route_data in self.route_map.items():
                # Simple pattern matching - compare path segments
                missing_parts = route.split('/')
                existing_parts = existing_route.split('/')
                
                # If they have the same number of segments, they might be similar
                if len(missing_parts) == len(existing_parts):
                    similarity = sum(1 for a, b in zip(missing_parts, existing_parts) 
                                   if a == b or ('<' in b and a))
                    similarity_ratio = similarity / len(missing_parts)
                    
                    if similarity_ratio > 0.5:  # At least 50% similar
                        similar_routes.append({
                            'route': existing_route,
                            'similarity': similarity_ratio,
                            'function': route_data['function'],
                            'docstring': route_data['docstring']
                        })
            
            # Sort by similarity
            similar_routes.sort(key=lambda x: x['similarity'], reverse=True)
            
            # Generate a suggested implementation
            if similar_routes:
                best_match = similar_routes[0]
                
                # Extract the function name based on route pattern
                route_parts = route.strip('/').split('/')
                function_name = '_'.join(route_parts) if route_parts else 'index'
                function_name = re.sub(r'[^a-zA-Z0-9_]', '_', function_name)
                
                docstring = f'"""{function_name.replace("_", " ").title()}"""\n'
                code = f"""@app.route('{route}')
def {function_name}():
    {docstring}    return render_template('{route.strip("/")}.html')
"""
                
                suggestions[route] = {
                    'code': code,
                    'similar_routes': similar_routes[:3],  # Top 3 similar routes
                    'found_in': missing['found_in']
                }
        
        return suggestions
    
    def generate_report(self):
        """Generate a comprehensive report about the application routes.
        
        Returns:
            A dictionary containing the route analysis report
        """
        # Ensure routes are analyzed
        self.analyze_routes()
        
        # Build the route graph
        graph_image = self.build_route_graph()
        
        # Identify missing routes and get suggestions
        missing_routes = self.identify_missing_routes()
        suggestions = self.suggest_missing_implementations()
        
        # Route statistics
        total_routes = len(self.route_map)
        error_routes = len(self.error_routes)
        
        # Group routes by module
        modules = defaultdict(list)
        for route, data in self.route_map.items():
            modules[data['module']].append(route)
        
        # Group routes by HTTP method
        methods = defaultdict(list)
        for route, data in self.route_map.items():
            for method in data['methods'].split(','):
                if method:
                    methods[method].append(route)
        
        return {
            'total_routes': total_routes,
            'error_routes': error_routes,
            'route_map': self.route_map,
            'graph_image': graph_image,
            'missing_routes': missing_routes,
            'suggestions': suggestions,
            'modules': dict(modules),
            'methods': dict(methods),
            'patterns': self.route_patterns
        }
    
    def debug_route(self, route_path):
        """Debug a specific route and provide detailed analysis.
        
        Args:
            route_path: The route path to debug
        
        Returns:
            A dictionary containing debug information for the route
        """
        # Ensure routes are analyzed
        self.analyze_routes()
        
        # Check if route exists
        existing_route = None
        route_data = None
        
        for r, data in self.route_map.items():
            if r == route_path:
                existing_route = r
                route_data = data
                break
        
        if existing_route is None:
            # Try to match against parameterized routes
            for r, data in self.route_map.items():
                if '<' in r:
                    pattern = re.sub(r'<[^>]+>', r'[^/]+', r)
                    pattern = f'^{pattern}$'
                    if re.match(pattern, route_path):
                        existing_route = r
                        route_data = data
                        break
        
        if existing_route is None:
            # Route doesn't exist, generate suggestions
            suggestions = self.suggest_missing_implementations()
            suggestion = suggestions.get(route_path, {'code': None, 'similar_routes': []})
            
            return {
                'exists': False,
                'route': route_path,
                'suggestion': suggestion['code'],
                'similar_routes': suggestion['similar_routes'],
                'missing_info': next((m for m in self.identify_missing_routes() 
                                   if m['route'] == route_path), None)
            }
        
        # Get detailed information about the route
        view_function = self.app.view_functions.get(route_data['endpoint'])
        source_code = None
        
        if view_function:
            try:
                import inspect
                source_code = inspect.getsource(view_function)
            except Exception:
                source_code = "Could not retrieve source code."
        
        # Attempt to find the template if it's using render_template
        template = None
        if source_code:
            template_match = re.search(r'render_template\([\'"]([^\'"]+)[\'"]', source_code)
            if template_match:
                template = template_match.group(1)
        
        # Try to get dependencies of this route
        dependencies = []
        if source_code:
            import_matches = re.findall(r'(?:from|import)\s+([a-zA-Z0-9_.]+)', source_code)
            dependencies = list(set(import_matches))
        
        return {
            'exists': True,
            'route': existing_route,
            'data': route_data,
            'source_code': source_code,
            'template': template,
            'dependencies': dependencies,
            'usage_count': self.route_usage.get(existing_route, 0),
            'is_error_route': existing_route in self.error_routes
        }

# Route debugger middleware for Flask
class RouteDebuggerMiddleware:
    """Middleware to log route usage for the Route Debugger."""
    
    def __init__(self, app, debugger):
        """Initialize the middleware.
        
        Args:
            app: The Flask application
            debugger: A RouteDebugger instance
        """
        self.app = app
        self.debugger = debugger
    
    def __call__(self, environ, start_response):
        """WSGI middleware interface."""
        
        # Track original start_response to capture status code
        def custom_start_response(status, headers, exc_info=None):
            # Extract status code from status string (e.g., "200 OK")
            status_code = int(status.split(' ')[0])
            
            # Log the request in the debugger
            path = environ.get('PATH_INFO', '/')
            self.debugger.log_request(path, status_code)
            
            # Call the original start_response
            return start_response(status, headers, exc_info)
        
        # Continue with the WSGI application
        return self.app(environ, custom_start_response)