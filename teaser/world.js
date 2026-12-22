"use strict";

/* Two places seen through one camera. Original artwork. Canvas coordinates are
   physical drawing units. All distant layers are painted once per scene size. */
const World = (() => {
 const tau = 2*Math.PI, {sin,cos,min,max,abs,PI}=Math;
 const bounded=(x,a,b)=>min(b,max(a,x));
 const mix=(a,b,t)=>a+(b-a)*t;
 function sheet(w,h) {
   const c=document.createElement("canvas");
   c.width=Math.ceil(w); c.height=Math.ceil(h);
   return c;
 }
 function generator(n){
   return ()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n/4294967296};
 }
 function fill(c,color,x,y,w,h){c.fillStyle=color;c.fillRect(x,y,w,h)}
 function disc(c,color,x,y,r){
   c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,tau);c.fill();
 }
 function stroke(c,color,w,x,y,x2,y2){
   c.strokeStyle=color;c.lineWidth=w;c.beginPath();c.moveTo(x,y);c.lineTo(x2,y2);c.stroke();
 }
 function gradient(c,x,y,x2,y2,stops){
   const g=c.createLinearGradient(x,y,x2,y2);
   stops.forEach(([n,s])=>g.addColorStop(n,s));return g;
 }
 function shape(c,color,d){
   c.fillStyle=color;c.fill(new Path2D(d));
 }
 function path(c,color,points) {
   c.beginPath(); c.moveTo(...points[0]);
   for(let i=1;i<points.length;i++) {
     const a=points[i];
     if(a.length===2)c.lineTo(...a);
     else if(a.length===4)c.quadraticCurveTo(...a);
     else c.bezierCurveTo(...a);
   }
   c.closePath(); c.fillStyle=color;c.fill();
 }
 function grain(){
   const tile=sheet(230,230);
   const ctx=tile.getContext("2d");
   const im=ctx.createImageData(230,230),random=generator(4815);
   for(let i=0;i<im.data.length;i+=4) {
     const v=random()>.5?255:11;
     im.data[i]=v;im.data[i+1]=v;im.data[i+2]=v-2;im.data[i+3]=Math.floor(random()*20);
   }
   ctx.putImageData(im,0,0);
   return tile;
 }
 const texture=grain();
 function dust(c,w,h,alpha=1){
   c.save();c.globalAlpha=alpha;c.fillStyle=c.createPattern(texture,"repeat");c.fillRect(0,0,w,h);c.restore();
 }
 function twig(c,x,y,h,color,widen=1,seed=17) {
   const rand=generator(seed);
   const edge=[];
   const w=h*(.1+rand()*.09)*widen;
   const count=Math.round(7+min(19,h*.07));
   for(let i=0;i<=count;i++) {
     const d=i/count;
     edge.push([Math.pow(d,.76)*w*(.77+rand()*.35),d*h*(.75+rand()*.18)]);
   }
   edge.sort((a,b)=>a[1]-b[1]);
   c.save();c.translate(x,y-h);c.rotate((rand()-.5)*.054);
   fill(c,color,-w*.064,h*.2,w*.128,h*.85);
   for(const dir of [1,-1]){
     c.beginPath();c.moveTo(0,0);
     for(const [a,b] of edge){
       const off=(rand()-.5)*h*.024;
       c.lineTo(dir*a*.40,b-w*.55+off);
       c.lineTo(dir*a*.77,b-w*.19+off);
       c.lineTo(dir*a*.63,b-w*.2+off);
       c.lineTo(dir*a,b+off);
       c.lineTo(dir*a*(rand()*.34+.26),b-w*.14+off);
     }
     c.lineTo(0,h*.83);c.fillStyle=color;c.fill();
   }
   c.restore();
 }
 function wisps(c,w,h,seed,cover) {
   const rand=generator(seed);
   c.save();c.globalAlpha=.42;
   for(let i=0;i<11;i++){
     const x=rand()*w, y=h*((cover?.46:.27)+rand()*.41);
     if(cover && x<w*.43 && y<h*.77) continue;
     const size=w*.08+rand()*w*.17;
     for(let j=0;j<5;j++) {
       const left=x+rand()*size*.4, top=y+rand()*12;
       const a=size*(.18+rand()*.6);
       path(c,"#fff9df",[[left-a,top],[left-a*.36,top-1,left,top-7,left+a,top],[left,top+1]]);
     }
   }
   c.restore();
 }
 function ridges(c,w,h,cover,portrait) {
   const rand=generator(61);
   const base = cover ? portrait?.82:.8 : .71;
   const zones = [
    {points: [[-.2,.01],[.03,-.025],[.128,.012],[.204,-.01],[.30,.03],[.424,-.03],[.485,.012],[.57,-.063],[.623,-.04],[.73,-.17],[.775,-.145],[.802,-.177],[.85,-.116],[.95,-.255],[1.07,-.122]],
     light:"#79b1bb", shade:"#6399ab"},
    {points: [[-.1,-.046],[.04,.036],[.18,.058],[.25,.022],[.288,.079],[.436,.024],[.463,.01],[.5,.042],[.585,-.067],[.645,.012],[.723,-.042],[.798,.011],[.865,-.018],[.966,-.146],[1.05,-.108]],
     light:"#4d8e9a",shade:"#357c89"},
    {points:[[-.1,.007],[.033,.09],[.14,.13],[.27,.085],[.311,.092],[.41,.062],[.49,.12],[.619,.015],[.678,.033],[.78,.115],[.886,.042],[.967,-.032],[1.04,-.06]],light:"#2f6e75",shade:"#26636d"}
   ];
   zones.forEach((zone,z)=>{
     const pts=zone.points.map(([a,b])=>[w*a,h*(base+b*(portrait?.75:cover?1:1.23))]);
     const outline=[];
     for(let n=1;n<pts.length;n++){
       const [a,b]=pts[n-1],[u,v]=pts[n];
       const count=Math.ceil((u-a)/4);
       for(let i=0;i<count;i++){
         const t=i/count;
         outline.push([mix(a,u,t),mix(b,v,t)+(rand()-.5)*(z===0?3:5)+sin(t*15)*min(w,h)*.0023]);
       }
     }
     path(c,zone.light,[...outline,[w,h],[0,h]]);
     for(let n=1;n<pts.length-1;n++){
       const [x,y]=pts[n],[x2,y2]=pts[n+1];
       if(pts[n-1][1]>y && y2>y) {
         const r=min(h*.16,(x2-x)*.64);
         path(c,zone.shade,[[x,y],[x2,y2],[x2+w*.06,y2+r],[x+r*.67,y+r*.84],[x+r*.32,y+r*.39],[x+r*.29,y+r*.48],[x+r*.1,y+r*.24]]);
         if(z===0 && y<base*h-h*.08) {
           const left=min((x-pts[n-1][0]),(x2-x))*.56;
           const down=min((pts[n-1][1]-y),(y2-y))*.6;
           path(c,"#f7f4e3",[[x,y-1],[x+(x2-x)*.48,mix(y,y2,.48)],[x+left*.54,y+down*.8],[x+left*.3,y+down*.26],
             [x+left*.41,y+down*.9],[x+left*.1,y+down*.39],[x+left*.2,y+down*1.2],[x-left*.13,y+down*.58],
             [x-left*.41,y+down*1.26],[x-left*.32,y+down*.6],[x-left*.82,y+down*.96],[mix(x,pts[n-1][0],.45),mix(y,pts[n-1][1],.45)]]);
         }
       }
     }
   });
 }
 function valley(width,height,kind,small) {
   const layer=sheet(width,height);const c=layer.getContext("2d");
   const cover=kind==="cover",train=kind==="train",portrait=small || width<height*.97;
   const w=width,h=height;
   const sky=gradient(c,0,0,0,h,[[0,train?"#7bb7cd":"#8cc8e8"],[.42,train?"#e3e7cc":"#b8e3f1"],
     [.79,train?"#ffe1ae":"#f2eee0"],[1,"#efc08e"]]);
   fill(c,sky,0,0,w,h);
   const sunX=cover?(portrait?.68:.78):.755;
   const sunY=cover?(portrait?.563:.39):train?.32:.365;
   const r=min(w,h)*(cover?(portrait?.2:.174):.208);
   disc(c,train?"#ffebaf":"#fff3cc",w*sunX,h*sunY,r);
   wisps(c,w,h,477,cover);
   ridges(c,w,h,cover,portrait);
   return layer;
 }
 function forest(w,h,kind,layer) {
   const canvas=sheet(w,h), c=canvas.getContext("2d");
   const r=generator(397+layer);
   const train=kind==="train",cover=kind==="cover",portrait=w/h<.97;
   const base=cover?.86:train?.53:.775;
   const sea = cover ? "#3b8793":"#458d97";
   const crest = u => {
     const y=base+(cover||!train?.05:0)+.028*sin(4*PI*u-.3)+.019*cos(6*PI*u-.1)+.007*sin(17*PI*u);
     return (y-(layer===0?.053:.0))*h;
   };
   if (layer===0) {
     fill(c,sea,0,h*(base+.01),w,h);
     for(let i=0;i<190;i++){
       const x=r()*w,y=base*h+r()*(1-base)*h;
       stroke(c,i%4?"#a7ded84f":"#fffbd18a",.6+r()*2,x,y,x+r()*w*.04,y);
     }
   }
   const shadow=layer===0?"#27656b":"#174e50";
   if(train) {
     const lower=layer===0?.905:1;
     path(c,shadow,[[0,h*lower],[0,h*base],[w,h*base],[w,h*lower]]);
   }
   const step=max(2,w/(layer?250:400));
   for(let x=0;x<w;x+=step*(.78+r()*.69)){
     const p=x/w;
     const center=.5+.5*cos((p+.14)*tau);
     const ht=train?(.068+r()*.23+.11*center)*h:(.008+r()*.055)*(portrait?.65:1)*h;
     const y=train?h*(base+.04):crest(p);
     const col=layer===0?r()>.42?"#28636a":"#2b6c6e":r()>.29?"#174e50":"#134346";
     if(train || layer===0 || p<.26 || p>.72) {
       twig(c,x,y,ht,col,1.1,Math.floor(1000*r()));
       if(!train) fill(c,shadow,x,y-6,step*1.55,h*.023);
     }
   }
   if(cover) {
     const left = layer?.33:.06;
     const right=layer?.80:.87;
     path(c,shadow,[[0,h*(base+.02)],[left*w,h],[0,h]]);
     path(c,shadow,[[right*w,h],[w,h*(base-.01)],[w,h]]);
   }
   return canvas;
 }

 /* The near and far wings have separate projected spans. The wrist follows
    the elbow and the outermost feathers trail it through each downstroke. */
 function wing(c,t,near) {
   const flap=cos(t), bend=cos(t-.48), tip=cos(t-.81);
   const arm=near?flap*.88+.18:flap*.63+.21;
   const wrist=near?bend*.865+.157:bend*.64+.10;
   const hand=near?tip*.875+.12:tip*.64+.045;
   const sweep=near?.08:.65;
   const view=(a,b)=>{
     const p=min(b,62), q=bounded(b-62,0,65),r=max(b-127,0);
     const down=1-wrist;
     return [-18 + a + b*sweep + down*q*.09 + r*(.13+down*.18) + sin(t-.3)*b*.052,
       -10 - (p*arm + q*wrist + r*hand)*(near?1:.93) + a*(near?.075:.18) + max(a-30,0)*down*.095];
   };
   function plume(color,sequence){
     const projected=sequence.map(part=>{
       const coord=[];
       for(let j=0;j<part.length;j+=2)coord.push(...view(part[j],part[j+1]));
       return coord;
     });
     path(c,color,projected);
   }
   const dark=near?"#101e27":"#1b333e";
   // The fan is anchored at the wrist. Feather widths vary along its edge.
   const outer=[[-13,213],[-4,234],[10,243],[27,245],[45,237],[63,226],[81,211],[96,197],[108,180],[119,163],[125,147]];
   for(let i=outer.length-1;i>=0;i--){
     const [x,b]=outer[i], a=-13+i*2.4, w=11+i*.65;
     const mid=a+(x-a)*.54;
     const shade = near ? ["#101c26","#0e2028","#132832"][i%3] : ["#152c36","#18333e","#1c3741"][i%3];
     plume(shade,[[a-7,106],[a-11,132,mid-w,b-41,x,b],[x+6,b+2,x+w*.78,b-14,x+w*.55,b-21],
       [mid+w*.5,b-59,a+25,117,a+19,90]]);
     plume(near?"#314755":"#38505b",[[a+6,112],[mid-1,(b+112)/2,x+1,b-5],[mid+1,(b+106)/2,a+8,112]]);
     if(i>=1 && i<=8) {
       const ratio=.47+.065*sin(i*.72);
       const px=a+(x-a)*ratio,py=112+(b-112)*ratio;
       plume(near?"#e8eee5":"#b9d1d1",[[a-5,111],[a-7,135,px-6,py-5,px,py+8-i*.6],
         [px+5,py+3,px+7,py-3],[a+15,119,a+12,96]]);
     }
   }
   // Broad secondary feathers return to the body.
   for(let i=0;i<10;i++){
     const f=i/9, a=6+42*f, b=111-88*f;
     const x=125-7*f-14*f*f, y=143-132*f;
     plume(i%3===0?dark:(near?"#193843":"#17313d"),
       [[a,b+5],[a+44,b+22,x-12,y+15,x,y],[x+2,y-8,x-8,y-13,x-15,y-17],
        [x-41,y-17,a+13,b-32,a,b-29]]);
     plume(near?"#286170":"#2e4853",[[a,b],[x-48,y+1,x-3,y-2],[x-34,y-1,a+6,b-6]]);
   }
   plume(dark,[[-17,-5],[-46,23,-37,49,-28,79],[-19,99,-23,111,-21,133],
     [-.1,128,42,126,97,116],[104,94,113,69,110,32],[85,15,58,4,8,-9]]);
   plume(near?"#075568":"#24505d",
     [[-21,126],[6,122,64,132,104,112],[78,110,58,94,49,76],[34,50,10,33,-7,15],
      [-35,53,-22,86,-21,126]]);
   plume(near?"#188090":"#426975",
     [[-15,114],[8,119,51,111,91,108],[53,100,33,83,13,65],[-3,53,-30,66,-15,114]]);
   for(let i=0;i<6;i++){
     const b=111-i*9,a=7+i*5;
     plume(near?"#0d3749":"#214350",[[a,b],[a+10,b-6,37+i*10,b-4,65+i*7,b-7],[37+i*10,b-4,a+6,b-13,a,b-13]]);
   }
   plume(near?"#122b34":"#112934",
     [[-20,119],[-18,109,-7,78,-17,56],[-1,34,24,14,47,2],
       [13,-4,-16,-8,-29,6],[-47,28,-31,63,-30,77],[-26,95,-25,109,-20,119]]);
   if(near) {
     plume("#448c92",[[-12,104],[-4,87,-22,66,-24,57],[-18,81,-14,97,-12,104]]);
     plume("#f7f6e8",[[-28,4],[-42,24,-27,53,-12,61],[8,72,43,60,74,28],
       [47,24,13,15,-7,2],[-18,-1,-26,0,-28,4]]);
     plume("#d6e4da",[[-24,8],[-18,23,20,18,65,29],[24,14,-2,3,-24,8]]);
     plume("#fef8e8",[[-29,11],[-23,29,-28,39,-3,57],[-23,29,-7,21,-5,14]]);
   }
 }
 function magpie(c,x,y,k,t,angle=0) {
   c.save();c.translate(x,y+sin(t-.6)*4*k);c.rotate(angle+sin(t+.25)*.028);c.scale(k,k);
   // Graduated tail, iridescent centre feathers and a shallow twist.
   c.save();c.translate(63,0);c.rotate(.06+.035*sin(t-.84));
   shape(c,"#14252f","M-7 4 Q80 12 190 45Q192 52 174 53Q136 55 32 34L-8 25Z");
   shape(c,"#122a32","M0 3 Q100 17 214 61Q209 71 186 66Q77 48 16 28Z");
   shape(c,"#183941","M7 7 Q108 16 228 53Q233 62 214 63Q97 42 4 18Z");
   shape(c,"#117382","M3 2 Q153 18 238 46 Q231 58 213 54L39 21Z");
   shape(c,"#0e252e","M14 5Q173 18 245 42Q243 48 225 49L66 24Z");
   shape(c,"#21969a","M26 10 Q107 23 210 46 Q158 31 66 17Z");
   shape(c,"#080f19","M-8 13 Q126 39 242 64 Q238 69 218 70Q116 54 -8 21Z");
   c.restore();
   wing(c,t,false);
   // Tucked feet, with the ankle and claw behind the belly.
   shape(c,"#14232c","M34 29 51 46Q61 42 83 43L91 48 88 48 81 46 70 49 82 52 84 56 80 55 63 51 47 50 28 33Z");
   const body=gradient(c,-18,-33,36,36,[[0,"#0e1d29"],[.45,"#0b222d"],[1,"#132834"]]);
   shape(c,body,"M-84-38C-48-36-29-40-11-35Q37-31 70-8L120 12 113 17 128 24 107 23 118 30Q67 25 35 38Q4 52-41 33C-66 23-81 6-84-38Z");
   const white=gradient(c,0,4,0,53,[[0,"#fffbeb"],[.7,"#f7eee0"],[1,"#b7cdcc"]]);
   shape(c,white,"M-49 1Q-36 32-18 37C12 48 32 42 48 36L79 34 70 30 85 29 75 24 92 28 71 12Q-5 -29-49 1Z");
   shape(c,"#e8e4d5","M28 26Q41 38 51 37L43 33 72 35 61 28 46 23Z");
   c.save();c.translate(-61,-20);c.rotate(.034*sin(t*.37-.2));c.translate(61,20);
   shape(c,"#0b1c27","M-110-21Q-110-42-91-51C-74-59-49-52-35-38Q-22-33 -9-25L-9 0 -21-4 -16 11 -26 7 -19 18 -29 15 -24 24 -37 16 -33 23C-48 22-71 11-78 1Q-90-11 -110-15Z");
   shape(c,"#193744","M-107-33Q-100-51-79-53C-63-53-48-48-43-43Q-67-49-74-43Q-90-48-107-33Z");
   shape(c,"#10303a","M-75-6Q-51-2-37 14L-46 4 -17 10 -25-4Q-42-17-75-6Z");
   shape(c,"#101d24","M-147-17Q-140-23-110-34L-99-29-101-18-116-16Z");
   shape(c,"#34505b","M-145-18Q-127-29-108-32L-102-26-114-26Z");
   shape(c,"#050e16","M-143-17 -102-25 -108-16Z");
   disc(c,"#749294",-89,-32,6.25);disc(c,"#071115",-89,-32,5.5);
   disc(c,"#f9f6e2",-90,-34,1.9);disc(c,"#3e7982",-86,-30,1);
   stroke(c,"#38505c",1.5,-74,-25,-62,-24);
   c.restore();
   wing(c,t,true);
   shape(c,"#0f212c","M-46-21Q-37-8-5-3L15 3Q-14 5-37 0Z");
   shape(c,"#072030","M33-5Q87 0 135 23L120 22 139 29Q91 24 58 15Z");
   shape(c,"#225666","M9-4Q51 0 112 21Q34 5 9-4Z");
   c.restore();
 }

 function bridge(c,w,y,k,detail=false) {
   c.save();c.translate(0,y);c.scale(k,k);
   const n=Math.ceil(w/k/154)+1;
   for(let i=-1;i<n;i++){
     const x=i*154;
     if(i%2===0){
       path(c,"#183339",[[x-13,4],[x+16,4],[x+35,248],[x-26,248]]);
       path(c,"#305660",[[x+4,8],[x+17,8],[x+34,229],[x+9,229]]);
       fill(c,"#0e272f",x-24,11,52,20);
     }
     stroke(c,"#102d36",9,x,16,x+76,100);
     stroke(c,"#244549",9,x+76,100,x+154,16);
     stroke(c,"#14343c",5,x,14,x,105);
     if(detail) {
       stroke(c,"#29474b",4,x,100,x+76,16);
       stroke(c,"#29474b",4,x+76,16,x+154,100);
       for(let j=0;j<9;j++) fill(c,"#4c5754",x+j*18,-6,10,7);
       for(let j=0;j<3;j++) disc(c,"#819794",x+12+j*21,15,2);
     }
   }
   fill(c,"#122b30",0,-3,w/k,21);
   fill(c,"#35605c",0,6,w/k,4);fill(c,"#112a30",0,97,w/k,10);
   fill(c,"#ddd5b2",0,-5,w/k,3);c.restore();
 }
 function trainArt() {
   const canvas=sheet(1792,218), c=canvas.getContext("2d");
   c.translate(1662,180);
   // The cab and carriages are built behind a single moving front axle.
   for(let i=0;i<4;i++){
     c.save();c.translate(-445*i,0);
     for(const x of [-407,-372,-127,-89]){
       disc(c,"#0c2429",x,-19,16);
       disc(c,"#40545b",x,-19,9);
       disc(c,"#122730",x,-19,5);
     }
     fill(c,"#28363a",-452,-115,30,81);
     for(let j=0;j<5;j++)fill(c,"#132329",-449+j*4,-114,2,80);
     fill(c,"#112930",-434,-43,375,22);
     fill(c,"#223235",-349,-31,83,17);
     fill(c,"#111f27",-265,-31,68,21);
     const cab="M-435-34V-129Q-432-138-423-138H-128Q-59-138-16-106L58-51Q69-43 56-36L31-25H-430Z";
     const trailer="M-435-34V-129Q-432-138-423-138H-13Q-4-138-4-129V-34Z";
     const profile=i?trailer:cab;
     shape(c,gradient(c,0,-139,0,-23,[[0,"#e8ddc5"],[.08,"#fff5d9"],[.5,"#fbefd2"],[1,"#b5a78c"]]),profile);
     c.save();c.clip(new Path2D(profile));
     fill(c,"#e94a22",-436,-127,497,20);
     fill(c,"#db351b",-436,-77,510,32);
     fill(c,"#a8291b",-436,-49,516,7);
     fill(c,"#112d33",-436,-34,503,20);
     fill(c,"#ffd59d",-432,-125,412,2);
     if(!i) {
       shape(c,"#153640","M-41-109H-12L33-75H-7Q-24-83-41-109Z");
       shape(c,"#51949f","M-33-107H-10L-3-101H-25Z");
       shape(c,"#eea681","M-58-107H-52L-28-78H-44Z");
       shape(c,"#103138","M-10-65 23-65 43-51 10-51Z");
       shape(c,"#fff5bc","M-2-62 21-62 31-55 8-55Z");
       shape(c,"#d83b1e","M-173-107H-55L-24-78H33L67-54 10-57-8-66H-173Z");
       fill(c,"#f7edd3",-167,-105,91,44);
       c.font="900 41px Arial, sans-serif";c.letterSpacing="3px";c.fillStyle="#152f37";c.fillText("217",-162,-69);
       c.letterSpacing="0px";
       fill(c,"#e74120",-235,-131,41,88);
       fill(c,"#17373f",-231,-120,33,50);
       fill(c,"#86bac0",-229,-118,29,10);
       fill(c,"#f8ddbb",-226,-60,16,3);
     }
     for(let j=0;j<(i?10:4);j++){
       const x=-415+j*40;
       c.beginPath();c.roundRect(x,-108,34,31,5);c.fillStyle="#123139";c.fill();
       fill(c,"#488695",x+3,-105,28,7);
       path(c,"#305360",[[x+7,-99],[x+31,-99],[x+20,-81],[x+2,-81]]);
       fill(c,"#feeed8",x+1,-110,33,2);
       if(j%3===0)fill(c,"#567a83",x+9,-107,1,27);
     }
     for(let j=0;j<(i?3:1);j++) {
       const x=-422+j*158;
       fill(c,"#ac321f",x,-75,1,29);
       fill(c,"#f7e1b0",x+6,-62,63,2);
       fill(c,"#f7e1b0",x+6,-57,39,1);
     }
     c.restore();
     fill(c,"#37484a",-375,-145,97,7);fill(c,"#7c8982",-372,-147,91,3);
     fill(c,"#242f2f",-388,-152,13,14);
     c.restore();
   }
   return canvas;
 }
 const carriage=trainArt();
 function express(c,x,y,k) {
   c.drawImage(carriage,x-1662*k,y-180*k,1792*k,218*k);
 }
 function trainWindow(c,w,h) {
   const k=min(w/820,h/525);
   for(let i=0;i<3;i++){
     const x=w*(.03+i*.45);
     stroke(c,"#173037",6*k,x,h*.09,x,h*.81);
     stroke(c,"#213f45",3*k,x,h*.14,x-86*k,h*.14);
     stroke(c,"#213f45",3*k,x,h*.27,x-71*k,h*.14);
     for(let j=0;j<5;j++)fill(c,"#173037",x-76*k,h*.14+j*3*k,9*k,1.5*k);
     c.beginPath();c.moveTo(x-82*k,h*.14);c.quadraticCurveTo(x+w*.2,h*.25,x+w*.45-82*k,h*.14);
     c.lineWidth=1.3*k;c.strokeStyle="#1e444c";c.stroke();
   }
   stroke(c,"#25434a",1.2*k,0,h*.20,w,h*.20);
 }
 function foreground(w,h,kind,small){
   const layer=sheet(w,h),c=layer.getContext("2d"),rand=generator(327);
   const cover=kind==="cover", train=kind==="train",portrait=w/h<.97;
   if(train){
     bridge(c,w,h*.735,min(w/790,h/360)*.84,true);
     return layer;
   }
   if(cover) bridge(c,w,h*(small?.837:.895),min(w/1050,h/620)*.47);
   const y=(cover?.9:.95)*h;
   path(c,"#103636",[[0,h],[0,y-18],[w*.16,y+h*.06],[w*.33,h],[w*.52,h*.97],[w*.72,h*.988],[w*.9,y],[w,y-13],[w,h]]);
   for(let i=0;i<170;i++){
     const x=rand()*w;
     const amp=1-Math.pow(sin(x/w*PI),.6);
     const t=(.05+.34*amp)*(.6+.67*rand())*h*(portrait?.7:cover&&x<w*.15?.71:1);
     const v=x/w;
     const height=h*(1.01+.029*sin(v*tau*3)-.046*cos(v*tau));
     twig(c,x,height,t,rand()>.38?"#0c3235":"#103b3b",1.2,i*29);
   }
   return layer;
 }
 function repeat(c,layer,shift,w,h) {
   const offset=((shift%w)+w)%w;
   c.drawImage(layer,offset-w,0,w,h);
   if(offset<w)c.drawImage(layer,offset,0,w,h);
 }
 class Scene {
   constructor(w,h,kind,compact=false,clear=0) {
     this.w=w;this.h=h;this.kind=kind;
     this.small=compact;this.clear=clear;
     this.back=valley(w,h,kind,compact);
     this.far=forest(w,h,kind,0);
     this.near=forest(w,h,kind,1);
     this.front=foreground(w,h,kind,compact);
     this.train=kind==="train";
     this.cover=kind==="cover";
     this.portrait=w/h<.97 || compact;
     if(this.train)trainWindow(this.near.getContext("2d"),w,h);
   }
   landscape(c,scroll=0) {
     const {w,h}=this;
     c.drawImage(this.back,0,0,w,h);
     repeat(c,this.far,scroll*.25,w,h);
     repeat(c,this.near,scroll*.68,w,h);
     if(this.train)repeat(c,this.front,scroll,w,h);
   }
   subject(c,seconds=0,offset=0,phase=null) {
     const {w,h,cover,train,portrait}=this;
     if(train) {
       const k=min(w/560,h/287);
       express(c,w*.714+offset+sin(seconds*.71)*w*.046,h*.735,k);
     } else {
       if(cover){
         const k=min(w/1050,h/620)*.47;
         const x=((w*.59+seconds*w*.062+160*k)%(w+1960*k))-160*k;
         express(c,x,h*(this.small?.837:.895),k);
       }
       const y=h*(cover?(portrait?.632:.454):.592);
       const available=max(0,(y-this.clear-.023*h)/261);
       const scale=cover?(portrait?min(w/547,h/852,available):min(w/1015,h/706)):min(w/605,h/463);
       const x=w*(cover?(portrait?.399:.651):.373);
       // Keep the whole wingbeat clear of the text, including after a font change.
       const rhythm=seconds*.85+sin(seconds*1.14)*.12;
       const beat=phase ?? (seconds===0?.46:.46+seconds*(cover?3.7:6.45)-(cover?.70*sin(seconds*3.7):.23*sin(seconds*6.45)));
       magpie(c,x+cos(rhythm)*w*.015+offset,y+sin(rhythm*2.05)*h*.018,scale,beat,cover?-.095:-.036);
       c.drawImage(this.front,0,0,w,h);
     }
   }
   paint(c,seconds) {
     this.landscape(c,this.train?-seconds*min(this.w*.225,340):0);
     this.subject(c,seconds);
   }
 }
 /* Integrate the subject and background at different velocities. At a long
    exposure, tracking cancels the train's velocity, never its surroundings. */
 function blurLayer(source,travel,repeatEdges) {
   const w=source.width,h=source.height;
   const work=[sheet(w,h),sheet(w,h)];
   let last=source;
   for(let i=0,dx=.5;dx<travel/2;i++,dx*=2) {
     const layer=work[i%2],c=layer.getContext("2d");
     c.clearRect(0,0,w,h);
     c.globalCompositeOperation="lighter";c.globalAlpha=.5;
     for(const dir of [-1,1]){
       const offset=dir*dx;
       if(repeatEdges)repeat(c,last,offset,w,h);
       else {
         c.drawImage(last,offset,0);
         if(dir>0)c.drawImage(last,0,0,1,h,0,0,dx,h);
       }
     }
     last=layer;
   }
   return last;
 }
 function photograph(canvas,kind,setting) {
   const w=1184,h=826;canvas.width=w;canvas.height=h;
   const c=canvas.getContext("2d");
   const scene=new Scene(w,h,kind);
   const fast=setting==="fast";
   const train=kind==="train";
   const track=setting==="pan";
   const distance=fast?1.6:88;
   const samples=fast?3:40;
   if(train && !fast) {
     if(track) {
       // Equal-weight exposure of independent, repeating scenery strips.
       c.drawImage(scene.back,0,0);
       for(const [layer,rate] of [[scene.far,.25],[scene.near,.68],[scene.front,1]]){
         c.drawImage(blurLayer(layer,rate*distance,true),0,0);
       }
       scene.subject(c,0);
     } else {
       scene.landscape(c);
       const moving=sheet(w,h);
       scene.subject(moving.getContext("2d"),0);
       c.drawImage(blurLayer(moving,distance,false),0,0);
     }
     dust(c,w,h);
     return;
   }
   const temp=sheet(w,h), frame=temp.getContext("2d");
   let plate;
   if(!track){
     plate=sheet(w,h);
     scene.landscape(plate.getContext("2d"));
   }
   for(let i=0;i<samples;i++) {
     const u=i/(samples-1)-.5;
     if(plate)frame.drawImage(plate,0,0);
     else scene.landscape(frame,-distance*u);
     const offset=track?0:(train?1:-.44)*distance*u;
     scene.subject(frame,0,offset,1.06+u*(fast?.019:1.04));
     c.globalAlpha=1/(1+i);
     c.drawImage(temp,0,0);
   }
   c.globalAlpha=1;
   dust(c,w,h,1);
 }
 return {Scene, photograph, dust,texture};
})();
