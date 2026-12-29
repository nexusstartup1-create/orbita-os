import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtWebEngine
import QtQuick.Shapes
import QtQuick.Effects
import QtQuick.Dialogs
import "Occhi.js" as Occhi

// Cometa, il browser di Orbita
ApplicationWindow {
    id: win
    width: 1320
    height: 860
    visible: true
    title: torMode ? "Cometa · Tor" : cur ? (cur.home ? "Cometa" : cur.title + " — Cometa") : "Cometa"
    color: P.frame

    property int current: 0
    readonly property var cur: pages.count > current ? pages.itemAt(current) : null
    readonly property bool full: visibility === Window.FullScreen
    // tutto schermo chiesto da un sito (un video): lì la barra non deve mai comparire
    property bool pageFull: false
    property bool keepFull: false
    // tutto schermo con F11: portando il cursore in alto la barra scende, come in Chrome
    property bool revealed: false
    readonly property bool chromeShown: !full || (!pageFull && (revealed || address.activeFocus
        || quick.opened || suggest.opened || shieldPop.opened || menuPop.opened || dlPop.opened))
    readonly property int chromeH: tabStrip.Layout.preferredHeight + toolStrip.Layout.preferredHeight
    function grab() { if (!cometa.moveWindow()) startSystemMove(); }
    onFullChanged: if (!full) { pageFull = false; revealed = false; }
    property var closedTabs: []
    property var permission: null          // { page, origin, feature }
    property bool finding: false
    readonly property string engineName: torMode ? "DuckDuckGo" : ({ duckduckgo: "DuckDuckGo", startpage: "Startpage", google: "Google", brave: "Brave" })[cometa.searchEngine] || "DuckDuckGo"

    Component.onCompleted: {
        P.fermo = cometa.fermo; P.accent = torMode ? "#3D92FF" : cometa.accent; P.tor = torMode;
        if (torMode) privateProfile.userScripts.collection = [{ name: "uguali", sourceCode: torScript, injectionPoint: WebEngineScript.DocumentCreation, worldId: WebEngineScript.MainWorld, runsOnSubFrames: true }];
        // le schede dell'ultima volta tornano "addormentate": si caricano quando ci si va sopra
        const old = cometa.loadTabs(), n = old.schede.length;
        for (const t of old.schede) tabs.append({ startUrl: t.url, privat: false, asleep: true, oldTitle: t.titolo || "" });
        if (startUrls.length === 0 && (n === 0 || startPrivate)) newTab("", startPrivate);
        else for (const u of startUrls) newTab(u, startPrivate);
        current = startUrls.length > 0 || startPrivate ? n : Math.min(old.attiva, Math.max(0, n - 1));
        ready = true;
        if (startUrls.length === 0 && (n === 0 || startPrivate)) focusAddress();
        if (demo !== "") demoTimer.start();
    }
    Timer {
        id: demoTimer; interval: 9000
        onTriggered: {
            const m = /tab=(\d+)/.exec(demo);
            if (m) win.current = Number(m[1]);
            if (demo.indexOf("shield") >= 0) shieldPop.open();
            if (demo.indexOf("menu") >= 0) menuPop.open();
            if (demo.indexOf("palette") >= 0) { quick.show(); pq.text = "g"; quick.refresh(); }
        }
    }
    onCurChanged: address.sync()
    Binding { target: P; property: "dark"; value: torMode || (win.cur && win.cur.privat) || cometa.theme === "scuro" }
    Binding { target: P; property: "site"; value: !win.cur ? cometa.accent : win.cur.privat ? P.violet : win.cur.home ? cometa.accent : win.cur.tone }

    // ── schede ──
    ListModel { id: tabs }
    property bool ready: false
    function keepTabs() { if (ready) keeper.restart(); }
    function keepNow() {
        keeper.stop(); const out = []; let at = 0;
        for (let i = 0; i < pages.count; i++) { const p = pages.itemAt(i); if (!p || p.privat || p.home) continue; if (i <= current) at = out.length; out.push({ url: p.urlText, titolo: p.title }); }
        cometa.saveTabs(out, at);
    }
    Timer { id: keeper; interval: 800; onTriggered: win.keepNow() }
    onClosing: { keepNow(); ready = false; }
    onCurrentChanged: keepTabs()

    function newTab(url, privat) {
        tabs.append({ startUrl: url || "", privat: torMode || !!privat, asleep: false, oldTitle: "" });
        current = tabs.count - 1;
        return pages.itemAt(current);
    }
    function closeTab(i) {
        if (i < 0 || i >= tabs.count) return;
        const p = pages.itemAt(i);
        if (p && !p.privat && !p.home) closedTabs.push(p.urlText);
        if (tabs.count === 1) { ready = false; keeper.stop(); cometa.saveTabs([], 0); Qt.quit(); return; }      // chiusa l'ultima: la prossima volta si parte da zero
        tabs.remove(i); keepTabs();
        if (current >= tabs.count) current = tabs.count - 1;
        else if (i < current) current--;
    }
    function openRequest(request, privat) {
        const bg = request.destination === WebEngineNewWindowRequest.InNewBackgroundTab;
        const keep = current;
        const p = newTab("", privat);
        request.openIn(p.view);
        if (bg) current = keep;
    }
    function setFull(on) {
        if (on) { keepFull = full && !pageFull; pageFull = true; revealed = false; if (!full) showFullScreen(); }
        else { pageFull = false; if (!keepFull) showNormal(); keepFull = false; }
    }
    function focusAddress() { address.forceActiveFocus(); address.selectAll(); }
    function go(text) {
        const u = cometa.toUrl(text);
        if (u === "" || !cur) return;
        cur.go(u);
        cur.view.forceActiveFocus();
    }

    // ── permessi (fotocamera, posizione…) ──
    function featureText(f) {
        switch (f) {
        case WebEngineView.Geolocation: return { t: "vuole sapere dove ti trovi", i: P.pin };
        case WebEngineView.MediaAudioCapture: return { t: "vuole usare il microfono", i: P.mic };
        case WebEngineView.MediaVideoCapture: return { t: "vuole usare la fotocamera", i: P.camera };
        case WebEngineView.MediaAudioVideoCapture: return { t: "vuole usare fotocamera e microfono", i: P.camera };
        case WebEngineView.DesktopVideoCapture:
        case WebEngineView.DesktopAudioVideoCapture: return { t: "vuole vedere il tuo schermo", i: P.screen };
        case WebEngineView.Notifications: return { t: "vuole mandarti notifiche", i: P.bell };
        default: return { t: "chiede un permesso", i: P.shield };
        }
    }
    function askPermission(page, origin, feature) {
        if (torMode) { page.view.grantFeaturePermission(origin, feature, false); return; }      // fotocamera, posizione, avvisi: con Tor mai
        permission = { page: page, origin: origin, feature: feature, host: page.hostOf(origin.toString()) };
    }
    function answerPermission(yes) {
        if (!permission) return;
        permission.page.view.grantFeaturePermission(permission.origin, permission.feature, yes);
        permission = null;
    }

    // ── finestra Tor ──
    function identity() { cometa.newIdentity(); }
    function newCircuit() { if (cur && !cur.home) { tor.renew(cur.host); cur.view.reloadAndBypassCache(); } }

    // ── la voce ──
    property var orecchio: null
    readonly property var giochi: ({ elenca: "(q=>{const L=t=>String(t||'').toLowerCase().replace(/[^\\p{L}\\p{N}]+/gu,' ').trim();const k=new URL(location.href).searchParams;if(!['q','query','p'].some(x=>k.get(x)&&L(k.get(x))===L(q)))return '';const S=['article[data-testid=result] h2 a','#links .result__a','#rso a:has(h3)','.w-gl__result-title, a.result-title','main h2 a[href], main h3 a[href], main a[href]:has(h2), main a[href]:has(h3)','h2 a[href], h3 a[href], a[href]:has(h2), a[href]:has(h3)'];for(const s of S){const g=new Set(),l=[];for(const a of document.querySelectorAll(s)){let u;try{u=new URL(a.href);const d=u.searchParams.get('uddg');if(d)u=new URL(d)}catch(e){continue}if(!/^https?:$/.test(u.protocol)||u.hostname===location.hostname||u.hostname.endsWith('duckduckgo.com')||g.has(u.href))continue;g.add(u.href);const b=a.closest('article,li,.result,.snippet,.MjjYud,.g')||a.parentElement;l.push([(a.innerText||'').trim().split('\\n')[0].slice(0,160),u.href.slice(0,600),(b?b.innerText:'').replace(/\\s+/g,' ').slice(0,420)]);if(l.length>=10)break}if(l.length>1)return JSON.stringify(l)}return ''})", clicca: "(d=>{const L=t=>String(t||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim(),q=L(d);if(!q)return '';const dist=(a,b)=>{let r=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){let p=r[0];r[0]=i;for(let j=1;j<=b.length;j++){const t=r[j];r[j]=Math.min(r[j]+1,r[j-1]+1,p+(a[i-1]!==b[j-1]));p=t}}return r[b.length]},sim=(a,b)=>Math.abs(a.length-b.length)>Math.max(a.length,b.length)*.4?0:1-dist(a,b)/Math.max(a.length,b.length,1);let best=null,bv=0;for(const e of document.querySelectorAll('a[href],button,[role=button],[role=link],[role=tab],[role=menuitem],input[type=submit],input[type=button],summary,label')){const r=e.getBoundingClientRect(),s=getComputedStyle(e);if(r.width<4||r.height<4||s.visibility==='hidden'||s.opacity==='0'||e.disabled)continue;const t=L(e.innerText||e.value||e.getAttribute('aria-label')||e.title);const u=L(e.getAttribute('aria-label'));if(!t&&!u)continue;let v=Math.max(t===q||u===q?1:0,sim(t.slice(0,80),q),sim(u.slice(0,80),q));if(v<.9&&q.length>3&&(' '+t+' ').includes(' '+q+' '))v=.9-Math.min(.12,(t.length-q.length)/900);if(r.bottom>0&&r.top<innerHeight)v+=.02;if(v>bv){bv=v;best=e}}if(!best||bv<.78)return '';const n=(best.innerText||best.value||best.getAttribute('aria-label')||best.title||d).trim().split('\\n')[0].slice(0,60);best.scrollIntoView({block:'center'});best.click();return n})", risultato: "(n=>{const v=e=>{const r=e.getBoundingClientRect();return r.width>8&&r.height>4&&getComputedStyle(e).visibility!=='hidden'};const S=['article[data-testid=result] h2 a','#links .result__a','a#video-title-link','ytd-video-renderer a#video-title','.mw-search-result-heading a','[data-component-type=s-search-result] h2 a, [data-component-type=s-search-result] a:has(h2)','#rso a:has(h3)','.w-gl__result-title, a.result-title','main h2 a[href], main h3 a[href], main a[href]:has(h2), main a[href]:has(h3)','h2 a[href], h3 a[href], a[href]:has(h2), a[href]:has(h3)'];for(const s of S){const l=[...new Set(document.querySelectorAll(s))].filter(v);if(l.length>=n){const a=l[n-1],t=(a.innerText||a.title||'').trim().split('\\n')[0].slice(0,60);a.scrollIntoView({block:'center'});a.click();return t||'ok'}}return ''})", video: "(c=>{const l=[...document.querySelectorAll('video')].sort((a,b)=>b.clientWidth*b.clientHeight-a.clientWidth*a.clientHeight),v=l.find(x=>!x.paused)||l[0];if(!v)return '';if(c==='pausa')v.pause();else v.play();return 'ok'})" })
    // una pagina appena chiesta può non essere ancora arrivata: si riprova finché c'è, per nove secondi
    function voce(cosa, d, n) {
        const p = cur;
        if (cosa === "trova") { if (!p || p.home) { orecchio.rispondi(n, "", false); return; } finding = true; findField.text = d; orecchio.rispondi(n, "", true); return; }
        if (Occhi.AZIONI[cosa]) {                        // Astro guarda la pagina e ci lavora
            if (!p || p.home) { orecchio.rispondi(n, cosa === "vedi" ? JSON.stringify({ pagina: 1, titolo: "Cometa", indirizzo: "", testo: "", cose: [] }) : "", cosa === "vedi"); return; }
            const senza = cosa === "vedi" || cosa === "fuoco";
            p.view.runJavaScript(senza ? Occhi.AZIONI[cosa] : Occhi.AZIONI[cosa] + "(" + JSON.stringify(d) + ")", WebEngineScript.ApplicationWorld, r => {
                if (cosa === "vedi" && r) { const o = JSON.parse(r), z = p.view.zoomFactor, q = p.view.mapToItem(null, 0, 0); for (const c of o.cose) { c.x = Math.round(q.x + c.x * z); c.y = Math.round(q.y + c.y * z); } o.carica = p.view.loading; r = JSON.stringify(o); }
                orecchio.rispondi(n, r === "ok" ? "" : String(r || ""), !!r);
            });
            return;
        }
        if (!giochi[cosa] || !p) { orecchio.rispondi(n, "", false); return; }
        const arg = cosa === "risultato" ? String(parseInt(d)) : JSON.stringify(d), t0 = Date.now();
        const prova = () => {
            if (win.cur !== p) { orecchio.rispondi(n, "", false); return; }
            const poi = () => { if (Date.now() - t0 < (cosa === "risultato" || cosa === "elenca" ? 9000 : 4000)) dopo(400, prova); else orecchio.rispondi(n, "", false); };
            if (p.home || p.view.loading && Date.now() - t0 < 1800) { poi(); return; }
            p.view.runJavaScript(giochi[cosa] + "(" + arg + ")", WebEngineScript.ApplicationWorld, r => { if (r) orecchio.rispondi(n, cosa === "video" || r === "ok" ? "" : String(r), true); else poi(); });
        };
        prova();
    }
    function dopo(ms, f) { const t = Qt.createQmlObject("import QtQuick; Timer { }", win); t.interval = ms; t.triggered.connect(() => { t.destroy(); f(); }); t.start(); }

    // ── trova nella pagina ──
    function findResult(r) { findCount.text = r.numberOfMatches > 0 ? (r.activeMatch + "/" + r.numberOfMatches) : (findField.text === "" ? "" : "0"); }

    // ── tracker bloccati: li conta la scheda del sito; link aperti da altre app ──
    Connections {
        target: cometa
        function onOpenRequested(urls, privat) {
            if (urls.length === 0) newTab("", privat);
            for (const u of urls) newTab(cometa.toUrl(u), privat);
            win.raise();
            win.requestActivate();
        }
        function onBlocked(site, host) {
            for (let i = 0; i < pages.count; i++) {
                const p = pages.itemAt(i);
                if (p && p.host === site) {
                    p.blocked++;
                    if (p.blockedList.indexOf(host) < 0) p.blockedList = p.blockedList.concat([host]);
                }
            }
        }
    }

    // ── scaricamenti ──
    ListModel { id: downloads }
    property int activeDownloads: 0
    function onDownload(d) {
        d.downloadDirectory = cometa.downloads;
        d.accept();
        downloads.insert(0, { item: d });
        dlPop.open();
    }
    Connections { target: normalProfile; function onDownloadRequested(d) { win.onDownload(d); } }
    Connections { target: privateProfile; enabled: !torMode; function onDownloadRequested(d) { win.onDownload(d); } }

    // ── scorciatoie ──
    Shortcut { sequences: ["Ctrl+K", "Ctrl+Shift+A"]; onActivated: quick.show() }
    Shortcut { sequence: "Ctrl+T"; onActivated: { win.newTab("", false); win.focusAddress(); } }
    Shortcut { sequence: "Ctrl+Shift+N"; onActivated: { win.newTab("", true); win.focusAddress(); } }
    Shortcut { sequence: "Ctrl+Shift+U"; enabled: torMode; onActivated: win.identity() }
    Shortcut { sequence: "Ctrl+Shift+L"; enabled: torMode; onActivated: win.newCircuit() }
    Shortcut { sequences: ["Ctrl+W", "Ctrl+F4"]; onActivated: win.closeTab(win.current) }
    Shortcut { sequence: "Ctrl+Shift+T"; onActivated: if (win.closedTabs.length) win.newTab(win.closedTabs.pop(), false) }
    Shortcut { sequences: ["Ctrl+L", "F6", "Alt+D"]; onActivated: win.focusAddress() }
    Shortcut { sequences: ["Ctrl+R", "F5"]; onActivated: if (win.cur) win.cur.view.reload() }
    Shortcut { sequence: "Ctrl+Shift+R"; onActivated: if (win.cur) win.cur.view.reloadAndBypassCache() }
    Shortcut { sequence: "Ctrl+Tab"; onActivated: win.current = (win.current + 1) % tabs.count }
    Shortcut { sequence: "Ctrl+Shift+Tab"; onActivated: win.current = (win.current + tabs.count - 1) % tabs.count }
    Shortcut { sequence: "Alt+Left"; onActivated: if (win.cur) win.cur.view.goBack() }
    Shortcut { sequence: "Alt+Right"; onActivated: if (win.cur) win.cur.view.goForward() }
    Shortcut { sequence: "Ctrl+F"; onActivated: { win.finding = true; findField.forceActiveFocus(); findField.selectAll(); } }
    function stampa() { if (torMode || !win.cur || win.cur.home) return; const p = cometa.printPath(win.cur.title || ""); if (p !== "") win.cur.view.printToPdf(p); }
    Shortcut { sequence: "Ctrl+P"; enabled: !torMode; onActivated: win.stampa() }
    Shortcut { sequence: "Ctrl+D"; onActivated: if (win.cur && !win.cur.home) cometa.toggleFavorite(win.cur.urlText, win.cur.title) }
    Shortcut { sequences: ["Ctrl++", "Ctrl+="]; onActivated: if (win.cur) win.cur.view.zoomFactor = Math.min(3, win.cur.view.zoomFactor + 0.1) }
    Shortcut { sequence: "Ctrl+-"; onActivated: if (win.cur) win.cur.view.zoomFactor = Math.max(0.3, win.cur.view.zoomFactor - 0.1) }
    Shortcut { sequence: "Ctrl+0"; onActivated: if (win.cur) win.cur.view.zoomFactor = 1 }
    Shortcut { sequence: "F11"; onActivated: win.full ? win.showNormal() : win.showFullScreen() }
    Shortcut {
        sequence: "Escape"
        onActivated: {
            if (win.finding) { win.finding = false; if (win.cur) win.cur.view.findText(""); }
            else if (win.full) { if (win.cur) win.cur.view.triggerWebAction(WebEngineView.ExitFullScreen); win.showNormal(); }
            else if (win.cur && win.cur.view.loading) win.cur.view.stop();
        }
    }
    Repeater {
        model: 9
        Item { Shortcut { sequence: "Ctrl+" + (index + 1); onActivated: win.current = index === 8 ? tabs.count - 1 : Math.min(index, tabs.count - 1) } }
    }

    // ═══════════════ tutto schermo: la barra compare col cursore in alto ═══════════════
    HoverHandler {
        id: winHover
        enabled: win.full && !win.pageFull
        onPointChanged: {
            const y = point.position.y;
            if (y <= 4) { hideTimer.stop(); win.revealed = true; }
            else if (win.revealed && y > win.chromeH + 24) hideTimer.restart();
            else hideTimer.stop();
        }
    }
    Timer { id: hideTimer; interval: 450; onTriggered: win.revealed = false }
    // striscia invisibile sul bordo alto: con la pagina sotto, il cursore lì la fa comparire
    MouseArea {
        z: 100
        visible: win.full && !win.pageFull && !win.revealed
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
        height: 3
        hoverEnabled: true
        acceptedButtons: Qt.NoButton
        onEntered: { hideTimer.stop(); win.revealed = true; }
    }

    // ═══════════════ interfaccia ═══════════════
    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ── striscia delle schede ──
        Rectangle {
            id: tabStrip
            Layout.fillWidth: true
            Layout.preferredHeight: win.chromeShown ? 44 : 0
            Behavior on Layout.preferredHeight { NumberAnimation { duration: P.breve; easing.type: Easing.OutCubic } }
            visible: Layout.preferredHeight > 0
            color: "transparent"
            clip: true

            // lo spazio vuoto della striscia sposta la finestra (come la barra del titolo di Safari);
            // doppio clic: ingrandisci / rimpicciolisci
            MouseArea {
                anchors.fill: parent
                visible: ownButtons && !win.full
                acceptedButtons: Qt.LeftButton
                onPressed: win.grab()
                onDoubleClicked: cometa.windowAction("ingrandisci")
            }

            // i tre tastini della finestra, uguali a quelli delle altre app (li disegna il plugin delle barre: strumenti/barre)
            Row {
                id: lights
                visible: ownButtons
                x: 10; y: 7; height: 37
                spacing: 0
                property bool hot: lightsHover.hovered
                property real t: hot ? 1 : 0
                Behavior on t { NumberAnimation { duration: P.rapido; easing.type: Easing.OutCubic } }
                HoverHandler { id: lightsHover }
                Repeater {
                    model: [["#FF5D62", "#5E0A12", "chiudi"], ["#FFAE34", "#5F3500", "riduci"], ["#3D86FF", "#041F57", "ingrandisci"]]
                    Item {
                        id: light
                        required property var modelData
                        readonly property bool over: lma.containsMouse
                        readonly property bool lit: win.active || lights.hot
                        readonly property real d: 12.5 + lights.t * (over ? 6 : 3.5)
                        readonly property color base: lit ? modelData[0] : (P.dark ? "#4A5364" : "#CDD2DA")
                        width: 22; height: lights.height
                        Rectangle { anchors.centerIn: parent; width: light.d + 5; height: width; radius: width / 2; color: light.modelData[0]; opacity: light.over ? 0.24 * lights.t : 0 }
                        Rectangle {
                            anchors.centerIn: parent
                            width: light.d; height: width; radius: width / 2
                            gradient: Gradient {
                                GradientStop { position: 0; color: Qt.tint(light.base, "#29FFFFFF") }
                                GradientStop { position: 1; color: Qt.darker(light.base, 1.06) }
                            }
                            border.width: 0.5; border.color: Qt.alpha(Qt.darker(light.base, 1.8), 0.32)
                        }
                        Shape {
                            anchors.centerIn: parent
                            width: 24; height: 24; scale: light.d / 20; opacity: lights.t
                            preferredRendererType: Shape.CurveRenderer
                            ShapePath {
                                strokeColor: light.modelData[1]; strokeWidth: 2.3; fillColor: "transparent"
                                capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                                PathSvg { path: light.modelData[2] === "chiudi" ? "M8.6 8.6L15.4 15.4M15.4 8.6L8.6 15.4"
                                              : light.modelData[2] === "riduci" ? "M7.8 10.4L12 14.4L16.2 10.4"
                                              : win.full || win.visibility === Window.Maximized ? "M14 6.6V10H17.4M10 17.4V14H6.6" : "M12.2 7.9H16.1V11.8M11.8 16.1H7.9V12.2" }
                            }
                        }
                        MouseArea {
                            id: lma
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: {
                                const a = light.modelData[2];
                                if (a === "chiudi") win.close();
                                else cometa.windowAction(a);
                            }
                        }
                    }
                }
            }

            Item {
                id: strip
                x: ownButtons ? lights.x + lights.width + 12 : 8; y: 7
                width: parent.width - x - 8
                height: 37
                readonly property real tabW: Math.max(76, Math.min(240, (width - 44) / Math.max(1, tabs.count)))

                Row {
                    spacing: 0
                    Repeater {
                        model: tabs
                        delegate: Item {
                            id: tab
                            required property int index
                            required property bool privat
                            readonly property var page: pages.count > index ? pages.itemAt(index) : null
                            readonly property bool active: index === win.current
                            property real grow: 0                       // la scheda nuova si allarga, non appare di colpo
                            Component.onCompleted: grow = 1
                            Behavior on grow { NumberAnimation { duration: P.breve; easing.type: Easing.OutCubic } }
                            width: strip.tabW * grow; opacity: grow
                            Behavior on width { enabled: tab.grow === 1; NumberAnimation { duration: P.breve; easing.type: Easing.OutCubic } }
                            height: 37; clip: grow < 1

                            // la scheda: una "pillola" bianca con ombra quando è attiva
                            Rectangle {
                                visible: tab.active
                                anchors.fill: bgTab; anchors.topMargin: 2; anchors.bottomMargin: -1.5
                                radius: P.rL
                                color: Qt.rgba(0.05, 0.1, 0.22, P.dark ? 0.35 : 0.09)
                            }
                            Rectangle {
                                id: bgTab
                                anchors.fill: parent
                                anchors.topMargin: 1; anchors.bottomMargin: 4
                                anchors.leftMargin: 2; anchors.rightMargin: 2
                                radius: P.rM
                                color: tab.active ? P.toolbar : tma.containsMouse ? P.tabHover : "transparent"
                                Behavior on color { ColorAnimation { duration: P.rapido } }
                            }
                            // separatore tra schede non attive
                            Rectangle {
                                anchors.right: parent.right
                                anchors.verticalCenter: parent.verticalCenter
                                width: 1; height: 18
                                color: P.sep
                                visible: !tab.active && tab.index + 1 !== win.current && !tma.containsMouse
                            }
                            MouseArea {
                                id: tma
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                                // trascinando una scheda si sposta la finestra: con tante schede la striscia vuota non c'è più
                                onPressed: m => { if (ownButtons && !win.full && m.button === Qt.LeftButton) cometa.moveWindow(); }
                                onClicked: m => m.button === Qt.MiddleButton ? win.closeTab(tab.index) : win.current = tab.index
                            }
                            // icona: rotellina mentre carica, poi favicon
                            Item {
                                id: ico
                                x: 14; width: 16; height: 16
                                anchors.verticalCenter: parent.verticalCenter
                                readonly property bool loading: tab.page && tab.page.view.loading && !tab.page.home
                                Ic {
                                    anchors.centerIn: parent; size: 16
                                    visible: !ico.loading && !fi.visible
                                    d: torMode ? P.onion : tab.privat ? P.mask : P.globe
                                    color: torMode ? "#7CC8FF" : tab.privat ? "#B9A6FF" : P.muted
                                }
                                Image {
                                    id: fi
                                    anchors.fill: parent
                                    sourceSize: Qt.size(32, 32)
                                    source: tab.page && !tab.page.home ? tab.page.view.icon : ""
                                    visible: !ico.loading && status === Image.Ready && source.toString() !== ""
                                }
                                Rectangle {
                                    anchors.fill: parent
                                    visible: ico.loading
                                    radius: width / 2
                                    color: "transparent"
                                    border.width: 2
                                    border.color: P.alpha(P.accent, 0.22)
                                    Rectangle { width: 6; height: 6; radius: height / 2; color: P.comet; x: parent.width / 2 - 3; y: -2 }
                                    RotationAnimator on rotation { from: 0; to: 360; duration: 850; loops: Animation.Infinite; running: ico.loading }
                                }
                            }
                            Text {
                                x: 38
                                width: parent.width - 38 - (closeBtn.visible ? 30 : 12)
                                anchors.verticalCenter: parent.verticalCenter
                                text: tab.page ? tab.page.title : ""
                                elide: Text.ElideRight
                                font.family: P.ui; font.pixelSize: P.tVoce
                                font.weight: tab.active ? Font.DemiBold : Font.Medium
                                color: tab.active ? P.ink : P.muted
                            }
                            Rectangle {
                                id: closeBtn
                                visible: tab.active || tma.containsMouse || cma.containsMouse
                                width: 22; height: 22; radius: height / 2
                                anchors.right: parent.right; anchors.rightMargin: 8
                                anchors.verticalCenter: parent.verticalCenter
                                color: cma.containsMouse ? P.tabHover : "transparent"
                                Ic { anchors.centerIn: parent; d: P.close; size: 13; stroke: 2.2; color: P.muted }
                                MouseArea { id: cma; anchors.fill: parent; hoverEnabled: true; onClicked: win.closeTab(tab.index) }
                            }
                        }
                    }
                    Item {
                        width: 40; height: 37
                        RoundBtn {
                            size: 30; icon: P.plus
                            anchors.centerIn: parent
                            anchors.verticalCenterOffset: -2
                            tip: "Nuova scheda (Ctrl+T)"
                            onClicked: { win.newTab("", false); win.focusAddress(); }
                        }
                    }
                }
            }
        }

        // ── barra degli strumenti ──
        Rectangle {
            Layout.fillWidth: true
            id: toolStrip
            Layout.preferredHeight: win.chromeShown ? 50 : 0
            Behavior on Layout.preferredHeight { NumberAnimation { duration: P.breve; easing.type: Easing.OutCubic } }
            visible: Layout.preferredHeight > 0
            clip: true
            color: "transparent"
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10; anchors.rightMargin: 10
                spacing: 2

                RoundBtn { icon: P.back; enabled: win.cur && win.cur.view.canGoBack; tip: "Indietro"; onClicked: win.cur.view.goBack() }
                RoundBtn { icon: P.fwd; enabled: win.cur && win.cur.view.canGoForward; tip: "Avanti"; onClicked: win.cur.view.goForward() }
                RoundBtn {
                    icon: win.cur && win.cur.view.loading && !win.cur.home ? P.stop : P.reload
                    enabled: win.cur && !win.cur.home
                    tip: "Ricarica (Ctrl+R)"
                    onClicked: win.cur.view.loading ? win.cur.view.stop() : win.cur.view.reload()
                }

                // ── barra degli indirizzi ──
                Item { Layout.fillWidth: true; Layout.minimumWidth: 6; Layout.horizontalStretchFactor: 1 }
                Rectangle {
                    id: bar
                    Layout.fillWidth: true; Layout.horizontalStretchFactor: 40
                    Layout.maximumWidth: 760
                    Layout.preferredHeight: 38
                    radius: P.rL
                    color: address.activeFocus ? P.toolbar : (barma.containsMouse ? P.fieldHover : P.field)
                    border.width: address.activeFocus ? 2 : 0
                    border.color: P.accent
                    Behavior on color { ColorAnimation { duration: P.breve } }
                    MouseArea { id: barma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }

                    // protezione: scudo e numero di cose bloccate, dentro la capsula
                    Rectangle {
                        id: shieldBtn
                        x: 4; anchors.verticalCenter: parent.verticalCenter
                        height: 30; radius: height / 2
                        width: shRow.implicitWidth + 18
                        visible: !!win.cur && !win.cur.home
                        readonly property bool on: win.cur ? (cometa.blockTrackers && cometa.shieldOn(win.cur.host)) : true
                        readonly property int n: win.cur && !win.cur.home ? win.cur.blocked : 0
                        color: shma.containsMouse || shieldPop.opened ? P.alpha(on ? P.shieldTone : P.ink, 0.2) : on && n > 0 ? P.alpha(P.shieldTone, 0.13) : "transparent"
                        Behavior on color { ColorAnimation { duration: P.breve } }
                        Row {
                            id: shRow
                            anchors.centerIn: parent; spacing: 5
                            Ic { anchors.verticalCenter: parent.verticalCenter; d: shieldBtn.on ? P.shieldCheck : P.shieldOff; size: 17; stroke: 2.1; color: shieldBtn.on ? P.shieldTone : P.subtle }
                            Text { anchors.verticalCenter: parent.verticalCenter; visible: shieldBtn.on && shieldBtn.n > 0; text: shieldBtn.n > 999 ? "999+" : shieldBtn.n; font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.Bold; color: P.dark ? "#FFB56B" : P.shieldDark }
                        }
                        MouseArea { id: shma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: shieldPop.toggle() }
                        Tip { visible: shma.containsMouse && !shieldPop.opened
                            text: shieldBtn.on ? "Protezione attiva · " + shieldBtn.n + " bloccati" : "Protezione spenta su questo sito" }
                    }

                    // caricamento: una cometa che corre sul bordo della capsula
                    Item {
                        id: run
                        readonly property bool on: !!win.cur && win.cur.view.loading && !win.cur.home
                        anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 18
                        opacity: on ? 1 : 0; visible: opacity > 0
                        Behavior on opacity { NumberAnimation { duration: P.medio } }
                        Rectangle {
                            anchors.bottom: parent.bottom; anchors.bottomMargin: -1
                            height: 3; radius: height / 2
                            width: win.cur ? parent.width * Math.max(0.08, win.cur.view.loadProgress / 100) : 0
                            Behavior on width { enabled: run.on; NumberAnimation { duration: P.medio; easing.type: Easing.OutCubic } }
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: P.alpha(P.accent, 0) }
                                GradientStop { position: 0.6; color: P.accent }
                                GradientStop { position: 1; color: P.comet }
                            }
                            Rectangle { anchors.right: parent.right; anchors.rightMargin: -4; anchors.verticalCenter: parent.verticalCenter; width: 14; height: 14; radius: height / 2; color: P.alpha(P.comet, 0.22) }
                            Rectangle { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; width: 7; height: 7; radius: height / 2; color: P.comet }
                        }
                    }

                    // stato della connessione
                    Item {
                        id: siteIcon
                        anchors.left: shieldBtn.visible ? shieldBtn.right : parent.left; anchors.leftMargin: shieldBtn.visible ? 6 : 14; width: 18; height: parent.height
                        visible: address.activeFocus || !win.cur || win.cur.home
                        Ic {
                            anchors.centerIn: parent
                            size: 16
                            color: P.subtle
                            d: P.search
                        }
                    }

                    TextField {
                        id: address
                        anchors.left: siteIcon.right; anchors.leftMargin: 8
                        anchors.right: starBtn.visible ? starBtn.left : parent.right; anchors.rightMargin: 6
                        anchors.verticalCenter: parent.verticalCenter
                        height: parent.height
                        background: null
                        leftPadding: 0; rightPadding: 4
                        verticalAlignment: TextInput.AlignVCenter
                        font.family: P.ui; font.pixelSize: P.tTesto
                        color: P.ink
                        selectionColor: P.alpha(P.accent, 0.3)
                        selectedTextColor: P.ink
                        placeholderText: "Cerca con " + win.engineName + " o scrivi un indirizzo"
                        placeholderTextColor: P.subtle
                        inputMethodHints: Qt.ImhUrlCharactersOnly | Qt.ImhNoAutoUppercase
                        property bool editing: false
                        function sync() {
                            if (activeFocus && editing) return;
                            const p = win.cur;
                            text = !p || p.home ? "" : p.urlText;
                        }
                        Connections { target: win.cur ? win.cur.view : null; function onUrlChanged() { address.editing = false; address.sync(); } }
                        onActiveFocusChanged: if (!activeFocus) { editing = false; sync(); suggest.close(); }
                        onTextEdited: { editing = true; suggest.update(text); }
                        onAccepted: { const t = (suggest.opened && suggest.sel >= 0) ? suggest.model[suggest.sel].url : text; suggest.close(); editing = false; win.go(t); }
                        Keys.onDownPressed: if (suggest.opened) suggest.sel = Math.min(suggest.sel + 1, suggest.model.length - 1)
                        Keys.onUpPressed: if (suggest.opened) suggest.sel = Math.max(suggest.sel - 1, -1)
                        Keys.onEscapePressed: { editing = false; sync(); suggest.close(); if (win.cur) win.cur.view.forceActiveFocus(); }
                        // il testo vero si vede solo mentre scrivi
                        opacity: activeFocus || !win.cur || win.cur.home ? 1 : 0.001
                    }

                    // quando non scrivi: solo il sito, al centro, col lucchetto. L'indirizzo intero torna con un clic
                    Row {
                        anchors.centerIn: parent
                        visible: !address.activeFocus && !!win.cur && !win.cur.home
                        spacing: 7
                        Ic {
                            anchors.verticalCenter: parent.verticalCenter; size: 14; stroke: 2.2
                            d: win.cur && win.cur.secure ? P.lock : P.unlock
                            color: win.cur && win.cur.secure ? P.subtle : P.warn
                        }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            width: Math.min(implicitWidth, bar.width - 200)
                            elide: Text.ElideMiddle; textFormat: Text.PlainText
                            font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold
                            color: P.ink
                            text: win.cur ? (win.cur.host.replace(/^www\./, "") || win.cur.urlText) : ""
                        }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            visible: !!win.cur && !win.cur.secure && win.cur.urlText.startsWith("http:")
                            text: "Non sicuro"; font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.Bold; color: P.warn
                        }
                    }
                    // Tor: la versione .onion del sito, quando c'è
                    Rectangle {
                        visible: torMode && !!win.cur && win.cur.onion !== "" && !address.activeFocus
                        anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter
                        height: 30; width: onT.implicitWidth + 26; radius: height / 2; color: onM.containsMouse ? "#4B9BFF" : "#2F86FF"
                        Text { id: onT; anchors.centerIn: parent; text: "Passa a .onion"; font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.Bold; color: "white" }
                        MouseArea { id: onM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.cur.go(win.cur.onion) }
                    }
                    // preferito
                    Rectangle {
                        id: starBtn
                        anchors.right: parent.right; anchors.rightMargin: 4
                        anchors.verticalCenter: parent.verticalCenter
                        width: 30; height: 30; radius: height / 2
                        visible: win.cur && !win.cur.home && !win.cur.privat
                        readonly property bool fav: { cometa.favorites; return win.cur ? cometa.isFavorite(win.cur.urlText) : false; }
                        color: stma.containsMouse ? P.tabHover : "transparent"
                        Ic { anchors.centerIn: parent; d: P.star; size: 16; filled: starBtn.fav; color: starBtn.fav ? P.accent : P.subtle; stroke: 1.8 }
                        MouseArea { id: stma; anchors.fill: parent; hoverEnabled: true; onClicked: cometa.toggleFavorite(win.cur.urlText, win.cur.title) }
                    }
                }

                Item { Layout.fillWidth: true; Layout.minimumWidth: 6; Layout.horizontalStretchFactor: 1 }

                RoundBtn { id: torBtn; visible: torMode; icon: P.onion; tip: torPop.item && torPop.item.opened ? "" : "Percorso, sicurezza e nuova identità"; onClicked: torPop.item.toggle() }
                RoundBtn {
                    visible: !torMode
                    icon: P.mask
                    tip: "Nuova scheda privata (Ctrl+Maiusc+N)"
                    onClicked: { win.newTab("", true); win.focusAddress(); }
                }
                RoundBtn {
                    id: dlBtn
                    icon: P.down
                    visible: downloads.count > 0
                    tip: "Scaricamenti"
                    onClicked: dlPop.toggle()
                }
                RoundBtn { id: menuBtn; icon: P.menu; tip: "Menu"; onClicked: menuPop.toggle() }
            }
        }

        // ── barra dei preferiti: solo quando non stanno già nella nuova scheda ──
        Rectangle {
            id: favBar
            Layout.fillWidth: true
            Layout.preferredHeight: visible ? 34 : 0
            visible: !win.full && win.cur && win.cur.home && !win.cur.privat && cometa.favorites.length > (cometa.ntp.siti ? 12 : 0)
            color: "transparent"
            Row {
                x: 10
                anchors.verticalCenter: parent.verticalCenter
                anchors.verticalCenterOffset: -2
                spacing: 2
                Repeater {
                    model: cometa.favorites.slice(0, 40)        // importandoli possono essere migliaia: gli altri si trovano con Ctrl+K
                    Rectangle {
                        required property var modelData
                        height: 26; radius: P.rS
                        width: Math.min(180, fr.implicitWidth + 18)
                        color: fbma.containsMouse ? P.tabHover : "transparent"
                        Row {
                            id: fr
                            x: 9; spacing: 7
                            anchors.verticalCenter: parent.verticalCenter
                            Item {
                                width: 14; height: 14
                                anchors.verticalCenter: parent.verticalCenter
                                readonly property var si: siteIcons.get(modelData.url, siteIcons.rev)
                                Image { id: ffi; anchors.fill: parent; sourceSize: Qt.size(28, 28); source: parent.si.src || ("image://favicon/" + modelData.url); smooth: true; mipmap: true; visible: status === Image.Ready && implicitWidth > 1 }
                                Ic { anchors.centerIn: parent; size: 14; d: P.globe; color: P.subtle; visible: !ffi.visible }
                            }
                            Text { textFormat: Text.PlainText; text: modelData.title; font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.Medium; color: P.ink; elide: Text.ElideRight; width: Math.min(implicitWidth, 140) }
                        }
                        MouseArea { id: fbma; anchors.fill: parent; hoverEnabled: true; onClicked: win.go(modelData.url) }
                    }
                }
            }
        }

        // ── richiesta di permesso ──
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: win.permission ? 56 : 0
            visible: Layout.preferredHeight > 0
            clip: true
            color: "transparent"
            Behavior on Layout.preferredHeight { NumberAnimation { duration: P.breve; easing.type: Easing.OutCubic } }
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 14
                spacing: 12
                Rectangle {
                    width: 34; height: 34; radius: P.rS; color: P.alpha(P.accent, 0.12)
                    Ic { anchors.centerIn: parent; size: 18; color: P.accent; d: win.permission ? win.featureText(win.permission.feature).i : P.shield }
                }
                Text {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    textFormat: Text.StyledText
                    font.family: P.ui; font.pixelSize: P.tTesto; color: P.ink
                    text: win.permission ? "<b>" + win.permission.host + "</b> " + win.featureText(win.permission.feature).t : ""
                }
                Pill { label: "Blocca"; onClicked: win.answerPermission(false) }
                Pill { label: "Consenti"; primary: true; onClicked: win.answerPermission(true) }
            }
        }

        // ── pagine: dentro una "carta" arrotondata, staccata dai bordi ──
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: win.full ? 0 : 8
            Layout.rightMargin: win.full ? 0 : 8
            Layout.bottomMargin: win.full ? 0 : 8
            Layout.topMargin: win.full ? 0 : 1
            // ombra morbida sotto la carta
            Rectangle {
                visible: !win.full
                anchors.fill: parent; anchors.topMargin: 2; anchors.bottomMargin: -3; anchors.leftMargin: -1; anchors.rightMargin: -1
                radius: P.rM
                color: Qt.rgba(0.04, 0.09, 0.2, P.dark ? 0.5 : 0.10)
            }
            // forma della carta, usata come maschera per arrotondare la pagina
            Rectangle { id: cardMask; anchors.fill: parent; radius: P.rM; visible: false; layer.enabled: true; layer.smooth: true }
            Item {
                id: card
                anchors.fill: parent
                layer.enabled: !win.full
                layer.smooth: true
                layer.effect: MultiEffect {
                    maskEnabled: true
                    maskSource: cardMask
                    maskThresholdMin: 0.5
                    maskSpreadAtMin: 1.0
                }
            Repeater {
                id: pages
                model: tabs
                delegate: TabPage {
                    required property int index
                    required property var model
                    startUrl: model.startUrl
                    privat: model.privat
                    asleep: model.asleep
                    oldTitle: model.oldTitle
                    anchors.fill: parent
                    browser: win
                    visible: index === win.current
                }
            }

            // trova nella pagina
            Rectangle {
                visible: win.finding
                anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 14
                width: 340; height: 46; radius: height / 2
                color: P.card
                border.width: 1; border.color: P.line
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 6
                    spacing: 4
                    Ic { d: P.search; size: 16; color: P.subtle }
                    TextField {
                        id: findField
                        Layout.fillWidth: true
                        background: null
                        font.family: P.ui; font.pixelSize: P.tTesto; color: P.ink
                        placeholderText: "Trova nella pagina"
                        placeholderTextColor: P.subtle
                        onTextChanged: if (win.cur) win.cur.view.findText(text)
                        onAccepted: if (win.cur) win.cur.view.findText(text)
                        Keys.onEscapePressed: { win.finding = false; if (win.cur) win.cur.view.findText(""); }
                    }
                    Text { id: findCount; font.family: P.ui; font.pixelSize: P.tNota; color: P.subtle }
                    RoundBtn { size: 32; icon: P.back; rotation: 90; onClicked: if (win.cur) win.cur.view.findText(findField.text, WebEngineView.FindBackward) }
                    RoundBtn { size: 32; icon: P.fwd; rotation: 90; onClicked: if (win.cur) win.cur.view.findText(findField.text) }
                    RoundBtn { size: 32; icon: P.close; onClicked: { win.finding = false; if (win.cur) win.cur.view.findText(""); } }
                }
            }

                Rectangle {
                    visible: !win.full
                    anchors.fill: parent
                    radius: P.rM
                    color: "transparent"
                    border.width: 1
                    border.color: P.dark ? Qt.rgba(1, 1, 1, 0.08) : Qt.rgba(0.05, 0.1, 0.2, 0.08)
                }
            }
        }
    }

    // ── ricerca rapida (Ctrl+K): schede aperte, preferiti, cronologia e comandi ──
    Popup {
        id: quick
        property var items: []
        property int sel: 0
        function show() { pq.text = ""; refresh(); open(); pq.forceActiveFocus(); }
        function refresh() {
            const t = pq.text.trim().toLowerCase();
            const out = [];
            const cmds = [
                { k: "cmd", t: "Nuova scheda", d: "Ctrl+T", i: P.plus, run: () => { win.newTab("", false); win.focusAddress(); } },
                { k: "cmd", t: torMode ? "Nuova identità" : "Finestra Tor", d: "Tor", i: P.onion, run: () => { if (torMode) win.identity(); else cometa.openTor(""); } },
                { k: "cmd", t: "Nuova scheda privata", d: "Ctrl+Maiusc+N", i: P.mask, run: () => { win.newTab("", true); win.focusAddress(); } },
                { k: "cmd", t: cometa.theme === "scuro" ? "Tema chiaro" : "Tema scuro", d: "Aspetto", i: P.palette, run: () => cometa.theme = cometa.theme === "scuro" ? "chiaro" : "scuro" },
                { k: "cmd", t: "Riapri la scheda chiusa", d: "Ctrl+Maiusc+T", i: P.reload, run: () => { if (win.closedTabs.length) win.newTab(win.closedTabs.pop(), false); } },
                { k: "cmd", t: "Trova nella pagina", d: "Ctrl+F", i: P.search, run: () => { win.finding = true; findField.forceActiveFocus(); } },
                { k: "cmd", t: "Impostazioni", d: "Menu", i: P.menu, run: () => menuPop.open() },
                { k: "cmd", t: "Cancella cronologia", d: "Privacy", i: P.trash, run: () => cometa.clearHistory() }
            ];
            for (let i = 0; i < pages.count; i++) {
                const p = pages.itemAt(i);
                if (!p || p.home) continue;
                if (t === "" || p.title.toLowerCase().indexOf(t) >= 0 || p.urlText.toLowerCase().indexOf(t) >= 0)
                    out.push({ k: "tab", t: p.title, d: "Scheda aperta · " + p.host, i: P.globe, idx: i });
            }
            for (const c of cmds) if (t === "" || c.t.toLowerCase().indexOf(t) >= 0) out.push(c);
            if (t !== "") {
                for (const h of cometa.suggest(t)) out.push({ k: "url", t: h.title || h.url, d: h.url, i: h.fav ? P.star : P.globe, url: h.url });
                out.push({ k: "url", t: "Cerca \"" + pq.text.trim() + "\"", d: win.engineName, i: P.search, url: cometa.toUrl(pq.text) });
            }
            items = out.slice(0, 9);
            sel = 0;
        }
        function run(it) {
            close();
            if (!it) return;
            if (it.k === "tab") win.current = it.idx;
            else if (it.k === "url") win.go(it.url);
            else it.run();
        }
        parent: Overlay.overlay
        x: (win.width - width) / 2
        y: 90
        width: Math.min(620, win.width - 40)
        padding: 8
        modal: true
        Overlay.modal: Rectangle { color: Qt.rgba(0.02, 0.04, 0.1, 0.28) }
        background: Card { }
        contentItem: Column {
            spacing: 4
            Item {
                width: quick.availableWidth; height: 48
                Ic { x: 14; anchors.verticalCenter: parent.verticalCenter; d: P.search; size: 19; color: P.subtle }
                TextField {
                    id: pq
                    anchors.fill: parent
                    leftPadding: 44
                    background: null
                    font.family: P.ui; font.pixelSize: P.tCapo
                    color: P.ink
                    placeholderText: "Cerca schede, preferiti, cronologia o comandi"
                    placeholderTextColor: P.subtle
                    selectionColor: P.alpha(P.accent, 0.3)
                    onTextEdited: quick.refresh()
                    onAccepted: quick.run(quick.items[quick.sel])
                    Keys.onDownPressed: quick.sel = Math.min(quick.sel + 1, quick.items.length - 1)
                    Keys.onUpPressed: quick.sel = Math.max(quick.sel - 1, 0)
                    Keys.onEscapePressed: quick.close()
                }
            }
            Rectangle { width: quick.availableWidth; height: 1; color: P.line }
            Repeater {
                model: quick.items
                Rectangle {
                    required property var modelData
                    required property int index
                    width: quick.availableWidth; height: 46; radius: P.rS
                    color: index === quick.sel ? P.alpha(P.accent, P.dark ? 0.22 : 0.1) : plma.containsMouse ? P.hover : "transparent"
                    Rectangle {
                        x: 10; anchors.verticalCenter: parent.verticalCenter
                        width: 30; height: 30; radius: P.rS
                        color: modelData.k === "cmd" ? P.alpha(P.accent, 0.12) : P.alpha(P.ink, 0.06)
                        Ic { anchors.centerIn: parent; d: modelData.i; size: 15; color: modelData.k === "cmd" ? P.accent : P.muted; filled: modelData.i === P.star }
                    }
                    Text { x: 52; width: parent.width - 220; anchors.verticalCenter: parent.verticalCenter; text: modelData.t; elide: Text.ElideRight; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold; color: P.ink }
                    Text { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, 200); horizontalAlignment: Text.AlignRight; text: modelData.d; elide: Text.ElideMiddle; font.family: P.ui; font.pixelSize: P.tNota; color: P.subtle }
                    MouseArea { id: plma; anchors.fill: parent; hoverEnabled: true; onClicked: quick.run(modelData) }
                }
            }
            Text {
                visible: quick.items.length === 0
                width: quick.availableWidth; height: 40
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                text: "Nessun risultato"; font.family: P.ui; font.pixelSize: P.tVoce; color: P.subtle
            }
        }
    }

    // ── suggerimenti della barra degli indirizzi ──
    Popup {
        id: suggest
        property var model: []
        property int sel: -1
        function update(t) {
            model = cometa.suggest(t);
            sel = -1;
            if (model.length > 0 && address.activeFocus) open(); else close();
        }
        parent: bar
        y: bar.height + 6
        width: bar.width
        padding: 6
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
        focus: false
        background: Rectangle { radius: P.rL; color: P.card; border.width: 1; border.color: P.line
            Rectangle { z: -1; anchors.fill: parent; anchors.topMargin: 8; anchors.margins: -3; radius: P.rXl; color: Qt.rgba(0.05, 0.12, 0.25, 0.08) } }
        contentItem: Column {
            Repeater {
                model: suggest.model
                Rectangle {
                    required property var modelData
                    required property int index
                    width: suggest.availableWidth; height: 44; radius: P.rS
                    color: index === suggest.sel || sgma.containsMouse ? P.hover : "transparent"
                    Ic { x: 14; anchors.verticalCenter: parent.verticalCenter; size: 16; d: modelData.fav ? P.star : P.globe; color: modelData.fav ? "#F2A40C" : P.subtle; filled: modelData.fav }
                    Column {
                        x: 44; width: parent.width - 56
                        anchors.verticalCenter: parent.verticalCenter
                        Text { textFormat: Text.PlainText; width: parent.width; elide: Text.ElideRight; text: modelData.title || modelData.url; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold; color: P.ink }
                        Text { width: parent.width; elide: Text.ElideRight; text: modelData.url; font.family: P.ui; font.pixelSize: P.tNota; color: P.subtle }
                    }
                    MouseArea { id: sgma; anchors.fill: parent; hoverEnabled: true; onClicked: { suggest.close(); win.go(modelData.url); } }
                }
            }
        }
    }

    Loader {
        id: torPop
        active: torMode
        sourceComponent: TorPanel {
            parent: torBtn; x: torBtn.width - width; y: torBtn.height + 10
            host: win.cur && !win.cur.home ? win.cur.host : ""
            onCircuit: win.newCircuit()
            onIdentity: win.identity()
            onLevelChanged: if (win.cur && !win.cur.home) win.cur.view.reload()
        }
    }

    // ── pannello della protezione ──
    Popup {
        id: shieldPop
        property double shut: 0
        function toggle() { if (Date.now() - shut > 250) open(); }   // ricliccare il pulsante lo chiude
        onAboutToHide: shut = Date.now()
        focus: true                 // cosi' Esc li chiude
        parent: shieldBtn
        x: -4
        y: shieldBtn.height + 8
        width: 340
        padding: 0
        property bool details: false
        onClosed: details = false
        readonly property string host: win.cur ? win.cur.host : ""
        readonly property bool on: cometa.blockTrackers && cometa.shieldOn(host)
        background: Card { }
        contentItem: Column {
            Item {
                width: shieldPop.width; height: 74
                Rectangle {
                    x: 16; anchors.verticalCenter: parent.verticalCenter; width: 42; height: 42; radius: P.rM
                    color: P.alpha(shieldPop.on ? P.shieldTone : P.ink, shieldPop.on ? 0.15 : 0.08)
                    Ic { anchors.centerIn: parent; size: 22; d: shieldPop.on ? P.shieldCheck : P.shieldOff; color: shieldPop.on ? P.shieldTone : P.subtle }
                }
                Column {
                    x: 70; width: parent.width - 150; anchors.verticalCenter: parent.verticalCenter; spacing: 1
                    Text { width: parent.width; elide: Text.ElideMiddle; text: shieldPop.host.replace(/^www\./, ""); font.family: P.ui; font.pixelSize: P.tCapo; font.weight: Font.Bold; color: P.ink }
                    Text { text: shieldPop.on ? "Protezione attiva" : "Protezione spenta"; font.family: P.ui; font.pixelSize: P.tNota; color: P.muted }
                }
                Toggle {
                    anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter
                    checked: shieldPop.on; enabled: cometa.blockTrackers
                    onToggled: v => { cometa.setShield(shieldPop.host, v); if (win.cur) win.cur.view.reload(); }
                }
            }
            // quanti ne ha fermati: il pianeta con il numero, e un puntino per ogni sito bloccato che gli gira attorno
            Item {
                width: shieldPop.width; height: 168
                Rectangle { x: 14; width: parent.width - 28; height: 160; radius: P.rL; color: shieldPop.on ? P.alpha(P.shieldTone, P.dark ? 0.12 : 0.08) : P.alpha(P.ink, 0.05) }
                Item {
                    x: 26; y: 16; width: 128; height: 128
                    Rectangle { anchors.fill: parent; radius: 64; color: "transparent"; border.width: 1.5; border.color: P.alpha(P.ink, 0.13) }
                    Rectangle {
                        anchors.centerIn: parent; width: 84; height: 84; radius: height / 2
                        gradient: Gradient { GradientStop { position: 0; color: shieldPop.on ? "#FFB347" : P.subtle } GradientStop { position: 1; color: shieldPop.on ? "#F0650F" : P.muted } }
                        Text { anchors.centerIn: parent; text: win.cur ? win.cur.blocked : 0; font.family: P.display; font.pixelSize: win.cur && win.cur.blocked > 999 ? 26 : 34; font.weight: Font.Bold; color: "white" }
                    }
                    Item {
                        anchors.fill: parent
                        RotationAnimator on rotation { from: 0; to: 360; duration: 26000; loops: Animation.Infinite; running: shieldPop.opened && !P.fermo }
                        Repeater {
                            model: win.cur ? Math.min(12, win.cur.blockedList.length) : 0
                            Rectangle {
                                required property int index
                                readonly property real a: index / Math.max(1, Math.min(12, win.cur ? win.cur.blockedList.length : 1)) * 2 * Math.PI
                                width: 9 + index % 3 * 2; height: width; radius: width / 2
                                x: 64 + 63 * Math.cos(a) - width / 2; y: 64 + 63 * Math.sin(a) - height / 2
                                color: [P.accent, P.comet, "#6CC4FF"][index % 3]
                            }
                        }
                    }
                }
                Column {
                    x: 168; width: parent.width - 168 - 26; y: (160 - height) / 2; spacing: 8
                    Text { width: parent.width; wrapMode: Text.WordWrap; text: win.cur && win.cur.blocked > 0 ? "tracker e pubblicità fermati qui" : "Qui niente da fermare"; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold; color: P.ink }
                    Pill { id: chev; small: true; visible: !!win.cur && win.cur.blockedList.length > 0; label: shieldPop.details ? "Nascondi" : "Vedi quali"; onClicked: shieldPop.details = !shieldPop.details }
                }
            }
            // elenco dei domini bloccati
            Rectangle {
                visible: shieldPop.details
                width: shieldPop.width - 28; x: 14
                height: Math.min(180, list.contentHeight + 12)
                radius: P.rM
                color: P.field
                ListView {
                    id: list
                    anchors.fill: parent; anchors.margins: 6
                    clip: true
                    model: win.cur ? win.cur.blockedList : []
                    delegate: Text {
                        required property var modelData
                        width: list.width; height: 24
                        leftPadding: 8
                        verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                        text: modelData
                        font.family: "JetBrains Mono"; font.pixelSize: P.tNota
                        color: P.muted
                    }
                }
            }
            Rectangle { width: shieldPop.width - 28; x: 14; height: 1; color: P.line; visible: true }
            Column {
                x: 14; width: shieldPop.width - 28
                topPadding: 6; bottomPadding: 10
                InfoRow {
                    icon: win.cur && win.cur.secure ? P.lock : P.unlock
                    tone: win.cur && win.cur.secure ? P.good : P.warn
                    label: win.cur && win.cur.secure ? "Connessione cifrata" : "Connessione non cifrata"
                    detail: win.cur && win.cur.secure ? "Nessuno sulla rete può leggere la pagina" : "Evita di scrivere password qui"
                }
                InfoRow { icon: P.cookie; tone: P.accent; label: "Cookie di terze parti bloccati"; detail: "I siti non possono riconoscerti altrove" }
                InfoRow { icon: P.eye; tone: P.violet; label: "Do Not Track e GPC attivi"; detail: "Chiedi ai siti di non vendere i tuoi dati" }
            }
        }
    }

    // ── menu e impostazioni ──
    Popup {
        id: menuPop
        property double shut: 0
        function toggle() { if (Date.now() - shut > 250) open(); }   // ricliccare il pulsante lo chiude
        onAboutToHide: shut = Date.now()
        focus: true                 // cosi' Esc li chiude
        parent: menuBtn
        x: menuBtn.width - width
        y: menuBtn.height + 10
        width: 364
        padding: 16
        background: Card { }
        contentItem: Flickable {
            implicitHeight: Math.min(mcol.height, win.height - 140)
            contentHeight: mcol.height; clip: true
            interactive: contentHeight > height; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: mcol
            width: parent.width
            spacing: 2
            Text { text: "Cometa"; font.family: P.display; font.pixelSize: P.tPagina; font.weight: Font.DemiBold; color: P.ink; leftPadding: 4 }
            Text { text: "Il browser di Orbita · " + cometa.trackerCount.toLocaleString(Qt.locale("it_IT"), "f", 0) + " tracker in lista"; font.family: P.ui; font.pixelSize: P.tVoce; color: P.muted; leftPadding: 4; bottomPadding: 10 }
            SettingRow { label: "Blocca tracker e pubblicità"; checked: cometa.blockTrackers; onToggled: v => cometa.blockTrackers = v }
            SettingRow { label: "HTTPS sempre"; checked: cometa.httpsOnly; onToggled: v => cometa.httpsOnly = v }
            SettingRow { visible: !torMode; label: "Cancella i dati alla chiusura"; checked: cometa.clearOnExit; onToggled: v => cometa.clearOnExit = v }
            SettingRow { visible: !torMode; label: "Tema scuro"; checked: cometa.theme === "scuro"; onToggled: v => cometa.theme = v ? "scuro" : "chiaro" }
            Item { width: 1; height: 8 }
            Text { visible: !torMode; text: "Motore di ricerca"; font.family: P.ui; font.pixelSize: P.tVoce; font.weight: Font.Bold; color: P.subtle; leftPadding: 4; bottomPadding: 4 }
            Flow {
                visible: !torMode
                width: parent.width; spacing: 4
                Repeater {
                    model: [["duckduckgo", "DuckDuckGo"], ["startpage", "Startpage"], ["brave", "Brave"], ["google", "Google"]]
                    Pill {
                        required property var modelData
                        label: modelData[1]; small: true
                        primary: cometa.searchEngine === modelData[0]
                        onClicked: cometa.searchEngine = modelData[0]
                    }
                }
            }
            Item { width: 1; height: 10 }
            Rectangle { width: parent.width; height: 1; color: P.line }
            Item {
                width: parent.width; height: 40
                visible: !!win.cur && !win.cur.home
                Text { x: 10; anchors.verticalCenter: parent.verticalCenter; text: "Grandezza della pagina"; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.Medium; color: P.ink }
                Row {
                    anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                    RoundBtn { size: 30; icon: "M5 12h14"; onClicked: win.cur.view.zoomFactor = Math.max(0.3, win.cur.view.zoomFactor - 0.1) }
                    Text { width: 44; height: 30; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: win.cur ? Math.round(win.cur.view.zoomFactor * 100) + "%" : ""; font.family: P.ui; font.pixelSize: P.tVoce; font.weight: Font.Bold; color: P.ink }
                    RoundBtn { size: 30; icon: P.plus; onClicked: win.cur.view.zoomFactor = Math.min(3, win.cur.view.zoomFactor + 0.1) }
                }
            }
            MenuRow { visible: !torMode; icon: P.onion; label: "Finestra Tor"; keys: ""; onClicked: { menuPop.close(); cometa.openTor(""); } }
            MenuRow { visible: torMode; icon: P.reload; label: "Nuova identità"; keys: "Ctrl+Maiusc+U"; onClicked: { menuPop.close(); win.identity(); } }
            MenuRow { visible: !torMode; icon: P.mask; label: "Nuova scheda privata"; keys: "Ctrl+Maiusc+N"; onClicked: { menuPop.close(); win.newTab("", true); win.focusAddress(); } }
            MenuRow { icon: P.sparkle; label: "Ricerca rapida"; keys: "Ctrl+K"; onClicked: { menuPop.close(); quick.show(); } }
            MenuRow { icon: P.search; label: "Trova nella pagina"; keys: "Ctrl+F"; onClicked: { menuPop.close(); win.finding = true; findField.forceActiveFocus(); } }
            MenuRow { visible: !torMode && !!win.cur && !win.cur.home; icon: "M7 8.5V3.5h10v5M7 17H5a2 2 0 0 1-2-2v-4.500a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2V15a2 2 0 0 1-2 2h-2M7 14h10v6.500H7z"; label: "Stampa"; keys: "Ctrl+P"; onClicked: { menuPop.close(); win.stampa(); } }
            MenuRow { visible: !torMode; icon: P.star; label: importa.esito || "Importa i preferiti"; onClicked: { importa.esito = ""; importa.open(); } }
            MenuRow { visible: !torMode; icon: P.trash; label: "Cancella cronologia e cookie"; onClicked: { cometa.clearHistory(); cometa.clearCookies(); menuPop.close(); } }
        }
        }
    }

    FileDialog {
        id: importa
        property string esito: ""
        title: "Scegli i preferiti esportati dall'altro browser"
        nameFilters: ["Preferiti (*.html *.htm Bookmarks)", "Tutti i file (*)"]
        onAccepted: { const n = cometa.importFavorites(selectedFile.toString()); esito = n < 0 ? "Non ci sono preferiti in questo file" : n === 0 ? "Li avevi già tutti" : n === 1 ? "Importato un preferito" : "Importati " + n + " preferiti"; }
    }

    // ── scaricamenti ──
    Popup {
        id: dlPop
        property double shut: 0
        function toggle() { if (Date.now() - shut > 250) open(); }   // ricliccare il pulsante lo chiude
        onAboutToHide: shut = Date.now()
        focus: true                 // cosi' Esc li chiude
        parent: dlBtn.visible ? dlBtn : menuBtn
        x: parent.width - width
        y: parent.height + 10
        width: 360
        padding: 14
        background: Card { }
        contentItem: Column {
            spacing: 6
            Text { text: "Scaricamenti"; font.family: P.display; font.pixelSize: P.tTitolo; font.weight: Font.DemiBold; color: P.ink; leftPadding: 4; bottomPadding: 6 }
            Text { visible: torMode; width: dlPop.availableWidth; leftPadding: 4; wrapMode: Text.WordWrap; text: "Le altre app non passano da Tor: aprire un file mentre sei collegato può mostrare il tuo indirizzo."; font.family: P.ui; font.pixelSize: P.tNota; color: "#FFC27A" }
            Repeater {
                model: downloads
                Rectangle {
                    required property var item
                    width: dlPop.availableWidth; height: 58; radius: P.rM
                    color: dma.containsMouse ? P.hover : "transparent"
                    readonly property bool done: item && item.state === WebEngineDownloadRequest.DownloadCompleted
                    Rectangle {
                        x: 8; anchors.verticalCenter: parent.verticalCenter
                        width: 40; height: 40; radius: P.rM; color: P.alpha(P.accent, 0.12)
                        Ic { anchors.centerIn: parent; d: P.file; size: 19; color: P.accent }
                    }
                    Column {
                        x: 58; width: parent.width - 70
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 5
                        Text { textFormat: Text.PlainText; width: parent.width; elide: Text.ElideMiddle; text: item ? item.downloadFileName : ""; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold; color: P.ink }
                        Rectangle {
                            visible: !parent.parent.done
                            width: parent.width; height: 4; radius: height / 2; color: P.line
                            Rectangle { height: 4; radius: height / 2; color: P.accent; width: item && item.totalBytes > 0 ? parent.width * item.receivedBytes / item.totalBytes : 0 }
                        }
                        Text {
                            visible: parent.parent.done
                            text: "Fatto · apri"
                            font.family: P.ui; font.pixelSize: P.tNota; color: P.good
                        }
                    }
                    MouseArea { id: dma; anchors.fill: parent; hoverEnabled: true
                        onClicked: if (parent.done) cometa.openFile(item.downloadDirectory + "/" + item.downloadFileName) }
                }
            }
        }
    }

    // ═══════════════ componenti ═══════════════
    component Corner: Shape {
        width: 14; height: 14
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: "transparent"
            fillColor: P.frame
            startX: 0; startY: 0
            PathLine { x: 14; y: 0 }
            PathArc { x: 0; y: 14; radiusX: 14; radiusY: 14; direction: PathArc.Counterclockwise }
            PathLine { x: 0; y: 0 }
        }
    }
    component Tip: ToolTip {
        id: tp
        delay: 700; y: parent ? parent.height + 6 : 0
        padding: 7; leftPadding: 11; rightPadding: 11
        contentItem: Text { text: tp.text; font.family: P.ui; font.pixelSize: P.tNota; font.weight: Font.DemiBold; color: "white" }
        background: Rectangle { radius: P.rS; color: P.dark ? "#2C3345" : "#16213D" }
    }
    component RoundBtn: Rectangle {
        id: rb
        property string icon
        property real size: 38
        property real stroke: 2
        property string tip: ""
        signal clicked
        implicitWidth: size; implicitHeight: size
        width: size; height: size
        radius: size / 2
        opacity: enabled ? 1 : 0.35
        color: rbma.pressed ? P.alpha(P.accent, 0.16) : rbma.containsMouse ? P.hover : "transparent"
        Behavior on color { ColorAnimation { duration: P.rapido } }
        Ic { anchors.centerIn: parent; d: rb.icon; size: rb.size * 0.5; stroke: rb.stroke; color: P.ink }
        MouseArea { id: rbma; anchors.fill: parent; hoverEnabled: true; onClicked: rb.clicked() }
        Tip { visible: rb.tip !== "" && rbma.containsMouse && !menuPop.opened && !dlPop.opened; text: rb.tip }
    }
    component Pill: Rectangle {
        id: pl
        property string label
        property bool primary: false
        property bool small: false
        signal clicked
        width: pt.implicitWidth + (small ? 21 : 32); height: small ? 32 : 36; radius: height / 2
        color: primary ? (pma.pressed ? Qt.darker(P.accent, 1.15) : P.accent) : pma.containsMouse ? P.hover : P.alpha(P.ink, 0.05)
        Text { id: pt; anchors.centerIn: parent; text: pl.label; font.family: P.ui; font.pixelSize: pl.small ? 13 : 14; font.weight: Font.DemiBold; color: pl.primary ? "white" : P.ink }
        MouseArea { id: pma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pl.clicked() }
    }
    component Card: Rectangle {
        radius: P.rXl
        color: P.card
        border.width: 1
        border.color: P.line
        Rectangle { z: -1; anchors.fill: parent; anchors.topMargin: 12; anchors.margins: -6; radius: P.rFinestra; color: Qt.rgba(0.05, 0.12, 0.25, P.dark ? 0.35 : 0.12) }
    }
    component Toggle: Rectangle {
        id: tg
        property bool checked
        property bool light: false       // su fondo colorato
        signal toggled(bool v)
        width: 44; height: 26; radius: height / 2
        opacity: enabled ? 1 : 0.4
        color: light ? Qt.rgba(1, 1, 1, checked ? 0.32 : 0.2) : checked ? P.accent : P.alpha(P.ink, 0.16)
        Behavior on color { ColorAnimation { duration: P.breve } }
        Rectangle {
            width: tg.height - 6; height: width; radius: width / 2; y: 3
            x: tg.checked ? tg.width - width - 3 : 3
            color: "white"
            Behavior on x { NumberAnimation { duration: P.breve; easing.type: Easing.OutCubic } }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: tg.toggled(!tg.checked) }
    }
    component SettingRow: Rectangle {
        id: sr
        property string label
        property bool checked
        signal toggled(bool v)
        width: parent ? parent.width : 300; height: 40; radius: P.rM
        color: srma.containsMouse ? P.hover : "transparent"
        Text { x: 10; anchors.verticalCenter: parent.verticalCenter; text: sr.label; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.Medium; color: P.ink }
        MouseArea { id: srma; anchors.fill: parent; hoverEnabled: true; onClicked: sr.toggled(!sr.checked) }
        Toggle { anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; checked: sr.checked; onToggled: v => sr.toggled(v) }
    }
    component MenuRow: Rectangle {
        id: mr
        property string icon
        property string label
        property string keys: ""
        signal clicked
        width: parent ? parent.width : 300; height: 40; radius: P.rM
        color: mrma.containsMouse ? P.hover : "transparent"
        Ic { x: 12; anchors.verticalCenter: parent.verticalCenter; d: mr.icon; size: 17; color: P.muted }
        Text { x: 42; anchors.verticalCenter: parent.verticalCenter; text: mr.label; font.family: P.ui; font.pixelSize: P.tTesto; color: P.ink }
        Text { anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; text: mr.keys; font.family: P.ui; font.pixelSize: P.tNota; color: P.subtle }
        MouseArea { id: mrma; anchors.fill: parent; hoverEnabled: true; onClicked: mr.clicked() }
    }
    component InfoRow: Row {
        id: ir
        topPadding: 7; bottomPadding: 7
        property string icon
        property color tone
        property string label
        property string detail
        spacing: 12
        Rectangle {
            width: 34; height: 34; radius: P.rS; color: P.alpha(ir.tone, 0.12)
            Ic { anchors.centerIn: parent; d: ir.icon; size: 17; color: ir.tone }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            Text { text: ir.label; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold; color: P.ink }
            Text { text: ir.detail; font.family: P.ui; font.pixelSize: P.tVoce; color: P.muted }
        }
    }
}
