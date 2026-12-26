// Positions use the full graph's SVG viewBox. Always keep the menu as an alternative.
export function place(points, selected, related, width, font) {
  const priority=n=>n.id===selected?2:related.has(n.id)?1:0;
  const order=[...points].sort((a,b)=>priority(b)-priority(a)||b.z-a.z);
  const labels=new Map(), h=font*1.3;
  for(const p of order) {
    const w=width(p)+8, gap=p.r+(p.id===selected?10:4);
    const side=p.x>0?-gap-w:gap, other=p.x>0?gap:-gap-w;
    const positions=[[-w/2,-gap-h],[-w/2,gap],[side,-h/2],[other,-h/2],
      [side,-h-gap/2],[side,gap/2],[other,-h-gap/2],[other,gap/2]];
    for(const [dx,dy] of positions) {
      const x=p.x+dx,y=p.y+dy;
      if (x< -366 || x+w>366 || y< -282 || y+h>282) continue;
      if ([...labels.values()].some(b=>b.x < x+w+3 && b.x+b.w>x-3 && b.y<y+h+2 && b.y+b.h>y-2)) continue;
      if (points.some(q=>q!==p && q.x+q.r+4>x && q.x-q.r-4<x+w && q.y+q.r+4>y && q.y-q.r-4<y+h)) continue;
      labels.set(p.id,{x,y,w,h});
      break;
    }
  }
  return labels;
}
