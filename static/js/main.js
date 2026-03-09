/**
 * Main JavaScript file for Qnnex Platform Implementation
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize Feather icons
    feather.replace();
    
    // Enable tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Enable popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Format JSON in textareas
    document.querySelectorAll('textarea.json-format').forEach(function(textarea) {
        textarea.addEventListener('blur', function() {
            try {
                const json = JSON.parse(this.value);
                this.value = JSON.stringify(json, null, 2);
            } catch (e) {
                // Not valid JSON, don't format
            }
        });
    });
    
    // Show current date/time in status bars
    document.querySelectorAll('.current-time').forEach(function(element) {
        const updateTime = function() {
            const now = new Date();
            element.textContent = now.toLocaleString();
        };
        updateTime();
        setInterval(updateTime, 1000);
    });
    
    // Add responsive table wrapper if not already present
    document.querySelectorAll('table').forEach(function(table) {
        if (!table.parentElement.classList.contains('table-responsive') && 
            !table.parentElement.classList.contains('dataTables_wrapper')) {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        }
    });
    
    // Toggle visibility of elements with data-toggle-target attribute
    document.querySelectorAll('[data-toggle-target]').forEach(function(element) {
        element.addEventListener('click', function(e) {
            e.preventDefault();
            const targetId = this.getAttribute('data-toggle-target');
            const targetElement = document.getElementById(targetId);
            
            if (targetElement) {
                if (targetElement.style.display === 'none') {
                    targetElement.style.display = '';
                    this.textContent = this.getAttribute('data-toggle-hide-text') || 'Hide';
                } else {
                    targetElement.style.display = 'none';
                    this.textContent = this.getAttribute('data-toggle-show-text') || 'Show';
                }
            }
        });
    });
    
    // Collapsible JSON Tree
    document.querySelectorAll('.json-tree-view').forEach(function(container) {
        try {
            const jsonData = JSON.parse(container.getAttribute('data-json'));
            renderJsonTree(container, jsonData);
        } catch (e) {
            container.textContent = "Invalid JSON data";
        }
    });
    
    // Function to render JSON as expandable tree
    function renderJsonTree(container, data, level = 0) {
        const ul = document.createElement('ul');
        ul.className = 'json-tree';
        
        if (level === 0) {
            container.innerHTML = '';
            container.appendChild(ul);
        }
        
        if (Array.isArray(data)) {
            data.forEach((item, index) => {
                const li = document.createElement('li');
                
                if (typeof item === 'object' && item !== null) {
                    const toggleBtn = document.createElement('button');
                    toggleBtn.className = 'btn btn-sm json-toggle';
                    toggleBtn.textContent = '+';
                    toggleBtn.addEventListener('click', function() {
                        const childContainer = this.nextElementSibling;
                        if (childContainer.style.display === 'none') {
                            childContainer.style.display = '';
                            this.textContent = '-';
                        } else {
                            childContainer.style.display = 'none';
                            this.textContent = '+';
                        }
                    });
                    
                    li.appendChild(toggleBtn);
                    li.appendChild(document.createTextNode(` [${index}]: ${Array.isArray(item) ? 'Array' : 'Object'}`));
                    
                    const childContainer = document.createElement('div');
                    childContainer.style.display = 'none';
                    childContainer.style.paddingLeft = '20px';
                    li.appendChild(childContainer);
                    
                    const childUl = document.createElement('ul');
                    childContainer.appendChild(childUl);
                    renderJsonTree(childUl, item, level + 1);
                } else {
                    li.textContent = `[${index}]: ${formatValue(item)}`;
                }
                
                ul.appendChild(li);
            });
        } else if (typeof data === 'object' && data !== null) {
            Object.keys(data).forEach(key => {
                const li = document.createElement('li');
                const value = data[key];
                
                if (typeof value === 'object' && value !== null) {
                    const toggleBtn = document.createElement('button');
                    toggleBtn.className = 'btn btn-sm json-toggle';
                    toggleBtn.textContent = '+';
                    toggleBtn.addEventListener('click', function() {
                        const childContainer = this.nextElementSibling;
                        if (childContainer.style.display === 'none') {
                            childContainer.style.display = '';
                            this.textContent = '-';
                        } else {
                            childContainer.style.display = 'none';
                            this.textContent = '+';
                        }
                    });
                    
                    li.appendChild(toggleBtn);
                    li.appendChild(document.createTextNode(` "${key}": ${Array.isArray(value) ? 'Array' : 'Object'}`));
                    
                    const childContainer = document.createElement('div');
                    childContainer.style.display = 'none';
                    childContainer.style.paddingLeft = '20px';
                    li.appendChild(childContainer);
                    
                    const childUl = document.createElement('ul');
                    childContainer.appendChild(childUl);
                    renderJsonTree(childUl, value, level + 1);
                } else {
                    li.textContent = `"${key}": ${formatValue(value)}`;
                }
                
                ul.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.textContent = formatValue(data);
            ul.appendChild(li);
        }
        
        return ul;
    }
    
    // Format JSON values for display
    function formatValue(value) {
        if (value === null) return 'null';
        if (value === undefined) return 'undefined';
        if (typeof value === 'string') return `"${value}"`;
        return value.toString();
    }
    
    // Form validation
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!this.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            
            this.classList.add('was-validated');
        }, false);
    });
});

/**
 * Updates a progress bar with a certain percentage
 * @param {string} elementId - The ID of the progress bar element
 * @param {number} percent - The percentage to set (0-100)
 */
function updateProgressBar(elementId, percent) {
    const progressBar = document.getElementById(elementId);
    if (progressBar) {
        progressBar.style.width = percent + '%';
        progressBar.setAttribute('aria-valuenow', percent);
        progressBar.textContent = percent + '%';
    }
}

/**
 * Show a toast notification
 * @param {string} message - The message to display
 * @param {string} type - The type of toast (success, error, warning, info)
 */
function showToast(message, type = 'info') {
    // Check if toast container exists, create if not
    let toastContainer = document.querySelector('.toast-container');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        document.body.appendChild(toastContainer);
    }
    
    // Create toast element
    const toastId = 'toast-' + Date.now();
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type}`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    toast.setAttribute('id', toastId);
    
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
    `;
    
    toastContainer.appendChild(toast);
    
    // Initialize and show the toast
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
    
    // Remove from DOM after hidden
    toast.addEventListener('hidden.bs.toast', function() {
        this.remove();
    });
}

/**
 * Format a date string
 * @param {string} dateStr - The date string to format
 * @param {boolean} includeTime - Whether to include time in the output
 * @returns {string} - The formatted date
 */
function formatDate(dateStr, includeTime = true) {
    const date = new Date(dateStr);
    const options = {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    };
    
    if (includeTime) {
        options.hour = '2-digit';
        options.minute = '2-digit';
    }
    
    return date.toLocaleDateString(undefined, options);
}

/**
 * Get query parameters from URL
 * @returns {Object} - Object containing query parameters
 */
function getQueryParams() {
    const params = {};
    const queryString = window.location.search.substring(1);
    const pairs = queryString.split('&');
    
    for (let i = 0; i < pairs.length; i++) {
        const pair = pairs[i].split('=');
        const key = decodeURIComponent(pair[0]);
        const value = pair.length > 1 ? decodeURIComponent(pair[1]) : null;
        
        if (key) {
            params[key] = value;
        }
    }
    
    return params;
}
