"""Il catalogo dei comandi di Kali: quali ci sono, in che pacchetto e a che servono. Lo leggono «kali», il terminale e l'app Progetti.
  python3 strumenti/kali-catalogo.py CARTELLA     (scarica lì gli elenchi del deposito di Kali, circa 60 MB, e scrive usr/share/orbita/kali.tsv)
Una riga per comando: comando, pacchetto, gruppo, forense (1/0), descrizione."""
import concurrent.futures, gzip, os, re, sys, urllib.request
D = sys.argv[1]; U = "https://kali.download/kali/dists/kali-rolling/"; SEZ = ("main", "contrib", "non-free"); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/share/orbita/kali.tsv")
def giu(q):
    f = os.path.join(D, q.replace("/", "_"))
    if not os.path.exists(f): urllib.request.urlretrieve(U + q, f + ".p"); os.replace(f + ".p", f)
    return f
with concurrent.futures.ThreadPoolExecutor(6) as e: F = list(e.map(giu, [f"{s}/binary-amd64/Packages.gz" for s in SEZ] + [f"{s}/Contents-amd64.gz" for s in SEZ]))
P = {}
for f in F[:3]:
    for b in gzip.open(f, "rt", encoding="utf-8").read().split("\n\n"):
        d = dict(l.split(": ", 1) for l in b.split("\n") if l[:1] not in (" ", "") and ": " in l)
        if d: P[d["Package"]] = d
dip = lambda p: [re.split(r"[ (:|]", x.strip())[0] for k in ("Depends", "Recommends") for x in P.get(p, {}).get(k, "").split(",") if x.strip()]
# i gruppi di Kali, dal più particolare al più generale: il primo che ha lo strumento lo tiene
GRUPPI = ["802-11", "bluetooth", "rfid", "sdr", "wireless", "passwords", "web", "sniffing-spoofing", "exploitation", "social-engineering", "information-gathering", "vulnerability", "database", "fuzzing", "reverse-engineering", "forensics", "post-exploitation", "crypto-stego", "hardware", "voip", "reporting", "recover", "windows-resources", "respond", "detect", "protect", "identify", "gpu"]
gruppo = {}
for g in GRUPPI:
    for p in dip("kali-tools-" + g):
        if not p.startswith("kali-"): gruppo.setdefault(p, g)
for m in ("kali-linux-everything", "kali-linux-large", "kali-linux-default", "kali-linux-headless", "kali-tools-top10"):
    for p in dip(m):
        if not p.startswith(("kali-", "lib", "firmware", "task-")): P.get(p) and re.search(r"kali|security", P[p].get("Maintainer", "") + P[p].get("Version", ""), re.I) and gruppo.setdefault(p, "altro")      # niente git, vim e simili: quelli li dà Debian
# quello che stava in DEFT e in Kali c'è ancora: DEFT non esce più dal 2018, i suoi strumenti sì
DEFT = set("guymager autopsy sleuthkit bulk-extractor foremost scalpel testdisk dc3dd dcfldd ddrescue gddrescue safecopy magicrescue recoverjpeg ext3grep extundelete ewf-tools afflib-tools xmount hashdeep ssdeep rkhunter chkrootkit clamav rifiuti2 pasco galleta missidentify vinetto reglookup regripper samdump2 chntpw plaso libimage-exiftool-perl steghide stegcracker binwalk yara pdf-parser pdfid xplico wireshark tshark tcpdump nmap john hashcat ophcrack hydra fcrackzip pdfcrack cmospwd dislocker cryptsetup libbde-utils libvshadow-utils libesedb-utils libevtx-utils sqlitebrowser scrounge-ntfs undbx unhide memdump nbtscan p0f tcpflow tcpreplay ettercap-graphical aircrack-ng kismet maltego recon-ng sherlock dirb nikto".split())
for p in DEFT & set(P): gruppo.setdefault(p, "forensics")
C = {}
for f in F[3:]:
    for r in gzip.open(f, "rt", encoding="utf-8", errors="replace"):
        m = re.match(r"(?:usr/)?(?:local/)?(?:s?bin|games)/([^\s/]+)\s+(\S+)$", r.strip())
        if m:
            for p in m[2].split(","): C.setdefault(p.split("/")[-1], set()).add(m[1])
# un comando in un pacchetto fratello (metasploit-framework tiene msfconsole; wireshark-common tiene dumpcap)
# questi li crea l'installazione, non stanno negli elenchi
C.setdefault("metasploit-framework", set()).update(("msfconsole", "msfvenom", "msfdb", "msfd", "msfrpc", "msfrpcd", "msfupdate"))
# e qui il gruppo di Kali non è quello che ci si aspetta
gruppo.update({"nmap": "information-gathering", "metasploit-framework": "exploitation", "wireshark": "sniffing-spoofing", "tshark": "sniffing-spoofing", "tcpdump": "sniffing-spoofing", "testdisk": "forensics", "hydra": "passwords", "netexec": "exploitation", "bloodhound": "post-exploitation", "sliver": "post-exploitation"})
righe = []
for p, g in gruppo.items():
    if p not in P: continue
    for q in [p] + [x for x in dip(p) if x not in gruppo and (x.startswith(p) or P.get(x, {}).get("Source", "").split(" ")[0] == P[p].get("Source", p).split(" ")[0])]:
        for c in C.get(q, ()): righe.append((c, q if q == p else p, g, int(g == "forensics" or p in DEFT), re.sub(r"\s+", " ", P[p].get("Description", ""))[:110]))
v = {}
for r in sorted(righe): v.setdefault(r[0], r) if not (r[1] == r[0]) else v.__setitem__(r[0], r)
VIA = {"sh", "bash", "python3", "python", "perl", "ruby", "java", "gcc", "sudo", "ls", "code", "bottega", "strumenti", "kali", "deft"}
v = {k: r for k, r in v.items() if k not in VIA and re.fullmatch(r"[A-Za-z0-9][\w.+-]*", k)}
open(OUT, "w", encoding="utf-8").write("".join("\t".join(map(str, r)) + "\n" for r in sorted(v.values())))
import collections; print(len(v), "comandi,", len({r[1] for r in v.values()}), "pacchetti,", os.path.getsize(OUT) // 1024, "KB"); print(collections.Counter(r[2] for r in v.values())); print("strumenti senza comandi:", sorted(p for p in gruppo if p in P and p not in {r[1] for r in v.values()})[:60])
print("DEFT non trovati:", sorted(DEFT - set(P)))
