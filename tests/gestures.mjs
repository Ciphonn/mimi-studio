export function wave(side=1,fold=false) {
  const xs = [0,-23,-43,-57,-67,-28,-36,-40,-44,0,0,0,0,20,26,30,33,39,49,55,60]
  const ys = [0,-20,-39,-61,-75,-77,-111,-133,-151,-84,-121,-145,-166,-78,-112,-134,-152,-71,-98,-116,-131]
  const hand = xs.map((x,i)=>({x:x*side,y:ys[i],z:0}))
  for (const base of fold ? [5,9,13,17] : []) {
    const p=hand[base]
    hand[base+1]={x:p.x,y:p.y-5,z:-29}
    hand[base+2]={x:p.x,y:p.y+18,z:-32}
    hand[base+3]={x:p.x,y:p.y+20,z:-13}
  }
  return {
    elbow:{x:side*205,y:142,z:-135},wrist:{x:side*139,y:-103,z:-170},
    hand,confidence:1,shrug:0,
  }
}
export function reach(side=1) {
  return {...wave(side),elbow:{x:side*220,y:-138,z:-13},wrist:{x:side*230,y:-410,z:-61}}
}
