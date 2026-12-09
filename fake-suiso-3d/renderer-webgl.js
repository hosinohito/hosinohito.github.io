/* Direct WebGL renderer for the fictional aquarium game. No frame-sized Canvas2D transfers. */
(function(root){
'use strict';
const VERT=`attribute vec2 aPosition;attribute vec2 aLocal;attribute vec4 aA;attribute vec4 aB;attribute vec4 aC;attribute vec4 aColor;attribute float aMode;
uniform vec2 uSize;varying vec2 vLocal;varying vec4 vA;varying vec4 vB;varying vec4 vC;varying vec4 vColor;varying float vMode;
void main(){gl_Position=vec4(aPosition.x/uSize.x*2.-1.,1.-aPosition.y/uSize.y*2.,0.,1.);vLocal=aLocal;vA=aA;vB=aB;vC=aC;vColor=aColor;vMode=aMode;}`;
const FRAG=`precision highp float;uniform sampler2D uGlyphs;uniform float uCamera;varying vec2 vLocal;varying vec4 vA;varying vec4 vB;varying vec4 vC;varying vec4 vColor;varying float vMode;
void main(){
 if(vMode<.5){gl_FragColor=vColor;return;}
 if(vMode<1.5){
  float rr=dot(vLocal,vLocal),aa=vA.w;
  if(rr>1.+aa)discard;float cover=1.-smoothstep(1.-aa,1.+aa,rr);
  vec3 n=vec3(vLocal/max(1.,sqrt(rr)),sqrt(max(0.,1.-rr)));vec3 L=normalize(vB.xyz-vB.w*n),V=normalize(vec3(-vA.xy,uCamera-vA.z)-vB.w*n);
  float ndl=max(0.,dot(n,L)),power=min(1.6,1.7/(.6+dot(vB.xyz,vB.xyz)/845000.));
  float spec=pow(clamp(dot(n,normalize(L+V)),0.,1.),42.)*min(1.,ndl*4.)*power;
  vec3 color=pow(clamp(vC.rgb*(.32+.72*ndl*power)+vec3(.63*spec),0.,1.),vec3(1./2.2));
  gl_FragColor=vec4(color,cover*vColor.a);return;
 }
 if(vMode<2.5){float d=length(vLocal);if(d>1.)discard;float a=(1.-smoothstep(0.,1.,d));gl_FragColor=vec4(mix(vColor.rgb,vec3(1.),vA.x*a),a*a*vColor.a);return;}
 if(vMode<3.5){
  float D=uCamera-vA.z,r=vA.w,a=1.+dot(vLocal,vLocal),b=dot(vLocal,vA.xy)+D,dist=dot(vA.xy,vA.xy)+D*D,disc=b*b-a*(dist-r*r);
  if(disc<=0.)discard;float delta=sqrt(disc),innerR=r*(vB.y>.5?.90:.93),inside=b*b-a*(dist-innerR*innerR);
  float path=(delta-sqrt(max(0.,inside)))/sqrt(a),grazing=clamp(path/max(.001,r-innerR),0.,4.),coverage=clamp(disc/(a*vB.w),0.,1.);
  float t=(b+(vB.z<.5?delta:-delta))/a;vec3 n=vec3((vLocal*t-vA.xy)/r,(D-t)/r);float lit=max(0.,dot(n,vC.xyz)),rim=clamp((grazing-1.)/3.,0.,1.);
  vec3 col=vB.y>.5?vec3(205.+45.*lit,80.+85.*lit+25.*rim,89.+38.*lit+38.*rim)/255.:vec3(101.+75.*lit,75.+65.*lit,190.+55.*lit)/255.;
  float opacity=coverage*vB.x*(1.-exp(-(vB.z<.5?.105:.31)*grazing));gl_FragColor=vec4(col,opacity);return;
 }
 if(vMode<4.5){float a=texture2D(uGlyphs,vLocal).a;gl_FragColor=vec4(vColor.rgb,a*vColor.a);return;}
 float d=abs(length(vLocal)-vA.x);float a=1.-smoothstep(vA.y*.4,vA.y,d);gl_FragColor=vec4(vColor.rgb,a*vColor.a);
}`;
const zero=[0,0,0,0],white=[1,1,1,1];
function parse(c,alpha=1){if(typeof c!=='string')return c;let x=c.replace('#','');if(x.length!==6&&x.length!==8)return [0,0,0,alpha];return [parseInt(x.slice(0,2),16)/255,parseInt(x.slice(2,4),16)/255,parseInt(x.slice(4,6),16)/255,(x.length===8?parseInt(x.slice(6,8),16)/255:1)*alpha]}
function mix(a,b,t){return a.map((v,i)=>v+(b[i]-v)*t)}
function clamp(x,a,b){return Math.max(a,Math.min(b,x))}
class Renderer{
 constructor(canvas,w,h){
  this.canvas=canvas;this.w=w;this.h=h;const g=canvas.getContext('webgl',{alpha:false,antialias:true,depth:false,stencil:false,preserveDrawingBuffer:false,failIfMajorPerformanceCaveat:true});if(!g)throw Error('WebGL context unavailable');
  this.g=g;const compile=(t,s)=>{const sh=g.createShader(t);g.shaderSource(sh,s);g.compileShader(sh);if(!g.getShaderParameter(sh,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(sh));return sh};
  const p=g.createProgram();g.attachShader(p,compile(g.VERTEX_SHADER,VERT));g.attachShader(p,compile(g.FRAGMENT_SHADER,FRAG));g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
  this.program=p;this.buffer=g.createBuffer();this.attrs=['aPosition','aLocal','aA','aB','aC','aColor','aMode'].map(s=>g.getAttribLocation(p,s));this.sizeUniform=g.getUniformLocation(p,'uSize');this.cameraUniform=g.getUniformLocation(p,'uCamera');this.glyphUniform=g.getUniformLocation(p,'uGlyphs');
  this.capacity=65536;this.data=new Float32Array(this.capacity);this.n=0;this.count=0;this.valid=true;
  this.atlasSize=Math.min(1024,g.getParameter(g.MAX_TEXTURE_SIZE));this.glyphs=new Map();this.glyphX=2;this.glyphY=2;this.glyphRow=0;
  this.tex=g.createTexture();g.bindTexture(g.TEXTURE_2D,this.tex);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);g.texImage2D(g.TEXTURE_2D,0,g.RGBA,this.atlasSize,this.atlasSize,0,g.RGBA,g.UNSIGNED_BYTE,null);
  this.glyphCanvas=document.createElement('canvas');this.glyphCtx=this.glyphCanvas.getContext('2d');if(!this.glyphCtx)throw Error('Text rasterizer unavailable');
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();this.valid=false});
 }
 begin(camera){this.n=0;this.count=0;this.cam=camera;this.w=this.canvas.width;this.h=this.canvas.height}
 ensure(n){if(this.n+n<=this.data.length)return;const next=new Float32Array(Math.max(this.data.length*2,this.n+n));next.set(this.data);this.data=next}
 v(x,y,u,v,a,b,c,color,mode){this.ensure(21);this.data.set([x,y,u,v,...a,...b,...c,...color,mode],this.n);this.n+=21;this.count++}
 quad(x,y,w,h,uv,a,b,c,color,mode){const [u0,v0,u1,v1]=uv;for(const [i,j] of [[0,0],[1,0],[0,1],[0,1],[1,0],[1,1]])this.v(x+i*w,y+j*h,u0+(u1-u0)*i,v0+(v1-v0)*j,a,b,c,color,mode)}
 triangle(p,q,r,ca,cb=ca,cc=ca){this.v(p.x,p.y,0,0,zero,zero,zero,ca,0);this.v(q.x,q.y,0,0,zero,zero,zero,cb,0);this.v(r.x,r.y,0,0,zero,zero,zero,cc,0)}
 poly(points,color){const tint=typeof color==='function'?color:()=>parse(color);for(let i=1;i+1<points.length;i++)this.triangle(points[0],points[i],points[i+1],tint(points[0]),tint(points[i]),tint(points[i+1]))}
 line(p,q,color,width=1,dash=null){const dx=q.x-p.x,dy=q.y-p.y,len=Math.hypot(dx,dy);if(len<.01)return;if(dash){for(let t=0;t<len;t+=dash[0]+dash[1]){let e=Math.min(len,t+dash[0]);this.line({x:p.x+dx*t/len,y:p.y+dy*t/len},{x:p.x+dx*e/len,y:p.y+dy*e/len},color,width)}return}
 const x=dy/len*width/2,y=-dx/len*width/2;this.poly([{x:p.x+x,y:p.y+y},{x:p.x-x,y:p.y-y},{x:q.x-x,y:q.y-y},{x:q.x+x,y:q.y+y}],color)}
 ring(p,r,color,width=2){if(r<=0)return;const rr=r+width;this.quad(p.x-rr,p.y-rr,rr*2,rr*2,[-1,-1,1,1],[r/rr,width/rr,0,0],zero,zero,parse(color),5)}
 solidCircle(p,r,color){if(r<=0)return;this.quad(p.x-r,p.y-r,r*2,r*2,[-1,-1,1,1],[0,1,0,0],zero,zero,parse(color),5)}
 glow(p,r,color,aspect=1,whiteAmount=1){if(r<=0)return;this.quad(p.x-r,p.y-r*aspect,r*2,r*aspect*2,[-1,-1,1,1],[whiteAmount,0,0,0],zero,zero,parse(color),2)}
 sphere(b,p,r,center,key,ghost){if(r<.5)return;const rgb=parse(b.color).slice(0,3).map(x=>Math.pow(x,2.2));const rr=r+1,ratio=rr/r;this.quad(p.x-rr,p.y-rr,rr*2,rr*2,[-ratio,-ratio,ratio,ratio],[...center,Math.min(.45,1.55/r)],[...key,b.r],[...rgb,0],[1,1,1,ghost?.58:1],1)}
 shell(center,r,alpha,warm,side,light,camera,zoom){const [cx,cy,cz]=center,D=camera-cz,f=zoom*camera;if(D<=r+1||alpha<=.005||r<=0)return;
 const bounds=(v,mid)=>{const den=D*D-r*r,p=v*D,delta=r*Math.sqrt(Math.max(0,D*D+v*v-r*r));return [mid+f*(p-delta)/den,mid+f*(p+delta)/den]};const [x0,x1]=bounds(cx,this.w/2),[y0,y1]=bounds(cy,this.h/2),left=Math.max(0,Math.floor(x0-2)),top=Math.max(0,Math.floor(y0-2)),right=Math.min(this.w,Math.ceil(x1+2)),bottom=Math.min(this.h,Math.ceil(y1+2));if(right<=left||bottom<=top)return;
 const edgeWidth=Math.max(1,r*2/Math.max(right-left,bottom-top)),uv=[(left-this.w/2)/f,(top-this.h/2)/f,(right-this.w/2)/f,(bottom-this.h/2)/f];
 this.quad(left,top,right-left,bottom-top,uv,[...center,r],[alpha,warm?1:0,side,2*r*edgeWidth],[...light,0],white,3)}
 glyph(label){if(!label)return null;let item=this.glyphs.get(label);if(item)return item;const c=this.glyphCtx,cvs=this.glyphCanvas;c.font='bold 48px system-ui';let w=Math.max(8,Math.ceil(c.measureText(label).width)+12),h=64;if(w>this.atlasSize-4)return null;
 if(this.glyphX+w+2>this.atlasSize){this.glyphX=2;this.glyphY+=this.glyphRow+2;this.glyphRow=0}if(this.glyphY+h+2>this.atlasSize)return null;
 cvs.width=w;cvs.height=h;c.clearRect(0,0,w,h);c.font='bold 48px system-ui';c.textBaseline='middle';c.textAlign='center';c.fillStyle='#fff';c.fillText(label,w/2,h/2);
 const g=this.g;g.bindTexture(g.TEXTURE_2D,this.tex);g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,false);g.texSubImage2D(g.TEXTURE_2D,0,this.glyphX,this.glyphY,g.RGBA,g.UNSIGNED_BYTE,cvs);
 item={x:this.glyphX,y:this.glyphY,w,h};this.glyphX+=w+2;this.glyphRow=Math.max(this.glyphRow,h);this.glyphs.set(label,item);return item}
 text(label,x,y,size,color,alpha=1){const t=this.glyph(String(label||''));if(!t)return;const w=t.w*size/48,h=t.h*size/48,S=this.atlasSize;this.quad(x-w/2,y-h/2,w,h,[t.x/S,t.y/S,(t.x+t.w)/S,(t.y+t.h)/S],zero,zero,zero,parse(color,alpha),4)}
 finish(){const g=this.g;if(!this.valid||g.isContextLost())throw Error('WebGL context lost');g.viewport(0,0,this.w,this.h);g.disable(g.DEPTH_TEST);g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);g.clearColor(.94,.94,.97,1);g.clear(g.COLOR_BUFFER_BIT);g.useProgram(this.program);g.bindBuffer(g.ARRAY_BUFFER,this.buffer);g.bufferData(g.ARRAY_BUFFER,this.data.subarray(0,this.n),g.DYNAMIC_DRAW);const sizes=[2,2,4,4,4,4,1],ofs=[0,2,4,8,12,16,20];for(let i=0;i<sizes.length;i++){g.enableVertexAttribArray(this.attrs[i]);g.vertexAttribPointer(this.attrs[i],sizes[i],g.FLOAT,false,21*4,ofs[i]*4)}g.uniform2f(this.sizeUniform,this.w,this.h);g.uniform1f(this.cameraUniform,this.cam);g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D,this.tex);g.uniform1i(this.glyphUniform,0);g.drawArrays(g.TRIANGLES,0,this.count);g.flush();if(g.getError()!==g.NO_ERROR)throw Error('WebGL draw error')}
}
root.SuisoGLRenderer=Renderer;root.SuisoGLColor=parse;root.SuisoGLMix=mix;
})(typeof globalThis!=='undefined'?globalThis:window);
