/**
 * Interactive Cloud Spanner Graph Visualizer (Canvas Force Simulation)
 */

class SpannerGraphVisualizer {
  constructor(canvasId) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) return;
    this.ctx = this.canvas.getContext('2d');
    this.nodes = [];
    this.edges = [];
    this.width = this.canvas.width = this.canvas.parentElement.clientWidth || 700;
    this.height = this.canvas.height = 480;
    this.draggedNode = null;
    this.hoveredNode = null;
    this.animId = null;

    this._initEvents();
  }

  setData(data) {
    this.nodes = (data.nodes || []).map((n, i) => ({
      ...n,
      x: this.width / 2 + (Math.random() - 0.5) * 200,
      y: this.height / 2 + (Math.random() - 0.5) * 200,
      vx: 0,
      vy: 0,
      radius: n.group === 'Patient' ? 24 : (n.group === 'Condition' ? 18 : 16)
    }));

    this.edges = (data.edges || []).map(e => ({
      ...e,
      source: this.nodes.find(n => n.id === e.from) || e.from,
      target: this.nodes.find(n => n.id === e.to) || e.to
    }));

    this.startSimulation();
  }

  _initEvents() {
    this.canvas.addEventListener('mousemove', (e) => {
      const rect = this.canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;

      if (this.draggedNode) {
        this.draggedNode.x = mx;
        this.draggedNode.y = my;
        return;
      }

      this.hoveredNode = this.nodes.find(n => {
        const dx = n.x - mx;
        const dy = n.y - my;
        return Math.sqrt(dx * dx + dy * dy) < n.radius;
      });

      this.canvas.style.cursor = this.hoveredNode ? 'pointer' : 'default';
    });

    this.canvas.addEventListener('mousedown', (e) => {
      if (this.hoveredNode) {
        this.draggedNode = this.hoveredNode;
      }
    });

    window.addEventListener('mouseup', () => {
      this.draggedNode = null;
    });

    window.addEventListener('resize', () => {
      if (this.canvas.parentElement) {
        this.width = this.canvas.width = this.canvas.parentElement.clientWidth;
        this.height = this.canvas.height = 480;
      }
    });
  }

  startSimulation() {
    if (this.animId) cancelAnimationFrame(this.animId);
    let ticks = 0;

    const step = () => {
      ticks++;
      // Simple force simulation
      for (let i = 0; i < this.nodes.length; i++) {
        const n1 = this.nodes[i];
        if (n1 === this.draggedNode) continue;

        // Center gravity
        n1.vx += (this.width / 2 - n1.x) * 0.001;
        n1.vy += (this.height / 2 - n1.y) * 0.001;

        // Repulsion between nodes
        for (let j = i + 1; j < this.nodes.length; j++) {
          const n2 = this.nodes[j];
          const dx = n2.x - n1.x;
          const dy = n2.y - n1.y;
          const dist = Math.sqrt(dx * dx + dy * dy) || 1;
          if (dist < 180) {
            const force = (180 - dist) / dist * 0.05;
            n1.vx -= dx * force;
            n1.vy -= dy * force;
            n2.vx += dx * force;
            n2.vy += dy * force;
          }
        }
      }

      // Spring force on edges
      for (const e of this.edges) {
        if (!e.source || !e.target || typeof e.source !== 'object') continue;
        const dx = e.target.x - e.source.x;
        const dy = e.target.y - e.source.y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const targetDist = 100;
        const force = (dist - targetDist) * 0.01;
        if (e.source !== this.draggedNode) {
          e.source.vx += (dx / dist) * force;
          e.source.vy += (dy / dist) * force;
        }
        if (e.target !== this.draggedNode) {
          e.target.vx -= (dx / dist) * force;
          e.target.vy -= (dy / dist) * force;
        }
      }

      // Update positions with damping
      for (const n of this.nodes) {
        if (n !== this.draggedNode) {
          n.vx *= 0.85;
          n.vy *= 0.85;
          n.x += n.vx;
          n.y += n.vy;

          // Boundary constraints
          n.x = Math.max(n.radius, Math.min(this.width - n.radius, n.x));
          n.y = Math.max(n.radius, Math.min(this.height - n.radius, n.y));
        }
      }

      this.render();
      this.animId = requestAnimationFrame(step);
    };

    step();
  }

  render() {
    this.ctx.clearRect(0, 0, this.width, this.height);

    // Draw Edges
    for (const e of this.edges) {
      if (!e.source || !e.target || typeof e.source !== 'object') continue;
      this.ctx.beginPath();
      this.ctx.strokeStyle = e.color || '#9aa0a6';
      this.ctx.lineWidth = e.label && e.label.includes('INTERACTS') ? 2.5 : 1.5;
      if (e.dashes) {
        this.ctx.setLineDash([5, 5]);
      } else {
        this.ctx.setLineDash([]);
      }
      this.ctx.moveTo(e.source.x, e.source.y);
      this.ctx.lineTo(e.target.x, e.target.y);
      this.ctx.stroke();
      this.ctx.setLineDash([]);

      // Edge label
      if (e.label) {
        const midX = (e.source.x + e.target.x) / 2;
        const midY = (e.source.y + e.target.y) / 2;
        this.ctx.font = '10px sans-serif';
        this.ctx.fillStyle = '#5f6368';
        this.ctx.fillText(e.label, midX - 20, midY - 4);
      }
    }

    // Draw Nodes
    for (const n of this.nodes) {
      this.ctx.beginPath();
      this.ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
      this.ctx.fillStyle = n.color || '#1a73e8';
      this.ctx.fill();
      this.ctx.lineWidth = n === this.hoveredNode ? 3 : 1;
      this.ctx.strokeStyle = n === this.hoveredNode ? '#202124' : '#ffffff';
      this.ctx.stroke();

      // Node label
      this.ctx.font = n.group === 'Patient' ? 'bold 11px sans-serif' : '10px sans-serif';
      this.ctx.fillStyle = '#202124';
      this.ctx.textAlign = 'center';
      const shortLabel = (n.label || '').length > 22 ? (n.label || '').slice(0, 20) + '...' : n.label;
      this.ctx.fillText(shortLabel, n.x, n.y + n.radius + 12);
    }

    // Tooltip for hovered node
    if (this.hoveredNode && this.hoveredNode.details) {
      this.ctx.font = '11px sans-serif';
      const text = `${this.hoveredNode.label} | ${this.hoveredNode.details}`;
      const textWidth = this.ctx.measureText(text).width;
      const tx = Math.min(Math.max(10, this.hoveredNode.x - textWidth / 2), this.width - textWidth - 20);
      const ty = Math.max(25, this.hoveredNode.y - this.hoveredNode.radius - 12);

      this.ctx.fillStyle = 'rgba(32, 33, 36, 0.9)';
      this.ctx.fillRect(tx - 6, ty - 14, textWidth + 12, 20);
      this.ctx.fillStyle = '#ffffff';
      this.ctx.textAlign = 'left';
      this.ctx.fillText(text, tx, ty);
    }
  }
}
