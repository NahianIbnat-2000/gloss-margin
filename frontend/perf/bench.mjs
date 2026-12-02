import fs from 'fs';
import Graph from 'graphology';
import forceAtlas2 from 'graphology-layout-forceatlas2';
for (const k of [5, 10]) {
  const t0 = performance.now();
  const p = JSON.parse(fs.readFileSync(`graph_k${k}.json`));
  const g = new Graph({type: 'undirected'});
  p.nodes.forEach((n, i) => g.addNode(i, {x: Math.cos(i), y: Math.sin(i)}));
  p.edges.forEach(([a, b, w]) => g.addEdge(a, b, {weight: w}));
  const t1 = performance.now();
  forceAtlas2.assign(g, {iterations: 100, settings: {barnesHutOptimize: true, gravity: 1}});
  const t2 = performance.now();
  console.log(JSON.stringify({k, nodes: g.order, edges: g.size, build_ms: Math.round(t1 - t0), fa2_100_iter_ms: Math.round(t2 - t1)}));
}
