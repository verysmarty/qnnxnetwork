/**
 * Qnnex Network Topology Visualization
 * Interactive visualization of the Qnnex protocol network
 */

document.addEventListener('DOMContentLoaded', () => {
  // Configuration
  const config = {
    nodeRadius: 30,
    linkDistance: 150,
    chargeStrength: -500,
    centerForce: 0.1,
    simulationAlpha: 0.1,
    messageSpeed: 2000, // ms for message to travel from source to target
    animationSpeed: 1,
    showLabels: true
  };

  // SVG setup
  const svg = d3.select('#topology-svg');
  const width = window.innerWidth;
  const height = window.innerHeight;
  svg.attr('width', width).attr('height', height);

  // Create tooltip
  const tooltip = d3.select('body').append('div')
    .attr('class', 'tooltip')
    .style('opacity', 0);

  // Initialize the visualization elements
  const linkGroup = svg.append('g').attr('class', 'links');
  const nodeGroup = svg.append('g').attr('class', 'nodes');
  const messageGroup = svg.append('g').attr('class', 'messages');
  const textGroup = svg.append('g').attr('class', 'texts');

  // Simulation setup
  const simulation = d3.forceSimulation()
    .force('link', d3.forceLink().id(d => d.id).distance(config.linkDistance))
    .force('charge', d3.forceManyBody().strength(config.chargeStrength))
    .force('center', d3.forceCenter(width / 2, height / 2).strength(config.centerForce))
    .force('collision', d3.forceCollide().radius(config.nodeRadius * 1.5))
    .alphaTarget(config.simulationAlpha);

  // Sample data for initial visualization
  let nodes = [
    { id: 'registry', name: 'Registry', type: 'registry', url: '/registry', active: true },
    { id: 'qap1', name: 'QAP 1', type: 'qap', url: '/qap', parent: 'registry', active: true },
    { id: 'qap2', name: 'QAP 2', type: 'qap', url: '/qap', parent: 'registry', active: true },
    { id: 'qpp1', name: 'QPP 1', type: 'qpp', url: '/qpp', parent: 'registry', active: true },
    { id: 'qpp2', name: 'QPP 2', type: 'qpp', url: '/qpp', parent: 'registry', active: true },
    { id: 'qpp3', name: 'QPP 3', type: 'qpp', url: '/qpp', parent: 'registry', active: true }
  ];

  let links = [
    { source: 'registry', target: 'qap1', value: 1 },
    { source: 'registry', target: 'qap2', value: 1 },
    { source: 'registry', target: 'qpp1', value: 1 },
    { source: 'registry', target: 'qpp2', value: 1 },
    { source: 'registry', target: 'qpp3', value: 1 },
    { source: 'qap1', target: 'qpp1', value: 1 },
    { source: 'qap1', target: 'qpp2', value: 1 },
    { source: 'qap2', target: 'qpp2', value: 1 },
    { source: 'qap2', target: 'qpp3', value: 1 }
  ];

  let messages = [];

  // Define color scheme
  const colorScheme = {
    registry: '#8e44ad', // Purple
    qap: '#27ae60',      // Green
    qpp: '#e74c3c',      // Red
    integration: '#3498db' // Blue
  };

  // Function to update the visualization
  function updateVisualization() {
    // Update links
    const link = linkGroup.selectAll('.link')
      .data(links, d => `${d.source.id || d.source}-${d.target.id || d.target}`);

    link.exit().remove();

    const linkEnter = link.enter()
      .append('line')
      .attr('class', d => d.type === 'integration' ? 'link integration-link' : 'link')
      .attr('stroke', d => {
        if (d.type === 'integration') return "rgba(52, 152, 219, 0.6)";
        return d.source === "registry" || d.target === "registry" ? "rgba(231, 76, 60, 0.6)" : "rgba(241, 196, 15, 0.6)";
      });

    // Update nodes
    const node = nodeGroup.selectAll('.node')
      .data(nodes, d => d.id);

    node.exit().remove();

    const nodeEnter = node.enter()
      .append('circle')
      .attr('class', d => `node node-${d.type}`)
      .attr('r', d => {
        if (d.type === 'registry') return config.nodeRadius;
        if (d.type === 'integration') return config.nodeRadius * 0.8; // Integration nodes are slightly smaller
        return config.nodeRadius * 0.6; // QAP and QPP are smaller
      })
      .attr('fill', d => colorScheme[d.type])
      .call(d3.drag()
        .on('start', dragstarted)
        .on('drag', dragged)
        .on('end', dragended))
      .on('mouseover', showNodeDetails)
      .on('mouseout', hideNodeDetails)
      .on('click', handleNodeClick);

    nodeEnter.append('title')
      .text(d => d.name);

    // Update node texts
    const text = textGroup.selectAll('.node-text')
      .data(nodes, d => d.id);

    text.exit().remove();

    const textEnter = text.enter()
      .append('text')
      .attr('class', 'node-text')
      .attr('dy', '.35em')
      .text(d => d.name)
      .style('display', config.showLabels ? 'block' : 'none');

    // Update messages
    const message = messageGroup.selectAll('.message')
      .data(messages, d => d.id);

    message.exit().remove();

    message.enter()
      .append('circle')
      .attr('class', 'message')
      .attr('r', 5);

    // Merge selections
    simulation.nodes(nodes)
      .on('tick', ticked);

    simulation.force('link')
      .links(links);

    // Reheat the simulation
    simulation.alpha(1).restart();
  }

  // Function to handle simulation ticks
  function ticked() {
    linkGroup.selectAll('.link')
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y);

    nodeGroup.selectAll('.node')
      .attr('cx', d => d.x)
      .attr('cy', d => d.y);

    textGroup.selectAll('.node-text')
      .attr('x', d => d.x)
      .attr('y', d => d.y + config.nodeRadius + 15);

    messageGroup.selectAll('.message')
      .attr('cx', d => {
        // Calculate position along the path
        const sourceNode = nodes.find(n => n.id === d.source);
        const targetNode = nodes.find(n => n.id === d.target);
        
        if (!sourceNode || !targetNode) return 0;
        
        const progress = Math.min((Date.now() - d.startTime) / (d.duration * (1/config.animationSpeed)), 1);
        return sourceNode.x + (targetNode.x - sourceNode.x) * progress;
      })
      .attr('cy', d => {
        // Calculate position along the path
        const sourceNode = nodes.find(n => n.id === d.source);
        const targetNode = nodes.find(n => n.id === d.target);
        
        if (!sourceNode || !targetNode) return 0;
        
        const progress = Math.min((Date.now() - d.startTime) / (d.duration * (1/config.animationSpeed)), 1);
        return sourceNode.y + (targetNode.y - sourceNode.y) * progress;
      });
  }

  // Drag functions
  function dragstarted(event, d) {
    if (!event.active) simulation.alphaTarget(0.3).restart();
    d.fx = d.x;
    d.fy = d.y;
  }

  function dragged(event, d) {
    d.fx = event.x;
    d.fy = event.y;
  }

  function dragended(event, d) {
    if (!event.active) simulation.alphaTarget(0);
    d.fx = null;
    d.fy = null;
  }

  // Node details functions
  function showNodeDetails(event, d) {
    d3.select(this).classed('glow', true);
    
    tooltip.transition()
      .duration(200)
      .style('display', 'block')
      .style('opacity', .9);
    
    // Show domain info for QAP and QPP nodes
    let tooltipContent = `
      <strong>${d.name}</strong><br/>
      Type: ${d.type.toUpperCase()}<br/>
      Status: ${d.active ? 'Active' : 'Inactive'}<br/>
      URL: ${d.url}
    `;
    
    // Add domain info if available
    if (d.domain) {
      tooltipContent += `<br/>Domain: ${d.domain}`;
    }
    
    // Add location info if available
    if (d.city && d.country) {
      tooltipContent += `<br/>Location: ${d.city}, ${d.country}`;
    }
    
    tooltip.html(tooltipContent)
      .style('left', (event.pageX + 10) + 'px')
      .style('top', (event.pageY - 28) + 'px');
  }

  function hideNodeDetails(event, d) {
    d3.select(this).classed('glow', false);
    
    tooltip.transition()
      .duration(500)
      .style('opacity', 0)
      .on('end', function() {
        tooltip.style('display', 'none');
      });
  }

  function handleNodeClick(event, d) {
    // Pulse animation for the clicked node
    const node = d3.select(this);
    node.classed('pulse', true);
    setTimeout(() => node.classed('pulse', false), 1500);
    
    // Show node details panel
    const detailsPanel = document.getElementById('node-details');
    if (detailsPanel) {
      detailsPanel.style.display = 'block';
      detailsPanel.querySelector('h4').textContent = d.name;
      detailsPanel.querySelector('.node-type').textContent = d.type.toUpperCase();
      detailsPanel.querySelector('.node-status').textContent = d.active ? 'Active' : 'Inactive';
      detailsPanel.querySelector('.node-url').textContent = d.url;
      
      // Domain information
      const domainInfo = detailsPanel.querySelector('.domain-info');
      if (d.domain) {
        domainInfo.style.display = 'block';
        detailsPanel.querySelector('.node-domain').textContent = d.domain;
      } else {
        domainInfo.style.display = 'none';
      }
      
      // Location information
      const locationInfo = detailsPanel.querySelector('.location-info');
      if (d.city && d.country) {
        locationInfo.style.display = 'block';
        detailsPanel.querySelector('.node-city').textContent = d.city || '';
        detailsPanel.querySelector('.node-country').textContent = d.country || '';
      } else {
        locationInfo.style.display = 'none';
      }
      
      // Connection information
      const connectionsInfo = detailsPanel.querySelector('.connections-info');
      if (d.type !== 'registry') {
        connectionsInfo.style.display = 'block';
        // Count connections for this node
        const connectionCount = links.filter(link => 
          link.source.id === d.id || 
          link.target.id === d.id || 
          link.source === d.id || 
          link.target === d.id
        ).length;
        detailsPanel.querySelector('.node-connections').textContent = connectionCount;
      } else {
        connectionsInfo.style.display = 'none';
      }
    }
  }

  // Function to create a message animation
  function createMessage(source, target, type) {
    const messageId = `msg-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    const message = {
      id: messageId,
      source: source,
      target: target,
      type: type,
      startTime: Date.now(),
      duration: config.messageSpeed
    };
    
    messages.push(message);
    
    // Update visualization to show new message
    updateVisualization();
    
    // Remove message after animation completes
    setTimeout(() => {
      messages = messages.filter(m => m.id !== messageId);
      updateVisualization();
    }, message.duration * (1/config.animationSpeed) + 100);
    
    return messageId;
  }

  // Function to simulate a search flow
  function simulateSearchFlow() {
    // Disable the button during animation
    document.getElementById('search-flow-btn').disabled = true;
    
    // QAP1 sends search request to Registry
    setTimeout(() => {
      createMessage('qap1', 'registry', 'search');
      highlightNode('qap1');
    }, 0);
    
    // Registry sends lookup response to QAP1
    setTimeout(() => {
      createMessage('registry', 'qap1', 'lookup_response');
      highlightNode('registry');
    }, config.messageSpeed * 1.2);
    
    // QAP1 sends search to QPP1 and QPP2
    setTimeout(() => {
      createMessage('qap1', 'qpp1', 'search');
      highlightNode('qap1');
    }, config.messageSpeed * 2.4);
    
    setTimeout(() => {
      createMessage('qap1', 'qpp2', 'search');
    }, config.messageSpeed * 2.6);
    
    // QPPs send on_search responses to QAP1
    setTimeout(() => {
      createMessage('qpp1', 'qap1', 'on_search');
      highlightNode('qpp1');
    }, config.messageSpeed * 3.8);
    
    setTimeout(() => {
      createMessage('qpp2', 'qap1', 'on_search');
      highlightNode('qpp2');
    }, config.messageSpeed * 4.0);
    
    // Re-enable the button after animation completes
    setTimeout(() => {
      document.getElementById('search-flow-btn').disabled = false;
    }, config.messageSpeed * 5);
  }

  // Function to simulate an order flow
  function simulateOrderFlow() {
    // Disable the button during animation
    document.getElementById('order-flow-btn').disabled = true;
    
    // QAP2 sends select request to QPP3
    setTimeout(() => {
      createMessage('qap2', 'qpp3', 'select');
      highlightNode('qap2');
    }, 0);
    
    // QPP3 sends on_select response to QAP2
    setTimeout(() => {
      createMessage('qpp3', 'qap2', 'on_select');
      highlightNode('qpp3');
    }, config.messageSpeed * 1.2);
    
    // QAP2 sends init request to QPP3
    setTimeout(() => {
      createMessage('qap2', 'qpp3', 'init');
      highlightNode('qap2');
    }, config.messageSpeed * 2.4);
    
    // QPP3a sends on_init response to QAP2
    setTimeout(() => {
      createMessage('qpp3', 'qap2', 'on_init');
      highlightNode('qpp3');
    }, config.messageSpeed * 3.6);
    
    // QAP2 sends confirm request to QPP3
    setTimeout(() => {
      createMessage('qap2', 'qpp3', 'confirm');
      highlightNode('qap2');
    }, config.messageSpeed * 4.8);
    
    // QPP3 sends on_confirm response to QAP2
    setTimeout(() => {
      createMessage('qpp3', 'qap2', 'on_confirm');
      highlightNode('qpp3');
    }, config.messageSpeed * 6.0);
    
    // Re-enable the button after animation completes
    setTimeout(() => {
      document.getElementById('order-flow-btn').disabled = false;
    }, config.messageSpeed * 7);
  }

  // Function to add a new QPP node
  function addQppNode() {
    const newId = `qpp${nodes.filter(n => n.type === 'qpp').length + 1}`;
    nodes.push({
      id: newId,
      name: `QPP ${nodes.filter(n => n.type === 'qpp').length + 1}`,
      type: 'qpp',
      url: '/qpp',
      parent: 'registry',
      active: true
    });
    
    // Connect to registry
    links.push({
      source: 'registry',
      target: newId,
      value: 1
    });
    
    // Connect to a random QAP
    const qaps = nodes.filter(n => n.type === 'qap');
    if (qaps.length > 0) {
      const randomQap = qaps[Math.floor(Math.random() * qaps.length)];
      links.push({
        source: randomQap.id,
        target: newId,
        value: 1
      });
    }
    
    // Animate registration
    createMessage('registry', newId, 'subscribe');
    
    updateVisualization();
  }

  // Function to add a new QAP node
  function addQapNode() {
    const newId = `qap${nodes.filter(n => n.type === 'qap').length + 1}`;
    nodes.push({
      id: newId,
      name: `QAP ${nodes.filter(n => n.type === 'qap').length + 1}`,
      type: 'qap',
      url: '/qap',
      parent: 'registry',
      active: true
    });
    
    // Connect to registry
    links.push({
      source: 'registry',
      target: newId,
      value: 1
    });
    
    // Connect to some random QPPs
    const qpps = nodes.filter(n => n.type === 'qpp');
    if (qpps.length > 0) {
      const numConnections = Math.min(Math.floor(Math.random() * 3) + 1, qpps.length);
      const shuffled = [...qpps].sort(() => 0.5 - Math.random());
      
      for (let i = 0; i < numConnections; i++) {
        links.push({
          source: newId,
          target: shuffled[i].id,
          value: 1
        });
      }
    }
    
    // Animate registration
    createMessage('registry', newId, 'subscribe');
    
    updateVisualization();
  }

  // Function to highlight a node temporarily
  function highlightNode(nodeId) {
    const node = nodeGroup.select(`.node[id="${nodeId}"]`);
    node.classed('pulse', true);
    setTimeout(() => node.classed('pulse', false), 1500);
  }

  // Function to update visualization settings
  function updateSettings() {
    // Update link distance
    config.linkDistance = parseInt(document.getElementById('link-distance').value);
    simulation.force('link').distance(config.linkDistance);
    
    // Update charge strength
    config.chargeStrength = parseInt(document.getElementById('charge-strength').value);
    simulation.force('charge').strength(config.chargeStrength);
    
    // Update animation speed
    config.animationSpeed = parseFloat(document.getElementById('animation-speed').value);
    
    // Update labels visibility
    config.showLabels = document.getElementById('show-labels').checked;
    textGroup.selectAll('.node-text').style('display', config.showLabels ? 'block' : 'none');
    
    // Restart simulation
    simulation.alpha(1).restart();
  }

  // Event listeners for control panel
  document.getElementById('search-flow-btn').addEventListener('click', simulateSearchFlow);
  document.getElementById('order-flow-btn').addEventListener('click', simulateOrderFlow);
  document.getElementById('add-qpp-btn').addEventListener('click', addQppNode);
  document.getElementById('add-qap-btn').addEventListener('click', addQapNode);
  document.getElementById('update-settings-btn').addEventListener('click', updateSettings);
  document.getElementById('reset-view-btn').addEventListener('click', () => {
    nodes.forEach(node => {
      node.x = width / 2 + (Math.random() - 0.5) * 100;
      node.y = height / 2 + (Math.random() - 0.5) * 100;
      node.fx = null;
      node.fy = null;
    });
    simulation.alpha(1).restart();
  });
  
  // Add resize handler
  window.addEventListener('resize', () => {
    const width = window.innerWidth;
    const height = window.innerHeight;
    svg.attr('width', width).attr('height', height);
    simulation.force('center', d3.forceCenter(width / 2, height / 2));
    simulation.alpha(1).restart();
  });
  
  // Integration services functionality
  document.getElementById('apply-integrations')?.addEventListener('click', () => {
    const biToolsEnabled = document.getElementById('bi-tools')?.checked;
    const mlServicesEnabled = document.getElementById('ml-services')?.checked;
    const nlpLayerEnabled = document.getElementById('nlp-layer')?.checked;
    const blockchainEnabled = document.getElementById('blockchain')?.checked;
    
    // Remove any existing integration nodes/links
    nodes = nodes.filter(node => node.type !== 'integration');
    links = links.filter(link => link.type !== 'integration');
    
    const integrationServices = [];
    
    // Add selected integration services
    if (biToolsEnabled) {
      integrationServices.push({
        id: 'bi-service',
        name: 'BI Analytics',
        type: 'integration',
        url: '/integration/bi',
        domain: 'all',
        active: true
      });
    }
    
    if (mlServicesEnabled) {
      integrationServices.push({
        id: 'ml-service',
        name: 'ML Platform',
        type: 'integration',
        url: '/integration/ml',
        domain: 'all',
        active: true
      });
    }
    
    if (nlpLayerEnabled) {
      integrationServices.push({
        id: 'nlp-service',
        name: 'NLP Engine',
        type: 'integration',
        url: '/integration/nlp',
        domain: 'all',
        active: true
      });
    }
    
    if (blockchainEnabled) {
      integrationServices.push({
        id: 'blockchain-service',
        name: 'Smart Contracts',
        type: 'integration',
        url: '/integration/blockchain',
        domain: 'all',
        active: true
      });
    }
    
    // Add integration nodes
    nodes = [...nodes, ...integrationServices];
    
    // Connect integration services to registry
    integrationServices.forEach(service => {
      links.push({
        source: 'registry',
        target: service.id,
        value: 1,
        type: 'integration'
      });
      
      // Connect to other nodes based on service type
      if (service.id === 'bi-service') {
        // BI tools connect to all QPPs
        nodes.filter(n => n.type === 'qpp').forEach(qpp => {
          links.push({
            source: service.id,
            target: qpp.id,
            value: 1,
            type: 'integration'
          });
        });
      }
      
      if (service.id === 'ml-service') {
        // ML services connect to QAPs
        nodes.filter(n => n.type === 'qap').forEach(qap => {
          links.push({
            source: service.id,
            target: qap.id,
            value: 1,
            type: 'integration'
          });
        });
      }
      
      if (service.id === 'nlp-service') {
        // NLP connects to QAPs
        nodes.filter(n => n.type === 'qap').slice(0, 2).forEach(qap => {
          links.push({
            source: service.id,
            target: qap.id,
            value: 1,
            type: 'integration'
          });
        });
      }
      
      if (service.id === 'blockchain-service') {
        // Blockchain connects to everything
        [...nodes.filter(n => n.type === 'qap'), ...nodes.filter(n => n.type === 'qpp')]
          .forEach(node => {
            links.push({
              source: service.id,
              target: node.id,
              value: 1,
              type: 'integration'
            });
          });
      }
    });
    
    // Update visualization
    updateVisualization();
  });

  // Domain filtering function - make it available globally
  window.applyDomainFilter = function(domains) {
    // Original nodes/links before filtering
    const originalNodes = [...nodes];
    const originalLinks = [...links];
    
    // If all domains are selected, show all nodes
    if (domains.retail && domains.mobility && domains.food) {
      updateVisualization();
      return;
    }
    
    // Filter nodes based on domains
    const filteredNodes = originalNodes.filter(node => {
      // Always keep the registry
      if (node.type === 'registry') return true;
      
      // Filter QAPs and QPPs by domain
      const domain = node.domain?.toLowerCase();
      if (!domain) return true; // Keep nodes without domain info
      
      return (domain === 'retail' && domains.retail) || 
             (domain === 'mobility' && domains.mobility) || 
             (domain === 'food' && domains.food);
    });
    
    // Get IDs of filtered nodes
    const filteredNodeIds = filteredNodes.map(node => node.id);
    
    // Filter links - only keep links between filtered nodes
    const filteredLinks = originalLinks.filter(link => {
      const sourceId = typeof link.source === 'object' ? link.source.id : link.source;
      const targetId = typeof link.target === 'object' ? link.target.id : link.target;
      return filteredNodeIds.includes(sourceId) && filteredNodeIds.includes(targetId);
    });
    
    // Update visualization with filtered data
    nodes = filteredNodes;
    links = filteredLinks;
    updateVisualization();
  };
  
  // Load network data from the server
  function loadNetworkData() {
    fetch('/api/network/topology')
      .then(response => response.json())
      .then(data => {
        // Update nodes and links with real data if available
        if (data.nodes && data.nodes.length > 0) {
          nodes = data.nodes;
        }
        if (data.links && data.links.length > 0) {
          links = data.links;
        }
        updateVisualization();
      })
      .catch(error => {
        console.error('Error loading network data:', error);
        // If error, use sample data
        updateVisualization();
      });
  }

  // Initial setup
  // Load real data from the API
  loadNetworkData();
  
  // Check if we need to activate specific integrations from session storage
  const integrationToActivate = sessionStorage.getItem('activate_integration');
  if (integrationToActivate) {
    // Clear the session storage flag
    sessionStorage.removeItem('activate_integration');
    
    // Wait a bit for the visualization to load first
    setTimeout(() => {
      // Check the appropriate integration checkbox
      if (integrationToActivate === 'bi') {
        document.getElementById('bi-tools').checked = true;
      } else if (integrationToActivate === 'ml') {
        document.getElementById('ml-services').checked = true;
      } else if (integrationToActivate === 'nlp') {
        document.getElementById('nlp-layer').checked = true;
      } else if (integrationToActivate === 'blockchain') {
        document.getElementById('blockchain').checked = true;
      }
      
      // Trigger the apply integrations button
      document.getElementById('apply-integrations').click();
    }, 1000);
  }
});