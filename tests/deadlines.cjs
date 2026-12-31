const assert = require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
const script=fs.readFileSync('docs/index.html','utf8').split('<script>')[1].split('</script>')[0];
const elements={};
function element() {return {dataset:{},children:[],append(...items){this.children.push(...items)},replaceChildren(){this.children=[]},setAttribute(){},reset(){}}}
const ctx={document:{createElement:element,getElementById(id){return elements[id]??=element()}},location:{hostname:'danlikendy.github.io'},crypto:require('node:crypto')};
vm.runInNewContext(script,ctx);
function counts(){return ['late','today','done'].map(id=>elements[id].textContent)}
assert.deepEqual(counts(),[1,1,1]);
const check=elements.list.children[0].children[0].children[0];
check.checked=true;check.onchange();
assert.deepEqual(counts(),[0,1,2]);
elements.asOf.value='2099-01-01'; elements.asOf.onchange();
assert.deepEqual(counts(),[1,0,2]);
elements.title={value:'Example'};elements.due={value:'2099-01-01'};
elements.add.onsubmit({preventDefault(){}});
assert.deepEqual(counts(),[1,1,2]);
elements.list.children.at(-1).children.at(-1).onclick();
assert.deepEqual(counts(),[1,0,2]);
elements.reset.onclick();
assert.deepEqual(counts(),[1,1,1]);
console.log('6 deadline cases passed');
