'use strict';
// Only the desktop's private loopback page loads this panel. Network clients
// cannot obtain pairing codes or change the listener's access policy.
let desktopLoading=false;
async function desktopWeb(){
 if(view!=='settings'||desktopLoading)return;
 const form=$('settings-form');if(!form)return;
 desktopLoading=true;
 try{
  const data=await api('/api/desktop/web');
  if(view!=='settings'||form!==$('settings-form'))return;
  let box=$('desktop-web');
  if(!box){
   box=element('section','custom-editor');box.id='desktop-web';
   box.append(element('h3','','Web interface'));
   const status=element('p');status.id='desktop-web-status';box.append(status);
   const bar=element('div','bar');
   for(const [action,label] of [['access','Network access'],['pair','Pair a browser'],['revoke','Sign out browsers']]){
    const b=element('button','plain',label);b.type='button';
    b.onclick=async()=>{
     try{
      const body={action};
      if(action==='access'){
       const current=await api('/api/desktop/web');body.wifi=!current.wifi;
       if(body.wifi&&!confirm('Allow paired browsers on your local network? HTTP is not encrypted; use a trusted network.'))return;
       body.confirm=true;
      }
      if(action==='revoke'&&!confirm('Sign out all paired browsers?'))return;
      await api('/api/desktop/web',body);desktopWeb();
     }catch(error){$('notice').textContent=error.message;}
    };bar.append(b);
   }
   box.append(bar);form.append(box);
  }
  $('desktop-web-status').textContent=data.url+(data.code?' · Pairing code: '+data.code+' · '+data.seconds+'s':'');
 }catch(error){$('notice').textContent=error.message;}
 finally{desktopLoading=false;}
}
setInterval(desktopWeb,1000);
