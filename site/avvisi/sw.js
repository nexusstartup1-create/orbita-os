// Mostra la notifica mandata dal computer. Il messaggio arriva cifrato e si apre solo qui.
self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("push",e=>{let d={};try{d=e.data.json()}catch(x){}
 e.waitUntil(self.registration.showNotification(d.t||"Orbita",{body:d.b||"",icon:"/avvisi/icona.png",tag:"orbita-versione",renotify:true}))});
self.addEventListener("notificationclick",e=>{e.notification.close()});
