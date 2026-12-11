(()=>{class F{constructor(name,text,mod){this.kind="file";this.name=name;this.text=text;this.mod=mod||Date.now()}
  async getFile(){const t=this.text,m=this.mod;return {lastModified:m,text:async()=>t,name:this.name}}
  async createWritable(){const self=this;let buf="";return {write:async t=>{buf+=t},close:async()=>{self.text=buf;self.mod=Date.now()}}}}
class D{constructor(name){this.kind="directory";this.name=name;this.c={}}
  async *entries(){for(const k of Object.keys(this.c))yield [k,this.c[k]]}
  async getDirectoryHandle(n,o){if(!this.c[n]){if(!(o&&o.create))throw new Error("NotFound");this.c[n]=new D(n)}return this.c[n]}
  async getFileHandle(n,o){if(!this.c[n]){if(!(o&&o.create))throw new Error("NotFound");this.c[n]=new F(n,"")}return this.c[n]}
  async queryPermission(){return "granted"}async requestPermission(){return "granted"}}
const root=new D("MyVault");root.c["Home.md"]=new F("Home.md","# أهلاً\nده **ملف** فيه [[Ideas]] و #tag\n\n- [ ] حاجة\n- [x] خلصت\n\n> اقتباس",Date.now()-5e6);
const ideas=new D("Projects");ideas.c["Ideas.md"]=new F("Ideas.md","## Ideas\nsome `code`",Date.now()-9e6);root.c["Projects"]=ideas;root.c[".obsidian"]=new D(".obsidian");root.c["img.png"]=new F("img.png","x");
window.__vault=root;window.showDirectoryPicker=async()=>root;})();
