const https = require('https');
const q = encodeURIComponent('what is nodejs');
const o = {
  hostname:'html.duckduckgo.com',
  path:'/?q='+q+'&format=json&no_html=1&skip_disambig=1',
  family:4,
  headers:{'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
};
https.get(o, res => {
  let b='';
  res.on('data',d=>b+=d);
  res.on('end',()=>{
    try {
      const j = JSON.parse(b);
      const results = [];
      if(j.AbstractText) results.push('ABSTRACT: '+j.AbstractText);
      if(j.RelatedTopics) j.RelatedTopics.slice(0,5).forEach(t=>{ if(t.Text) results.push('- '+t.Text.substring(0,150)); });
      console.log(results.length ? results.join('\n') : 'Empty. Raw length:'+b.length);
    } catch(e) { console.log('Parse error, length:'+b.length, b.substring(0,200)); }
  });
}).on('error',e=>console.log('Error:',e.message));
