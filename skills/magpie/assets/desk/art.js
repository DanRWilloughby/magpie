"use strict";

// A contact print of the question, never a hint about the right shutter setting.
function grove(start,end,ground,scale=1) {
  return Array.from({length:Math.ceil((end-start)/11)},(_,i)=>{
    const x=start+i*11;
    const h=(27+24*(1+Math.cos(i*29.3))+10*Math.sin(i*5.9))*scale;
    const base=ground+10*Math.sin(i/4);
    return '<path transform="translate('+x+' '+base+') scale('+(h/80)+')" '+
      'fill="'+(i%3===0?"#123c3c":"#164642")+'" d="M0 -80 -9 -49 -5 -49 -14 -27 -8 -27 -19 -6 -2 -8 -2 20 2 20 2 -8 17 -6 8 -27 13 -27 5 -49 9 -49Z"/>';
  }).join("");
}

function contactPrint() {
  return `<div class="print" aria-hidden="true"><figure>
   <svg viewBox="0 0 560 434" xmlns="http://www.w3.org/2000/svg">
    <defs>
     <pattern id="evergreen" width="39" height="88" patternUnits="userSpaceOnUse" patternTransform="translate(0 1)">
      <path fill="#15504a" d="M9 0 1 38h4L0 65h7v23h4V62h8l-7-24h4zM26 23 20 52h4l-6 25h6v11h5V72h8l-7-20h4z"/>
     </pattern>
     <pattern id="bridge" width="108" height="92" patternUnits="userSpaceOnUse">
       <path d="M0 0 54 86 108 0M0 86V0H108V86Z" stroke="#142d31" stroke-width="7" fill="none"/>
     </pattern>
     <pattern id="windows" width="33" height="34" patternUnits="userSpaceOnUse">
       <rect x="2" y="1" width="27" height="18" rx="4" fill="#123436"/>
       <path d="M5 3h22v3H5z" fill="#83bbbd"/>
     </pattern>
     <filter id="paper"><feTurbulence type="fractalNoise" baseFrequency=".72" numOctaves="3" stitchTiles="stitch"/></filter>
    </defs>
    <path fill="#a2daec" d="M0 0h560v434H0z"/>
    <circle cx="397" cy="98" r="59" fill="#ffebaa"/>
    <path d="M0 144 75 99 101 114 166 44 237 121 269 102 373 185 491 91 560 143v230H0z" fill="#608a93"/>
    <path d="m91 123 75-79 67 73-46-27 4 17-32-31-29 35 5-22Z M449 125l42-34 38 28-20-6-9 5-10-10z" fill="#f7f4df"/>
    <path d="M0 131 115 162 223 148 343 194 443 151 494 155 560 113v188H0z" fill="#42766e"/>
    <path d="M0 200 99 179 303 202 449 174 560 151v145H0z" fill="#225245"/>
    ${grove(-5,572,240)}
    <path fill="#8bccd5" d="M0 276h560v158H0z"/>
    <path fill="#549daa" d="M0 306q100 54 170 26L75 315l131-10 58-10-171-19H0zm560 0-153 13 50 12-115 12 218 8z"/>
    <g transform="translate(0 282)"><path d="M0 0h560v91H0z" fill="url(#bridge)"/>
      <path d="M0 0h560M0 88h560" stroke="#122d2f" stroke-width="8"/>
      <path d="M56 90v75M488 90v72" stroke="#2c4241" stroke-width="30"/></g>
    <g fill="#14393c">
     <path d="M0 360 60 352l77 19 68 63H0ZM560 308l-63 34-28 42-85 50h176Z"/>
    </g>
    <g class="train">
     <path d="M-90 208h455c25 0 79 29 106 50l2 14H-90z" fill="#faf3d9"/>
     <path d="M-90 212h461q18 1 46 16H-90zM-90 244h539l22 14-11 10H-90z" fill="#e94825"/>
     <path d="M-90 270h534l26-8-7 14H-90zm486-45 24 3 23 14H410Z" fill="#112d31"/>
     <g transform="translate(0 225)">
      <path d="M0 0h102v20H0zM133 0h137v20H133z" fill="url(#windows)"/>
     </g>
     <g stroke="#142d31" fill="none" stroke-width="2"><path d="M115 210v60M282 210v60M304 268v-45h24v45"/></g>
     <path d="M309 229h14v15h-14z" fill="#112d31"/>
     <path d="M294 253h84" stroke="#fff2cd" stroke-width="2"/>
     <text x="340" y="243" fill="#142d31" font-family="Arial,sans-serif" font-size="19" font-weight="700" letter-spacing="2">217</text>
     <path d="M446 253h13l6 5h-13z" fill="#ffefae"/>
    </g>
    <path d="M0 280h560" stroke="#182b29" stroke-width="3"/>
    <path d="M500 0v282m0-261h-45m45 34-34-34M0 58l458-37L560 6" stroke="#2d4c49" stroke-width="2" fill="none"/>
    ${grove(-6,104,430,1.55)}${grove(450,576,441,1.84)}
    <path filter="url(#paper)" opacity=".14" d="M0 0h560v434H0z"/>
   </svg>
   <figcaption><span>NO. 217 &nbsp;/&nbsp; TRAIN STUDY</span><span>35 MM</span></figcaption>
   </figure><div class="tape"></div></div>`;
}
